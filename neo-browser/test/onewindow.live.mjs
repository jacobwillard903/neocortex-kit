#!/usr/bin/env node
// Live proof on a Mac with a screen session, against the REAL agent Chrome: three tool servers, each
// working in a different hat's folder (the way three agents' sessions run), open a page each. Passes
// only when there is exactly one agent Chrome process, exactly one window holding the three tabs, no
// agent Chrome window on any screen, none minimized, and the app in front never changed (read every
// 100 ms for the whole run). Then each closes its tab and the tabs are gone.
//
//   node test/onewindow.live.mjs --estate <estate folder> --folders work,school,personal [--url https://example.com/] [--wait-quit]
// --wait-quit: afterwards, wait for the agent Chrome to quit by itself (the idle time) and say how long it took.
import { spawn, execFileSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const estate = opt("--estate");
const folders = (opt("--folders", "") || "").split(",").filter(Boolean);
const url = opt("--url", "https://example.com/");
if (!estate || folders.length < 2) { console.error("usage: --estate <dir> --folders a,b,c [--url u] [--wait-quit]"); process.exit(2); }

const { loadConfig } = await import("../src/config.mjs");
const chrome = await import("../src/chrome.mjs");
const { frontApp, appHidden } = await import("../src/front.mjs");
const { connectCdp } = await import("../src/cdp.mjs");
const cfg = loadConfig();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// The app in front, read every 100 ms for the whole run.
const fronts = new Map();
const frontPids = new Set();
const firstFront = frontApp();
const sampler = setInterval(() => { const f = frontApp(); const k = f ? f.name : "none"; if (f) frontPids.add(f.pid); fronts.set(k, (fronts.get(k) || 0) + 1); }, 100);

const ONSCREEN = `ObjC.import('CoreGraphics');
function run(a) { const pid = Number(a[0]);
  return JSON.stringify(ObjC.deepUnwrap(ObjC.castRefToObject($.CGWindowListCopyWindowInfo(1, 0))).filter((x) => x.kCGWindowOwnerPID === pid && x.kCGWindowLayer === 0).map((x) => x.kCGWindowBounds)); }`;
const onScreen = (pid) => { try { return JSON.parse(execFileSync("osascript", ["-l", "JavaScript", "-e", ONSCREEN, String(pid)], { encoding: "utf8" })); } catch { return null; } };

function server(folder) {
  const env = { ...process.env };
  delete env.CLAUDE_CODE_SESSION_ID;
  delete env.NEO_BROWSER_FOLDER;
  const srv = spawn(join(here, "..", "bin", "neo-browser-mcp"), [], { cwd: join(estate, folder), stdio: ["pipe", "pipe", "inherit"], env });
  let buf = "", n = 0;
  const waiting = new Map();
  srv.stdout.on("data", (d) => {
    buf += d;
    let i;
    while ((i = buf.indexOf("\n")) >= 0) { const line = buf.slice(0, i); buf = buf.slice(i + 1); const m = JSON.parse(line); if (waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); } }
  });
  const rpc = (method, params) => new Promise((res) => { const id = ++n; waiting.set(id, res); srv.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n"); });
  const tool = async (name, a) => {
    const r = await rpc("tools/call", { name, arguments: a });
    const text = ((r.result && r.result.content) || []).filter((c) => c.type === "text").map((c) => c.text).join("\n");
    if (r.result && r.result.isError) throw new Error(`${folder} ${name}: ${text}`);
    try { return JSON.parse(text); } catch { return text; }
  };
  return { folder, srv, rpc, tool, end: () => new Promise((r) => { srv.once("exit", r); srv.stdin.end(); }) };
}

const results = [];
let livePid = null;
const check = (name, ok, detail) => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail !== undefined ? `: ${typeof detail === "string" ? detail : JSON.stringify(detail)}` : ""}`); };

const servers = folders.map(server);
try {
  for (const s of servers) await s.rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "onewindow-live", version: "1" } });
  const opened = [];
  for (const s of servers) {
    const r = await s.tool("browser_open", { url: `${url}${url.includes("?") ? "&" : "?"}from=${s.folder}` });
    opened.push({ folder: s.folder, hat: r.hat, tab: r.tab, title: r.title });
  }
  console.log("opened:", JSON.stringify(opened));
  await sleep(1500);
  const procs = chrome.chromeProcesses(cfg.chrome).filter((p) => p.folder === cfg.agent.folder);
  check("exactly one agent Chrome process", procs.length === 1, procs.map((p) => p.pid));
  const run = chrome.findAgentChrome(cfg);
  livePid = run.pid;
  const cdp = await connectCdp(run.port);
  let wins;
  try { wins = await chrome.windowsOf(cdp); } finally { cdp.close(); }
  check("exactly one window", wins.length === 1, wins);
  check(`the ${servers.length} tabs are in it`, wins.length === 1 && wins[0].tabs >= servers.length, wins[0] && wins[0].tabs);
  check("no window minimized (none in the Dock)", wins.every((w) => w.state !== "minimized"), wins.map((w) => w.state));
  check("the agent Chrome app is hidden", appHidden(run.pid) === true);
  const shown = onScreen(run.pid);
  check("no agent Chrome window on any screen", Array.isArray(shown) && shown.length === 0, shown);
  check("each folder got its own hat", new Set(opened.map((o) => o.hat)).size === servers.length, opened.map((o) => `${o.folder}=${o.hat}`).join(", "));
  for (const s of servers) await s.tool("browser_tabs", { action: "close" });
  await sleep(800);
  const cdp2 = await connectCdp(run.port);
  let after;
  try { after = await chrome.windowsOf(cdp2); } finally { cdp2.close(); }
  check("closed: their tabs are gone", after.reduce((n, w) => n + w.tabs, 0) === 0, after);
} catch (e) {
  check("run", false, String(e.message || e).slice(0, 300));
} finally {
  for (const s of servers) await s.end().catch(() => {});
}
clearInterval(sampler);
const lastFront = frontApp();
const agentPid = livePid || (chrome.findAgentChrome(cfg) || {}).pid;
// The agent Chrome must never be the app in front. (A person switching apps during the run shows up
// in the counts; that is theirs, not the tool's.)
check("the agent Chrome never came to the front", !(agentPid && frontPids.has(agentPid)), { before: firstFront && firstFront.name, after: lastFront && lastFront.name, seen: Object.fromEntries(fronts) });

if (args.includes("--wait-quit")) {
  const t0 = Date.now();
  while (chrome.findAgentChrome(cfg) && Date.now() - t0 < cfg.agent.idleQuitMs + 5 * 60 * 1000) await sleep(5000);
  check("the agent Chrome quit by itself once idle", !chrome.findAgentChrome(cfg), `${Math.round((Date.now() - t0) / 1000)} s after the last tab closed`);
}
process.exit(results.every((r) => r.ok) ? 0 : 1);
