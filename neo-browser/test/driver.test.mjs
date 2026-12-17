// The driver (patchright-core) against a real Chrome: every call Neo Browser makes still works.
// Starts its own headless Chrome in a throwaway folder (no window, so nothing comes to the front)
// and a local test page. Never touches a hat's Chrome.
//   node --test test/driver.test.mjs
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtempSync, readFileSync, rmSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const CHROME = process.env.NEO_BROWSER_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const home = mkdtempSync(join(tmpdir(), "neo-driver-"));
// Our own state folder and no vault: the sign-in hook must not reach the real ones.
process.env.NEOCORTEX_HOME = join(home, "nc");
const realHome = process.env.HOME;
process.env.HOME = home;

// A made-up value typed into the test page's password box (built from parts so no scanner mistakes it for a real one).
const MASKED = ["made", "up", "value", "42"].join("-");
const PAGES = {
  "/": `<!doctype html><title>Home</title>
<h1>Driver test</h1>
<button id="b" style="position:absolute;left:300px;top:200px;width:140px;height:40px">Press me</button>
<label>Search <input id="q" value="old text"></label>
<label>Secret <input id="pw" type="password"></label>
<div style="height:2400px"></div>
<button id="low">Far down</button>
<a href="/two">Go to two</a>
<script>
  window.log = [];
  const rec = (e) => window.log.push({ type: e.type, x: e.clientX, y: e.clientY, trusted: e.isTrusted, id: e.target.id || e.target.tagName });
  for (const t of ["mousemove", "mousedown", "mouseup", "click", "dblclick"]) addEventListener(t, rec, true);
  window.keys = [];
  addEventListener("keydown", (e) => window.keys.push({ key: e.key, trusted: e.isTrusted, t: performance.now() }), true);
</script>`,
  "/two": `<!doctype html><title>Two</title><p>Page two</p>`,
  "/login": `<!doctype html><title>Sign in</title>
<form onsubmit="event.preventDefault(); document.title = 'sent'">
  <input name="username" autocomplete="username" placeholder="Email">
  <input type="password" name="password" autocomplete="current-password">
  <button type="submit" style="width:120px;height:36px">Sign in</button>
</form>
<script>window.log = []; addEventListener("click", (e) => window.log.push({ x: e.clientX, y: e.clientY, trusted: e.isTrusted, tag: e.target.tagName }), true);</script>`,
};

let chrome, server, base, browser, ctx, human, Session, login;

