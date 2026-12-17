// The one agent Chrome: one Chrome folder, one profile, ONE window, one Dock icon. Every agent's page
// is a background tab in that window; the agent closes its tab when done, and once no agent has had a
// tab open for a while the agent Chrome quits by itself (idle.mjs). Never the person's everyday Chrome.
//
// The person, 2026-12-07: "it has one agent, one chrome thing on the bottom right [the Dock]. it can open
// its own chrome and then any time another agent goes, it stays in that chrome and it opens a new tab".
//
// Measured on the Studio 2026-12-07 (Chrome 158, macOS 26; front app read before and after every step,
// a throwaway Chrome folder):
//   - started through LaunchServices hidden (`open -n -g -j`) with --no-startup-window: no window, the
//     app stays hidden, the front app does not change;
//   - its first window, made by the remote control in the background (newWindow, background), stays
//     hidden with the app: nothing on any screen, front app unchanged;
//   - later tabs (background, no newWindow) all land in that one window, load, and take screenshots
//     while the app is hidden;
//   - after the last tab closes (the window goes), the next background tab makes a new window, still
//     hidden, front app unchanged;
//   - with --restore-last-session (and --no-startup-window) no old window or tab comes back at start,
//     and session cookies (sign-ins without an end date) survive the restart; without the flag they
//     are dropped, even with "continue where you left off" set in the profile.
import { spawn, spawnSync, execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync, appendFileSync, rmSync, statSync, existsSync, renameSync } from "node:fs";
import { createServer } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";
import { STATE_DIR, real } from "./config.mjs";
import { connectCdp } from "./cdp.mjs";
import { frontApp, hideApp } from "./front.mjs";
import { quietProfileFolder, isSigninOffer } from "./quiet.mjs";

const STATE_FILE = join(STATE_DIR, "state.json");
const EVERYDAY = real(join(homedir(), "Library", "Application Support", "Google", "Chrome"));

export class BusyError extends Error {}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function readState() {
  try { return JSON.parse(readFileSync(STATE_FILE, "utf8")); } catch { return {}; }
}

function writeState(s) {
  mkdirSync(STATE_DIR, { recursive: true });
  const tmp = `${STATE_FILE}.${process.pid}`;
  writeFileSync(tmp, JSON.stringify(s, null, 2) + "\n");
  renameSync(tmp, STATE_FILE);
}

/** Change the agent Chrome's part of the state file. */
export function updateAgentState(fn) {
  const s = readState();
  s.agent = fn(s.agent || {});
  writeState(s);
}

// On a Mac, Chrome treats a tab that is not the shown tab of its window as covered and stops it:
// scripts hang, screenshots time out. Turning that check off keeps every tab of the window running.
const AWAKE_FLAG = "--disable-features=MacWebContentsOcclusionChecker";

/** The kernel's short name for a program (macOS keeps 16 characters), as an exact pgrep pattern. */
export function pgrepName(chromePath) {
  const base = chromePath.split("/").pop() || "";
  return base.slice(0, 16).replace(/[\\^$.|?*+()[\]{}]/g, "\\$&");
}

/** Process ids of the programs named like chromePath, every user; [] when none. Never reads a command line. */
function pidsNamed(chromePath) {
  try {
    const out = execFileSync("pgrep", ["-x", pgrepName(chromePath)], { encoding: "utf8", timeout: 5000, stdio: ["ignore", "pipe", "ignore"] });
    return out.split(/\s+/).filter((x) => /^\d+$/.test(x));
  } catch { return []; }   // exit 1: none running
}

/**
 * Every Chrome main process on this Mac with its folder and port.
 *
 * 2026-12-08: this was `ps -axww`, the command line of every process on the Mac, on every watch pass
 * (twice a minute) and every tool call of every agent's tool server. Reading another process's command
 * line reads its memory; on an overloaded Mac those reads stuck in the kernel (kill -9 cannot end one)
 * and 49 piled up at load 588. Now pgrep (the kernel's process list, no command lines) finds the
 * Chrome programs, and ps reads only theirs: none at all while Chrome is closed.
 */
