// The one agent Chrome against a real Chrome: every tab lands in ONE window, a page a person uses is
// never closed under them, an agent's tab closes when its session is gone, and the agent Chrome quits
// by itself once nobody has used it for the idle time, keeping its sign-ins.
// A throwaway agent Chrome (its own folder, state and config, headless so no window shows) and a
// local page. Never touches the real agent Chrome or its profile.
//   node --test test/tidy.test.mjs
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { createServer } from "node:http";
import { createServer as netServer } from "node:net";
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, rmSync, existsSync, realpathSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const CHROME = process.env.NEO_BROWSER_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const here = dirname(fileURLToPath(import.meta.url));
const home = realpathSync(mkdtempSync(join(tmpdir(), "neo-tidy-")));
const folder = join(home, "agent-chrome");
// Our own state folder and config: the sweep must not see the real agent Chrome.
process.env.NEOCORTEX_HOME = join(home, "nc");
process.env.NEO_BROWSER_CONFIG = join(home, "config.json");
// HOME stays real: Chrome gets this environment, and with a made-up HOME it loads no page.
// A session here works outside NeoCortex and has edited nothing, so its hat is the test hat.
process.env.NEO_BROWSER_FOLDER = home;
delete process.env.CLAUDE_CODE_SESSION_ID;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const freePort = () => new Promise((res) => { const s = netServer(); s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); }); });

let cfg, chrome, tidy, idle, Session, server, base, port;

async function list() {
  const r = await fetch(`http://127.0.0.1:${port}/json/list`);
  return (await r.json()).filter((t) => t.type === "page");
}
async function openPage(url) {
  const t = await chrome.openTab(cfg, { url });
  port = t.port;
  for (let i = 0; i < 50 && !(await list()).some((p) => p.id === t.targetId && (!url || p.url.startsWith(url.slice(0, 20)))); i++) await sleep(100);
  return t.targetId;
}
async function closePage(id) {
  await fetch(`http://127.0.0.1:${port}/json/close/${id}`);
  for (let i = 0; i < 50 && (await list()).some((p) => p.id === id); i++) await sleep(100);
}
async function closeAllPages() { for (const p of await list()) await closePage(p.id); }
// A tab file as another process left it (pid: an owner that is gone).
function mark(targetId, extra) {
  mkdirSync(tidy.TABS_DIR, { recursive: true });
  writeFileSync(join(tidy.TABS_DIR, `${targetId}.json`), JSON.stringify({ hat: "t", port, pid: 999999, used: Date.now(), ...extra }));
}
const running = () => chrome.findAgentChrome(cfg);
async function windows() {
  const { connectCdp } = await import("../src/cdp.mjs");
  const cdp = await connectCdp(port);
  try { return await chrome.windowsOf(cdp); } finally { cdp.close(); }
}
// An idle check as if the last agent took the agent Chrome long ago.
const later = (ms) => idle.idleCheck(cfg, { now: Date.now() + 120000 + ms });