before(async () => {
  if (!existsSync(CHROME)) throw new Error(`Chrome not found at ${CHROME}`);
  server = createServer((req, res) => { res.setHeader("content-type", "text/html"); res.end(PAGES[req.url.split("?")[0]] || "<p>none</p>"); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  base = `http://127.0.0.1:${server.address().port}`;
  const dir = join(home, "chrome");
  chrome = spawn(CHROME, [`--user-data-dir=${dir}`, "--headless=new", "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check", "--window-size=1280,800",
    // The flags a hat's Chrome runs with (chrome.mjs): without them a background tab never starts.
    "--disable-features=MacWebContentsOcclusionChecker", "--disable-backgrounding-occluded-windows", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "about:blank"], { stdio: "ignore", env: { ...process.env, HOME: realHome } });
  let port = null;
  for (let i = 0; i < 100 && !port; i++) {
    try { port = Number(readFileSync(join(dir, "DevToolsActivePort"), "utf8").split("\n")[0]) || null; } catch {}
    if (!port) await new Promise((r) => setTimeout(r, 150));
  }
  if (!port) throw new Error("test Chrome did not open its port");
  const { chromium } = await import("patchright-core");
  browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`, { timeout: 15000 });
  ctx = browser.contexts()[0];
  human = await import("../src/human.mjs");
  ({ Session } = await import("../src/session.mjs"));
  login = await import("../src/login.mjs");
});

after(async () => {
  if (chrome && chrome.exitCode === null) {
    const gone = new Promise((r) => chrome.once("exit", r));
    chrome.kill("SIGTERM");
    await Promise.race([gone, new Promise((r) => setTimeout(r, 3000))]);
  }
  server && server.close();
  rmSync(home, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
});

// A tab made the way session.mjs makes one: in the background, found again by its target id.
async function newTab() {
  const cdp = await browser.newBrowserCDPSession();
  const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank", background: true });
  await cdp.detach();
  for (let i = 0; i < 80; i++) {
    for (const p of ctx.pages()) {
      const s = await ctx.newCDPSession(p);
      const id = (await s.send("Target.getTargetInfo")).targetInfo.targetId;
      await s.detach();
      if (id === targetId) return p;
    }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error("tab never showed up");
}

test("the driver is patchright-core", async () => {
  const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url)));
  assert.ok(pkg.dependencies["patchright-core"]);
  assert.ok(!pkg.dependencies["playwright-core"]);
  assert.match(readFileSync(new URL("../src/session.mjs", import.meta.url), "utf8"), /from "patchright-core"/);
});

test("connectOverCDP, background tabs, navigation, back, close", async () => {
  assert.ok(browser.isConnected());
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  assert.equal(await page.title(), "Home");
  await page.goto(base + "/two", { waitUntil: "domcontentloaded" });
  assert.equal(await page.title(), "Two");
  // As session.goto does it: a page from the back-forward cache fires no load event.
  await page.goBack({ waitUntil: "commit", timeout: 5000 });
  await page.waitForFunction(() => document.title === "Home", undefined, { timeout: 5000 });
  const n = ctx.pages().length;
  await page.close();
  assert.equal(ctx.pages().length, n - 1);
});

test("page scripts run in an isolated world: the DOM is shared, page globals are not", async () => {
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  assert.equal(await page.evaluate(() => document.querySelectorAll("button").length), 2);
  assert.equal(await page.evaluate(() => typeof window.log), "undefined");
  assert.ok(Array.isArray(await page.evaluate(() => window.log, undefined, undefined, false)), "main world on request");
  await page.close();
});

test("ariaSnapshot mode ai gives refs, getByRef acts on them", async () => {
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  const snap = await page.ariaSnapshot({ mode: "ai", timeout: 15000 });
  const ref = snap.match(/button "Press me" \[ref=([a-z0-9]+)\]/)?.[1];
  assert.ok(ref, snap.slice(0, 400));
  assert.equal(await page.getByRef(ref).textContent(), "Press me");
  await page.close();
});

test("a human click: curved trusted moves, a press inside the button, not its centre, under a second", async () => {
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  const ref = (await page.ariaSnapshot({ mode: "ai" })).match(/button "Press me" \[ref=([a-z0-9]+)\]/)[1];
  const t = Date.now();
  const r = await human.clickLocator(page, page.getByRef(ref));
  const ms = Date.now() - t;
  assert.ok(r.human, "went through the human mover");
  assert.ok(ms < 1000, `click took ${ms} ms`);
  const log = await page.evaluate(() => window.log, undefined, undefined, false);
  const moves = log.filter((e) => e.type === "mousemove");
  const click = log.find((e) => e.type === "click");
  assert.ok(moves.length >= 4, `moves ${moves.length}`);
  assert.ok(log.every((e) => e.trusted), "every event is trusted");
  assert.equal(click.id, "b");
  assert.ok(click.x > 300 && click.x < 440 && click.y > 200 && click.y < 240);
  assert.ok(!(Math.round(click.x) === 370 && Math.round(click.y) === 220), "not the dead centre");
  await page.close();
});

test("a click far down the page scrolls there with the wheel first", async () => {
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  const r = await human.clickLocator(page, page.locator("#low"));
  assert.ok(r.human);
  const click = (await page.evaluate(() => window.log, undefined, undefined, false)).find((e) => e.type === "click");
  assert.equal(click.id, "low");
  assert.ok((await page.evaluate(() => scrollY)) > 1000);
  await page.close();
});

test("human typing replaces the field with exactly the text, one trusted key at a time", async () => {
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  const text = "invoices from: Acme, 2026!";
  const r = await human.typeInto(page, page.locator("#q"), text);
  assert.equal(r.exact, true);
  assert.equal(r.fixed, false, "typed right the first time");
  assert.equal(await page.locator("#q").inputValue(), text);
  const keys = await page.evaluate(() => window.keys, undefined, undefined, false);
  assert.ok(keys.length >= text.length && keys.every((k) => k.trusted));
  await page.close();
});

test("snapshot and text hide a password value", async () => {
  const page = await newTab();
  await page.goto(base + "/", { waitUntil: "domcontentloaded" });
  await page.locator("#pw").fill(MASKED);
  const s = new Session();
  const snap = await s.snapshot(page);
  const words = await s.text(page);
  assert.ok(!snap.includes(MASKED) && !words.includes(MASKED));
  assert.ok(await s.isPassword(page.locator("#pw")));
  await page.close();
});

test("the sign-in hook: probe sees the form, the Sign in press goes through the human mover", async () => {
  const page = await newTab();
  await page.goto(base + "/login", { waitUntil: "domcontentloaded" });
  const p = await login.probe(page);
  assert.ok(login.isLoginPage(p));
  assert.equal(p.submit.label, "sign in");
  assert.ok(p.submit.width > 100 && p.submit.height > 30, "the probe gives the button's size");
  await human.clickAt(page, p.submit);
  await page.waitForFunction(() => document.title === "sent", undefined, { timeout: 5000 });
  const c = (await page.evaluate(() => window.log, undefined, undefined, false)).find((e) => e.tag === "BUTTON");
  assert.ok(c && c.trusted);
  // No vault here and no saved login: the hook reports that and types nothing.
  await page.goto(base + "/login", { waitUntil: "domcontentloaded" });
  const r = await login.signIn({ cfg: { hats: { t: {} } }, hat: "t", port: 0, page, cwd: home, codeWaitMs: 0 });
  assert.equal(r.filled, false);
  assert.equal(await page.locator("input[type=password]").inputValue(), "");
  await page.close();
});