export function chromeProcesses(chromePath) {
  const pids = pidsNamed(chromePath);
  if (!pids.length) return [];
  let out = "";
  try { out = execFileSync("ps", ["-ww", "-o", "pid=,command=", "-p", pids.join(",")], { encoding: "utf8", maxBuffer: 8 << 20, stdio: ["ignore", "pipe", "ignore"] }); } catch (e) { out = e.stdout ? String(e.stdout) : ""; }
  const list = [];
  for (const line of out.split("\n")) {
    const m = line.match(/^\s*(\d+)\s+(.*)$/);
    if (!m) continue;
    const cmd = m[2];
    if (!(cmd === chromePath || cmd.startsWith(chromePath + " "))) continue;
    if (/\s--type=/.test(cmd)) continue; // a helper, not a main process
    const dir = (cmd.match(/--user-data-dir=(.+?)(?= --|\s+(?:about:|https?:)|$)/) || [])[1];
    const port = (cmd.match(/--remote-debugging-port=(\d+)/) || [])[1];
    list.push({
      pid: Number(m[1]),
      folder: dir ? real(dir.trim()) : null,
      port: port === undefined ? null : Number(port),
      pipe: cmd.includes("--remote-debugging-pipe"),
      headless: /--headless(\s|=|$)/.test(cmd),
    });
  }
  return list;
}

export function findRunning(cfg, folder) {
  const f = real(folder);
  // A second start on the same folder hands its work to the running Chrome and exits: the oldest one
  // (lowest process id) is the real one.
  const p = chromeProcesses(cfg.chrome).filter((x) => x.folder === f).sort((a, b) => a.pid - b.pid)[0];
  if (!p) return null;
  if (p.port === 0) {
    try { p.port = Number(readFileSync(join(f, "DevToolsActivePort"), "utf8").split("\n")[0]) || null; } catch { p.port = null; }
  }
  return p;
}

/** Is this process still there (any user's; EPERM means alive)? */
export function pidAlive(pid) {
  if (!pid) return false;
  try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; }
}

/** The agent Chrome's main process, or null. */
export function findAgentChrome(cfg) {
  return findRunning(cfg, cfg.agent.folder);
}

export async function portAlive(port, ms = 1500) {
  if (!port) return null;
  try {
    const r = await fetch(`http://127.0.0.1:${port}/json/version`, { signal: AbortSignal.timeout(ms) });
    if (!r.ok) return null;
    return await r.json();
  } catch { return null; }
}

function portFree(port) {
  return new Promise((res) => {
    const s = createServer();
    s.once("error", () => res(false));
    s.listen(port, "127.0.0.1", () => s.close(() => res(true)));
  });
}

async function freePort(preferred) {
  if (preferred && (await portFree(preferred))) return preferred;
  return new Promise((res, rej) => {
    const s = createServer();
    s.once("error", rej);
    s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => res(p)); });
  });
}

/**
 * Start Chrome so that no agent owns it, and hidden. Agent apps reap what an agent leaves running
 * (T3 Code kills every process an agent's CLI started about two minutes after its turn), so on a Mac
 * it starts through LaunchServices: its parent is launchd, never an agent. `-g`: it does not come to
 * the front; `-j`: it starts hidden, so the window it gets later stays out of sight. Elsewhere, or if
 * that fails, a detached child.
 */
export function launchChrome(chromePath, args) {
  const app = process.platform === "darwin" && (chromePath.match(/^(.+?\.app)\/Contents\/MacOS\/[^/]+$/) || [])[1];
  if (app) {
    const r = spawnSync("/usr/bin/open", ["-n", "-g", "-j", "-a", app, "--args", ...args], { stdio: "ignore", timeout: 15000 });
    if (r.status === 0) return { via: "launchservices", pid: null };
  }
  const child = spawn(chromePath, args, { detached: true, stdio: "ignore" });
  child.unref();
  return { via: "child", pid: child.pid };
}

export async function withLock(name, fn, { staleMs = 45000 } = {}) {
  const dir = join(STATE_DIR, "locks", name);
  mkdirSync(join(STATE_DIR, "locks"), { recursive: true });
  for (let i = 0; ; i++) {
    try { mkdirSync(dir); break; } catch {
      try { if (Date.now() - statSync(dir).mtimeMs > staleMs) { rmSync(dir, { recursive: true, force: true }); continue; } } catch {}
      if (i > 400) throw new Error(`another step on the agent Chrome (${name}) is stuck; try again`);
      await sleep(150);
    }
  }
  try { return await fn(); } finally { rmSync(dir, { recursive: true, force: true }); }
}

/** The flags the agent Chrome always runs with. */
function agentArgs(cfg, port) {
  return [
    `--user-data-dir=${cfg.agent.folder}`,
    `--profile-directory=${cfg.agent.profile}`,
    `--remote-debugging-port=${port}`,
    "--remote-debugging-address=127.0.0.1",
    "--no-first-run",
    "--no-default-browser-check",
    // No window at start: the first window is made later, in the background (ensureWindow).
    "--no-startup-window",
    // Sign-ins kept only for the browser session (no end date) survive the idle quit and restart.
    "--restore-last-session",
    "--disable-backgrounding-occluded-windows",
    // Most agent tabs sit in the background of the one window: keep them running and drawing.
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    AWAKE_FLAG,
    ...(cfg.chromeArgs || []),
  ];
}

