#!/usr/bin/env node
// Neo Browser tool server (MCP over stdio). One process per agent session; its pages are background
// tabs in the one agent Chrome's one window.
// Works the same for any agent app that speaks MCP.
import { createInterface } from "node:readline";
import { appendFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { Session, cleanError } from "./session.mjs";
import { loadConfig, STATE_DIR } from "./config.mjs";
import { resolveHat, sessionFolder, estatePath } from "./walls.mjs";
import { findAgentChrome, portAlive, windowsOf } from "./chrome.mjs";
import { connectCdp } from "./cdp.mjs";
import { sweep, entries } from "./tidy.mjs";
import { idleCheck } from "./idle.mjs";
import { clickLocator, typeInto, pressKey } from "./human.mjs";

// stdout carries the protocol only.
console.log = console.error;

const VERSION = "0.1.0";
const INSTRUCTIONS = [
  "Neo Browser opens websites in a real Chrome that stays signed in: ONE agent Chrome with ONE window, and every agent's page is a tab in that window, opened in the background (it never comes to the front).",
  "Use it for any real website: email, shops, dashboards, social sites, anything that needs a login.",
  "For previewing an app you are building on this computer (a localhost address), use the app preview panel instead.",
  "Your hat (who you browse as: work, school, personal) comes from your working folder. If your session started at the top folder but the task lives in one folder, pass folder (for example folder: \"school\").",
  "Every hat shares the one window and its sign-ins. Google pages open as your hat's own Google account by themselves; another hat's Google account is refused. If any other site shows you signed in as someone who is not your hat's account, sign out there and the tool signs you in as your hat.",
  "Sign-in pages are handled by the tool: it fills your hat's saved login from the vault and presses Sign in. You never type a password. If it reports needs: person, ask the person with a question popup.",
  "Passkey, security key and Touch ID steps never open on this computer from your tab (they would take the person's keyboard): the tool reports needs: person instead. Never try to get around that.",
  "Start with browser_open, read the page with browser_snapshot (refs) or browser_text, act with browser_click and browser_type.",
  "When you are done with the browser, close your tab (browser_tabs action close); it also closes when your session ends. Once no agent has a tab open for 10 minutes the agent Chrome quits by itself, and the next browser_open starts it again.",
  "When a person must finish a step on the page by hand (a captcha, a code, a payment), pass keep: true to browser_open (or browser_tabs action keep): the tab then stays open in the one window after your session ends; the person opens it from the agent Chrome's Dock icon. Never start a Chrome or a window of your own.",
].join(" ");

const tab = { type: "string", description: "Tab id from browser_open or browser_tabs. Leave out for the current tab." };
const TOOLS = [
  {
    name: "browser_open",
    description: "Go to a url in your tab in the agent Chrome's one window. Your first call opens your tab (in the background); later calls reuse it, so each agent keeps one tab. Pass newTab only when you need two pages open at once. Starts the agent Chrome, hidden, if it is not running. Signs in by itself when the site shows a sign-in page.",
    inputSchema: { type: "object", properties: {
      newTab: { type: "boolean", description: "Open a second tab instead of reusing yours. Rarely needed." },
      keep: { type: "boolean", description: "A person needs this page (a captcha, a code typed by hand, a sign-in they finish): the tab stays open after your turn and your session end, and is never tidied away." },
      url: { type: "string", description: "The page to open, like https://mail.google.com" },
      hat: { type: "string", description: "Leave out to use the hat of your working folder. Any other hat is refused." },
      folder: { type: "string", description: "Only when your session started at the top folder and the task lives in a sub folder, like school. It can only narrow your folder." },
    } },
  },
  { name: "browser_navigate", description: "Go to a url in a tab. Also takes back, forward or reload.", inputSchema: { type: "object", properties: { url: { type: "string" }, tab }, required: ["url"] } },
  { name: "browser_snapshot", description: "The page as an outline of its parts, each with a [ref=...] you can click or type into. Password values are always hidden.", inputSchema: { type: "object", properties: { tab } } },
  { name: "browser_text", description: "All the words on the page, as plain text. Good for reading an inbox or an article.", inputSchema: { type: "object", properties: { tab } } },
  { name: "browser_click", description: "Click a part of the page by its ref from browser_snapshot. The mouse moves to it like a person's.", inputSchema: { type: "object", properties: { ref: { type: "string" }, double: { type: "boolean" }, tab }, required: ["ref"] } },
  {
    name: "browser_type",
    description: "Type text into a field by its ref, one key at a time like a person; what was in the field is replaced. Never for passwords: sign-in is done by the tool (browser_login).",
    inputSchema: { type: "object", properties: { ref: { type: "string" }, text: { type: "string" }, submit: { type: "boolean", description: "Press Enter after typing" }, slowly: { type: "boolean", description: "Not needed any more: every field is typed one key at a time" }, tab }, required: ["ref", "text"] },
  },
  { name: "browser_press", description: "Press a key, like Enter, Escape, Tab, ArrowDown or Meta+A.", inputSchema: { type: "object", properties: { key: { type: "string" }, tab }, required: ["key"] } },
  { name: "browser_select", description: "Pick an option in a drop-down list by its ref.", inputSchema: { type: "object", properties: { ref: { type: "string" }, values: { type: "array", items: { type: "string" } }, tab }, required: ["ref", "values"] } },
  { name: "browser_screenshot", description: "A picture of what the tab shows now.", inputSchema: { type: "object", properties: { fullPage: { type: "boolean" }, tab } } },
  { name: "browser_wait", description: "Wait for words to appear on the page, or for some seconds.", inputSchema: { type: "object", properties: { text: { type: "string" }, seconds: { type: "number" }, tab } } },
  {
    name: "browser_login",
    description: "Sign in on the current page with the hat's saved login (the vault first, then the hat's own Chrome). Types a 2FA code too. Returns only whether it worked; you never see the password.",
    inputSchema: { type: "object", properties: { otp: { type: "boolean", description: "Also type the 2FA code from the vault" }, tab } },
  },
  {
    name: "browser_tabs",
    description: "This session's tabs: list them, switch to one, open a new one, close one (do this when you are done), or keep one (a person needs it: it stays open after your session ends). Tabs of other sessions are never shown.",
    inputSchema: { type: "object", properties: { action: { type: "string", enum: ["list", "select", "new", "close", "keep"] }, tab, url: { type: "string" } }, required: ["action"] },
  },
  { name: "browser_status", description: "Which hat this session may use and its Google account, whether the one agent Chrome runs, its windows and tabs, and this session's tabs.", inputSchema: { type: "object", properties: { folder: { type: "string" } } } },
];

const session = new Session();
const LOG = join(STATE_DIR, "log.jsonl");

function log(tool, ok, extra = {}) {
  try {
    mkdirSync(STATE_DIR, { recursive: true });
    appendFileSync(LOG, JSON.stringify({ t: new Date().toISOString(), pid: process.pid, tool, hat: session.hat, ok, ...extra }) + "\n");
  } catch {}
}

const host = (u) => { try { return new URL(u).host; } catch { return ""; } };
const text = (o) => ({ content: [{ type: "text", text: typeof o === "string" ? o : JSON.stringify(o, null, 2) }] });

async function call(name, a = {}) {
  switch (name) {
    case "browser_status": {
      const cfg = loadConfig();
      let may = null, why = null;
      try { may = resolveHat(cfg, { folder: a.folder, locked: session.hat }).hat; } catch (e) { why = e.message; }
      const run = findAgentChrome(cfg);
      const chrome = run ? (run.port && (await portAlive(run.port)) ? "running" : "open without the agent port") : "closed (it starts, hidden, at the next browser_open)";
      let windows = null;
      if (chrome === "running") {
        try { const cdp = await connectCdp(run.port); try { windows = await windowsOf(cdp); } finally { cdp.close(); } } catch {}
      }
      const marks = entries();
      return text({
        folder: estatePath(cfg, sessionFolder()) ?? sessionFolder(), mayUse: may, refused: why,
        googleAccount: may && cfg.hats[may] ? cfg.hats[may].account : null,
        sessionHat: session.hat, tabs: [...session.tabs.keys()], agentChrome: chrome,
        windows: windows ? windows.length : 0, chromeTabs: windows ? windows.reduce((n, w) => n + w.tabs, 0) : 0,
        agentTabs: marks.filter((e) => !e.person).length, keptForPerson: marks.filter((e) => e.person).length,
      });
    }
    case "browser_open": {
      await session.connect({ hat: a.hat, folder: a.folder });
      // One tab per agent: reuse this session's tab unless it asked for another.
      const cur = session.current && session.tabs.get(session.current);
      const reuse = !a.newTab && cur && !cur.page.isClosed();
      const id = reuse ? session.current : await session.newTab();
      const { page } = session.tab(id);
      await session.ensureGuard(page); // passkey requests never reach the Mac's sheet (quiet.mjs)
      sweep().catch(() => {});
      if (a.keep) session.keep(id); // before the page loads, so nothing can tidy it away meanwhile
      if (a.url) await session.goto(page, a.url);
      const login = a.url ? await session.afterStep(id, page) : null;
      return text(await session.status(id, page, { ...(login ? { login } : {}), ...(a.keep ? { kept: true } : {}) }));
    }
    case "browser_tabs": {
      if (!session.browser) return text({ tabs: [] });
      if (a.action === "new") {
        const id = await session.newTab();
        const { page } = session.tab(id);
        if (a.url) await session.goto(page, a.url);
        const login = a.url ? await session.afterStep(id, page) : null;
        return text(await session.status(id, page, login ? { login } : {}));
      }
      if (a.action === "select") { const { id, page } = session.tab(a.tab); return text(await session.status(id, page)); }
      if (a.action === "close") { const { id, page } = session.tab(a.tab); await page.close(); return text({ closed: id, tabs: [...session.tabs.keys()] }); }
      if (a.action === "keep") { const id = session.keep(a.tab); const { page } = session.tab(id); return text(await session.status(id, page, { kept: true })); }
      const tabs = [];
      for (const [id, t] of session.tabs) tabs.push({ tab: id, url: t.page.url(), title: await t.page.title().catch(() => ""), current: id === session.current, ...(t.page.__neoKept ? { kept: true } : {}) });
      return text({ hat: session.hat, tabs });
    }
  }
  if (!session.browser) throw new Error(session.hat ? "your tab is gone (the agent Chrome quit while idle, or the tab closed); call browser_open again" : "no browser yet; call browser_open first");
  const { id, page } = session.tab(a.tab);
  await session.ensureGuard(page); // passkey requests never reach the Mac's sheet (quiet.mjs)
  switch (name) {
    case "browser_navigate": {
      await session.goto(page, a.url);
      const login = await session.afterStep(id, page);
      return text(await session.status(id, page, login ? { login } : {}));
    }
    case "browser_snapshot":
      return text(`tab ${id} | ${page.url()} | ${await page.title().catch(() => "")}\n${await session.snapshot(page)}`);
    case "browser_text":
      return text(`tab ${id} | ${page.url()} | ${await page.title().catch(() => "")}\n${await session.text(page)}`);
    case "browser_click": {
      await clickLocator(page, page.getByRef(a.ref), { double: !!a.double, timeout: 10000 });
      const login = await session.afterStep(id, page);
      return text(await session.status(id, page, login ? { login } : {}));
    }
    case "browser_type": {
      const loc = page.getByRef(a.ref);
      if (await session.isPassword(loc)) throw new Error("that is a password field; passwords are filled by browser_login, never typed");
      const typed = await typeInto(page, loc, String(a.text), { timeout: 10000 });
      if (typed.exact === false) throw new Error("the field did not keep the exact text (the page changed it)");
      if (a.submit) { await sleepSec(0.15 + Math.random() * 0.25); await pressKey(page, "Enter"); }
      const login = a.submit ? await session.afterStep(id, page) : null;
      return text(await session.status(id, page, login ? { login } : {}));
    }
    case "browser_press": {
      await pressKey(page, String(a.key));
      const login = /enter/i.test(a.key) ? await session.afterStep(id, page) : null;
      return text(await session.status(id, page, login ? { login } : {}));
    }
    case "browser_select": {
      await page.getByRef(a.ref).selectOption(a.values, { timeout: 10000 });
      return text(await session.status(id, page));
    }
    case "browser_screenshot": {
      // The agent Chrome runs with the awake flag: a background tab in its hidden window draws and
      // takes screenshots. Never bringToFront here, it takes the person's keyboard.
      const buf = await page.screenshot({ type: "jpeg", quality: 70, fullPage: !!a.fullPage, timeout: 20000 });
      return { content: [{ type: "image", data: buf.toString("base64"), mimeType: "image/jpeg" }, { type: "text", text: `tab ${id} | ${page.url()}` }] };
    }
    case "browser_wait": {
      if (a.text) await page.getByText(String(a.text)).first().waitFor({ timeout: Math.min(60, a.seconds || 20) * 1000 });
      else await sleepSec(Math.min(30, a.seconds || 2));
      return text(await session.status(id, page));
    }
    case "browser_login": {
      const login = await session.login(page, { otp: !!a.otp, force: true });
      return text(await session.status(id, page, { login }));
    }
  }
  throw new Error(`unknown tool ${name}`);
}

const sleepSec = (s) => new Promise((r) => setTimeout(r, s * 1000));

// --- MCP over stdio: one JSON message per line ---
const SUPPORTED = ["2025-06-18", "2025-03-26", "2024-11-05"];
const send = (msg) => process.stdout.write(JSON.stringify(msg) + "\n");

async function handle(msg) {
  const { id, method, params } = msg;
  if (id === undefined || id === null) return; // a notification
  try {
    if (method === "initialize") {
      const want = params && params.protocolVersion;
      log("initialize", true, { client: params && params.clientInfo && params.clientInfo.name, protocol: want, folder: sessionFolder() });
      return send({ jsonrpc: "2.0", id, result: {
        protocolVersion: SUPPORTED.includes(want) ? want : want || SUPPORTED[0],
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: "neo-browser", version: VERSION },
        instructions: INSTRUCTIONS,
      } });
    }
    if (method === "ping") return send({ jsonrpc: "2.0", id, result: {} });
    if (method === "tools/list") log("tools/list", true, { count: TOOLS.length });
    if (method === "tools/list") return send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    if (method === "resources/list") return send({ jsonrpc: "2.0", id, result: { resources: [] } });
    if (method === "prompts/list") return send({ jsonrpc: "2.0", id, result: { prompts: [] } });
    if (method === "tools/call") {
      const name = params && params.name;
      const args = (params && params.arguments) || {};
      try {
        const result = await call(name, args);
        log(name, true, { host: host(args.url || "") });
        return send({ jsonrpc: "2.0", id, result });
      } catch (e) {
        log(name, false, { err: cleanError(e).slice(0, 120) });
        return send({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: `Not done: ${cleanError(e)}` }], isError: true } });
      }
    }
    send({ jsonrpc: "2.0", id, error: { code: -32601, message: `unknown method ${method}` } });
  } catch (e) {
    send({ jsonrpc: "2.0", id, error: { code: -32603, message: cleanError(e) } });
  }
}