before(async () => {
  if (!existsSync(CHROME)) throw new Error(`Chrome not found at ${CHROME}`);
  server = createServer((req, res) => {
    res.setHeader("content-type", "text/html");
    if (req.url.startsWith("/login")) res.setHeader("set-cookie", "sess=1; Path=/; HttpOnly"); // a sign-in kept only for the browser session
    res.end("<!doctype html><title>Signing in</title><p>a page a person uses</p>");
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  base = `http://127.0.0.1:${server.address().port}`;
  writeFileSync(process.env.NEO_BROWSER_CONFIG, JSON.stringify({
    home: join(home, "estate"), defaultHat: "t", chromeArgs: ["--headless=new"],
    agentChrome: { program: CHROME, folder, profile: "Agents", port: await freePort(), idleQuitMinutes: 0.05 },
    hats: [{ id: "t", account: "t@example.com" }, { id: "u", account: "u@example.com" }],
  }));
  const config = await import("../src/config.mjs");
  chrome = await import("../src/chrome.mjs");
  tidy = await import("../src/tidy.mjs");
  idle = await import("../src/idle.mjs");
  ({ Session } = await import("../src/session.mjs"));
  cfg = config.loadConfig();
  port = (await chrome.ensureAgentChrome(cfg)).port;
}, { timeout: 90000 });

after(async () => {
  await chrome?.stopAgentChrome(cfg).catch(() => {});
  try { execFileSync("pkill", ["-f", `user-data-dir=${folder}`]); } catch {}
  server && server.close();
  rmSync(home, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
});

// The Mac's app launcher only starts apps for a process in the logged-in person's session ("Aqua").
const managerName = (() => { try { return execFileSync("launchctl", ["managername"], { encoding: "utf8" }).trim(); } catch { return ""; } })();
const noLauncher = process.platform !== "darwin" ? "not a Mac"
  : managerName !== "Aqua" ? `this session runs in the ${managerName || "unknown"} launchd domain, where the Mac refuses to launch apps` : false;

test("the agent Chrome starts outside the agent's process tree, with its one profile and no startup window", { skip: noLauncher }, async () => {
  const r = running();
  assert.ok(r && r.pid, "the agent Chrome runs");
  const ppid = Number(execFileSync("ps", ["-o", "ppid=", "-p", String(r.pid)], { encoding: "utf8" }).trim());
  assert.equal(ppid, 1, "its parent is launchd, not this process or any agent");
  const cmd = execFileSync("ps", ["-o", "command=", "-p", String(r.pid)], { encoding: "utf8" });
  for (const f of ["--profile-directory=Agents", "--no-startup-window", "--restore-last-session"]) assert.ok(cmd.includes(f), f);
  for (const f of ["--enable-automation", "--use-mock-keychain", "--password-store=basic"]) assert.ok(!cmd.includes(f), `never ${f}`);
});

test("every tab lands in one window, from any hat; the last one closing and a new one opening still leaves one", { timeout: 60000 }, async () => {
  await closeAllPages();
  const a = await openPage(base + "/a");
  const b = await openPage(base + "/b");
  const c = await openPage(base + "/c");
  const w = await windows();
  assert.equal(w.length, 1, "one window");
  assert.equal(w[0].tabs, 3, "three tabs in it");
  for (const id of [a, b, c]) await closePage(id);
  assert.equal((await windows()).length, 0, "the window went with its last tab");
  const d = await openPage(base + "/d");
  const e = await openPage(base + "/e");
  const w2 = await windows();
  assert.equal(w2.length, 1, "one new window");
  assert.equal(w2[0].tabs, 2);
  await closePage(d); await closePage(e);
});

test("a person's tab is never closed by a sweep, even when blank; a gone agent's tab is closed", { timeout: 60000 }, async () => {
  const person = await openPage("about:blank");
  const agent = await openPage(base + "/agent");
  mark(person, { person: true });
  mark(agent);
  await tidy.sweep();
  const ids = (await list()).map((p) => p.id);
  assert.ok(ids.includes(person), "the person's tab stays");
  assert.ok(!ids.includes(agent), "the gone agent's tab is closed");
  await closePage(person);
  await tidy.sweep();
  assert.ok(!tidy.entries().some((e) => e.targetId === person), "its mark goes with it");
});

test("a page a person opened by hand is never closed", { timeout: 60000 }, async () => {
  const id = await openPage(base + "/by-hand"); // no tab file: nobody's agent tab
  await tidy.sweep();
  assert.ok((await list()).some((p) => p.id === id));
  await closePage(id);
});

test("a script's tab belongs to the script: it stays while the script runs and closes once it is gone", { timeout: 60000 }, async () => {
  const kid = spawn(process.execPath, ["-e", "setTimeout(() => {}, 60000)"], { stdio: "ignore" });
  const id = await openPage(base + "/script");
  tidy.record(id, "t", port, { pid: kid.pid });
  await tidy.sweep();
  assert.ok((await list()).some((p) => p.id === id), "stays while the script lives");
  kid.kill();
  await new Promise((r) => kid.once("exit", r));
  await tidy.sweep();
  assert.ok(!(await list()).some((p) => p.id === id), "closed once it is gone");
});

test("an agent's kept tab outlives its session; its other tabs close", { timeout: 60000 }, async () => {
  const s = new Session();
  await s.connect({});
  const keep = s.keep(await s.newTab());
  const other = await s.newTab();
  const keptId = s.tabs.get(keep).page.__neoTarget;
  const otherId = s.tabs.get(other).page.__neoTarget;
  assert.equal((await windows()).length, 1, "the session's tabs share the one window");
  await s.closeAll();
  await tidy.sweep();
  const ids = (await list()).map((p) => p.id);
  assert.ok(ids.includes(keptId) && !ids.includes(otherId));
  await s.browser.close().catch(() => {});
  await closePage(keptId);
  await tidy.sweep();
});

test("a Google page opens as the hat's own account; another hat's account is refused", async () => {
  const { googleUrlFor, GoogleWallError } = await import("../src/google.mjs");
  assert.equal(googleUrlFor(cfg, "t", "https://mail.google.com/mail/u/0/").url, "https://mail.google.com/mail/u/0/?authuser=t%40example.com");
  assert.equal(googleUrlFor(cfg, "t", "https://docs.google.com/document/d/x/edit?authuser=1").url, "https://docs.google.com/document/d/x/edit?authuser=t%40example.com");
  assert.equal(googleUrlFor(cfg, "t", "https://mail.google.com/?authuser=t@example.com").changed, false);
  assert.throws(() => googleUrlFor(cfg, "t", "https://mail.google.com/?authuser=u@example.com"), GoogleWallError);
  assert.throws(() => googleUrlFor(cfg, "t", "https://mail.google.com/mail/u/u@example.com/"), GoogleWallError);
  assert.equal(googleUrlFor(cfg, "t", "https://accounts.google.com/ServiceLogin").changed, false, "sign-in pages are the login hook's");
  assert.equal(googleUrlFor(cfg, "t", "https://example.com/?authuser=u@example.com").changed, false, "not Google");
});

test("in use: an agent tab, a recently kept person tab, or the agent Chrome in front", () => {
  const now = Date.now();
  const me = process.pid;
  assert.match(idle.inUse({ marks: [{ targetId: "A", pid: me, used: now }], open: ["A"], front: false, now }), /agent tab/);
  assert.equal(idle.inUse({ marks: [{ targetId: "A", pid: 999999, used: now }], open: ["A"], front: false, now }), null, "a gone session's tab does not count");
  assert.equal(idle.inUse({ marks: [{ targetId: "A", pid: me, used: now }], open: [], front: false, now }), null, "a closed tab does not count");
  assert.match(idle.inUse({ marks: [{ targetId: "P", pid: 999999, used: now, person: true }], open: ["P"], front: false, now }), /kept for a person/);
  assert.equal(idle.inUse({ marks: [{ targetId: "P", pid: 999999, used: now - idle.PERSON_HOLD_MS - 1, person: true }], open: ["P"], front: false, now }), null, "a kept tab holds it for a while, not for good");
  assert.match(idle.inUse({ marks: [], open: [], front: true, now }), /front/);
  assert.equal(idle.inUse({ marks: [], open: ["X"], front: false, now }), null, "a tab nobody marked does not hold it");
});

test("the agent Chrome quits by itself once idle, keeps its sign-ins (session ones too), and starts again for the next tab", { timeout: 90000 }, async () => {
  await closeAllPages();
  const login = await openPage(base + "/login");
  await sleep(500);
  tidy.record(login, "t", port); // an agent's tab, this process alive: in use
  assert.equal((await later(0)).state, "in use");
  await closePage(login);
  const first = await later(0);
  assert.equal(first.state, "idle", "the idle clock starts");
  assert.equal((await later(1000)).state, "idle", "not quit before the idle time");
  const q = await later(cfg.agent.idleQuitMs + 1000);
  assert.equal(q.state, "quit");
  assert.equal(running(), null, "the agent Chrome is gone");
  assert.equal((await idle.idleCheck(cfg)).state, "closed");
  // The next agent: Chrome starts again with the sign-in cookie kept.
  const again = await openPage(base + "/after");
  const { connectCdp } = await import("../src/cdp.mjs");
  const cdp = await connectCdp(port);
  try {
    const { cookies } = await cdp.send("Storage.getCookies");
    assert.ok(cookies.some((c) => c.name === "sess" && c.session), "the session sign-in cookie survived the quit");
  } finally { cdp.close(); }
  assert.equal((await windows()).length, 1);
  await closePage(again);
});

test("the command line hands its tab to the person", { timeout: 60000 }, async () => {
  const out = execFileSync(process.execPath, [join(here, "..", "src", "cli.mjs"), "open", "--as", "t", base + "/cli", "--json"], { encoding: "utf8", env: process.env });
  const r = JSON.parse(out.trim().split("\n").pop());
  assert.equal(r.hat, "t");
  const pages = await list();
  const p = pages.find((x) => x.url.startsWith(base + "/cli"));
  assert.ok(p, "the page opened");
  assert.ok(tidy.entries().some((e) => e.targetId === p.id && e.person), "marked as a person's tab");
  await tidy.sweep();
  assert.ok((await list()).some((x) => x.id === p.id), "no sweep closes it");
  await closePage(p.id);
});