function guardFolder(folder) {
  const f = real(folder);
  if (f === EVERYDAY || f.startsWith(EVERYDAY + "/")) {
    throw new Error("the everyday Chrome folder is never used by Neo Browser; give the agent Chrome its own folder");
  }
}

/** The one profile's folder. */
export const profileDir = (cfg) => join(cfg.agent.folder, cfg.agent.profile);

/**
 * Settings the profile needs, written only while the agent Chrome is closed (Chrome keeps them in
 * memory and writes them back over any change made under it): no "sign in to Chrome?" offers after a
 * web sign-in (quiet.mjs), and a clean last exit, so the first window shows no "Restore pages?" offer.
 */
function prepareProfile(cfg) {
  const dir = profileDir(cfg);
  quietProfileFolder(dir);
  const f = join(dir, "Preferences");
  try {
    const p = JSON.parse(readFileSync(f, "utf8"));
    if (p.profile && p.profile.exit_type && p.profile.exit_type !== "Normal") {
      p.profile.exit_type = "Normal";
      const tmp = `${f}.neo-${process.pid}`;
      writeFileSync(tmp, JSON.stringify(p));
      renameSync(tmp, f);
    }
  } catch {}
}

/**
 * Make sure the agent Chrome runs with its port. Returns { port, pid, launched, headless }.
 * It starts hidden with no window and never comes to the front. Throws BusyError when the agent Chrome
 * is open without a usable port.
 */
export async function ensureAgentChrome(cfg) {
  guardFolder(cfg.agent.folder);
  if (!existsSync(cfg.chrome)) throw new Error(`Google Chrome is not installed at ${cfg.chrome}`);
  return withLock("agent-chrome", async () => {
    const run = findAgentChrome(cfg);
    if (run) {
      if (run.port && (await portAlive(run.port))) {
        noteAgent(run, false);
        return { port: run.port, pid: run.pid, launched: false, headless: run.headless };
      }
      throw new BusyError(
        `the agent Chrome is already open without its remote control port (process ${run.pid}${run.pipe ? ", held by another script" : ""}). Quit that Chrome, then try again`,
      );
    }
    mkdirSync(profileDir(cfg), { recursive: true });
    prepareProfile(cfg);
    const port = await freePort(cfg.agent.port);
    const args = agentArgs(cfg, port);
    let started = launchChrome(cfg.chrome, args);
    for (let i = 0; i < 100; i++) {
      // A start the Mac dropped (no Chrome for the folder after about 8 seconds): ask once more.
      if (i === 40 && !findAgentChrome(cfg)) started = launchChrome(cfg.chrome, args);
      if (await portAlive(port, 800)) {
        const run = findAgentChrome(cfg) || { pid: started.pid, port, headless: false };
        run.port = port;
        noteAgent(run, true);
        log("start", { via: started.via });
        return { port, pid: run.pid, launched: true, headless: run.headless };
      }
      await sleep(200);
    }
    const seen = findAgentChrome(cfg);
    throw new Error(`the agent Chrome did not open its port within 20 seconds (started by ${started.via}; ${seen ? `running as process ${seen.pid}, port ${seen.port}` : "no Chrome process for its folder"})`);
  });
}

// attached: the last time a session or script took the agent Chrome. It restarts the idle clock
// (idle.mjs), so a Chrome about to quit stays for the tab being opened now.
function noteAgent(run, launched) {
  const now = new Date().toISOString();
  updateAgentState((a) => {
    const same = a.pid === run.pid && !launched;
    return { pid: run.pid, port: run.port, started: same && a.started ? a.started : now, attached: now };
  });
}

/** The tabs of the agent Chrome (DevTools windows and Chrome's own dialogs and bubbles left out). */
export const pagesOf = (targets) => targets.filter((t) => t.type === "page" && !t.url.startsWith("devtools://")
  && !isSigninOffer(t.url) && !/^chrome:\/\/[^/]*\.top-chrome\//.test(t.url));

const blankMark = (mark) => `about:blank#${mark}`;
const newMark = () => `neo-${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

async function findMarked(cdp, mark, ms = 8000) {
  for (let i = 0; i * 100 < ms; i++) {
    const p = (await cdp.targets()).find((t) => t.type === "page" && t.url.includes(`#${mark}`));
    if (p) return p;
    await sleep(100);
  }
  return null;
}