const rl = createInterface({ input: process.stdin });
rl.on("line", (line) => {
  if (!line.trim()) return;
  let msg;
  try { msg = JSON.parse(line); } catch { return send({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "parse error" } }); }
  handle(msg);
});
// While it lives, every few minutes: close tabs of sessions that are gone or long idle (tidy.mjs) and
// quit the agent Chrome once no agent has had a tab in it for a while (idle.mjs; the watch job does
// the same). Once soon after it starts, at a random moment, so servers that start together do not all
// look at once.
let sweeping = false;
function tidyUp() {
  if (sweeping) return;
  sweeping = true;
  idleCheck(loadConfig()).catch(() => sweep().catch(() => {})).finally(() => { sweeping = false; });
}
setTimeout(tidyUp, (15 + Math.random() * 30) * 1000).unref();
setInterval(tidyUp, 2 * 60 * 1000).unref();
// The agent's chat ended (its input closed, or the agent app stopped it with a signal, which it
// follows with a kill a few seconds later): close its own tabs, except the ones kept for a person,
// and the tabs of sessions that are gone. Chrome quits later, once idle (idle.mjs), not here.
let ending = false;
async function end() {
  if (ending) return;
  ending = true;
  setTimeout(() => process.exit(0), 4000).unref();
  try { await session.closeAll(); await sweep(); } catch {}
  process.exit(0);
}
rl.on("close", end);
for (const sig of ["SIGTERM", "SIGHUP"]) process.once(sig, end);