/** The windows of the agent Chrome: [{ windowId, tabs, state }]. */
export async function windowsOf(cdp) {
  const byWindow = new Map();
  for (const t of pagesOf(await cdp.targets())) {
    const w = await cdp.send("Browser.getWindowForTarget", { targetId: t.targetId }).catch(() => null);
    if (!w) continue;
    const row = byWindow.get(w.windowId) || { windowId: w.windowId, tabs: 0, state: w.bounds && w.bounds.windowState };
    row.tabs++;
    byWindow.set(w.windowId, row);
  }
  return [...byWindow.values()];
}

/**
 * A new background tab in the agent Chrome's one window, starting Chrome when it is not running. When
 * Chrome has no window (just started, or its last tab closed), the tab is made with its window, in the
 * background, while the app is hidden, so nothing shows on any screen. Never a second window for an
 * agent, never the front. Returns { targetId, mark, port, pid, launched }.
 */
export async function openTab(cfg, { url = null } = {}) {
  const run = await ensureAgentChrome(cfg);
  const cdp = await connectCdp(run.port);
  try {
    const mark = newMark();
    const target = blankMark(mark);
    await withLock("agent-window", async () => {
      const hasWindow = pagesOf(await cdp.targets()).length > 0;
      if (!hasWindow) {
        // The person may have shown the agent Chrome (its Dock icon) and closed its window since: hide
        // it again first, so the new window stays out of sight. Never while it is the app in front.
        hideApp(run.pid);
        await cdp.send("Target.createTarget", { url: target, newWindow: true, background: true });
        log("window", { launched: run.launched });
      } else {
        // The remote control puts a background tab into the window Chrome used last: the one window.
        await cdp.send("Target.createTarget", { url: target, background: true });
      }
    });
    const page = await findMarked(cdp, mark, 8000);
    if (!page) throw new Error("Chrome opened the tab but it never showed up");
    if (url) await cdp.inside(page.targetId, "Page.navigate", { url }, 15000).catch(() => {});
    return { targetId: page.targetId, mark, port: run.port, pid: run.pid, launched: run.launched };
  } finally { cdp.close(); }
}

/** @deprecated name kept for scripts written before 2026-12-07: every hat now shares the one window. */
export const openInHat = (cfg, _hat, opts = {}) => openTab(cfg, opts);

/**
 * Quit the agent Chrome politely (it saves its cookies and settings first). The idle quit (idle.mjs)
 * and a person's `neo-browser stop` do this. Returns true when it was running and is gone now.
 */
export async function stopAgentChrome(cfg, { why = "asked" } = {}) {
  const run = findAgentChrome(cfg);
  if (!run) return false;
  let polite = false;
  if (run.port) {
    try { const cdp = await connectCdp(run.port, { timeout: 4000 }); try { await cdp.send("Browser.close", {}, undefined, 4000).catch(() => {}); polite = true; } finally { cdp.close(); } } catch {}
  }
  // Wait on its process id (no process listing): up to 15 s polite, then SIGTERM and 15 s more.
  for (let i = 0; i < 75 && pidAlive(run.pid); i++) await sleep(200);
  if (pidAlive(run.pid)) { try { process.kill(run.pid, "SIGTERM"); } catch {} polite = false; for (let i = 0; i < 75 && pidAlive(run.pid); i++) await sleep(200); }
  const gone = !pidAlive(run.pid) && !findAgentChrome(cfg);
  if (gone) updateAgentState(() => ({ quit: new Date().toISOString(), why }));
  log("quit", { why, polite, gone });
  return gone;
}

/** The Google account Chrome itself is signed in to in a profile folder, or null (read from its files). */
export function signedInAs(dir) {
  try {
    const prefs = JSON.parse(readFileSync(join(dir, "Preferences"), "utf8"));
    const a = (prefs.account_info || []).find((x) => x && x.email);
    return a ? a.email : null;
  } catch { return null; }
}

const LOG_FILE = join(STATE_DIR, "log.jsonl");
export function log(tool, extra) {
  try { appendFileSync(LOG_FILE, JSON.stringify({ t: new Date().toISOString(), pid: process.pid, tool, ok: true, ...extra }) + "\n"); } catch {}
}

/** Is the agent Chrome the app in front (a person is using it)? */
export function agentInFront(pid) {
  const f = frontApp();
  return !!(f && pid && f.pid === pid);
}
