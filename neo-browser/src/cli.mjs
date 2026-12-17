#!/usr/bin/env node
// neo-browser: the one agent Chrome, one window, every agent a tab.
//
//   neo-browser open --as <hat> [url] [--folder <dir>]   open the url in a new background tab of the one
//                                                        window, never taking the keyboard; the tab is a
//                                                        person's: no sweep closes it
//   neo-browser tab --as <hat> [url] [--json]            a tab for a script: made the same way, owned by
//                 [--folder <dir>] [--owner <pid>]       the calling process (closed once it is gone);
//                                                        prints the remote control address and tab id
//   neo-browser status [--json]                          the agent Chrome: running, windows, tabs, idle
//   neo-browser which [folder]                           the hat a folder may use
//   neo-browser stop                                     quit the agent Chrome (sign-ins stay saved)
//   neo-browser signin --as <hat>                        open Google's sign-in for the hat's own account (a
//                                                        person's tab), to add it to the shared sign-in
//   neo-browser accounts [--json]                        the Google accounts signed in now, and whose hat
//                                                        each is, asked of Google in a background tab
//   neo-browser watch                                    the watch job (launchd, at login): tidy, and quit
//                                                        the agent Chrome once idle (`keepalive` too)
//   neo-browser hats                                     the hat list and where it comes from
import { loadConfig } from "./config.mjs";
import { resolveHat, WallError, estatePath, sessionFolder } from "./walls.mjs";
import { findAgentChrome, portAlive, stopAgentChrome, signedInAs, profileDir, openTab, readState, windowsOf, BusyError } from "./chrome.mjs";
import { record, entries } from "./tidy.mjs";
import { googleUrlFor } from "./google.mjs";

const argv = process.argv.slice(2);
const cmd = argv[0];
const opt = (name) => { const i = argv.indexOf(name); return i > 0 ? argv[i + 1] : undefined; };
const flag = (name) => argv.includes(name);
const positional = argv.slice(1).filter((a, i, all) => !a.startsWith("--") && !(i > 0 && ["--as", "--folder", "--owner"].includes(all[i - 1])));

function die(msg, code = 1) { console.error(`neo-browser: ${msg}`); process.exit(code); }

/** A person at a terminal outside the NeoCortex folder may pick any hat. Agents and
 *  scripts (no terminal) and anyone inside the folder go through the walls. */
function pickHat(cfg, hat, folder) {
  const rel = estatePath(cfg, folder ? folder : sessionFolder());
  if (rel === null && process.stdin.isTTY && process.stdout.isTTY && hat) {
    if (!cfg.hats[hat]) die(`there is no hat called ${hat}; hats: ${Object.keys(cfg.hats).join(", ")}`);
    return hat;
  }
  return resolveHat(cfg, { hat, folder }).hat;
}

async function main() {
  const cfg = loadConfig();
  if (!cmd || cmd === "help" || flag("--help")) {
    console.log("neo-browser open --as <hat> [url] | tab --as <hat> [url] [--json] | status [--json] | which [folder] | stop | signin --as <hat> | accounts [--json] | watch | hats");
    return;
  }
  if (cmd === "hats") {
    console.log(`hats from ${cfg.source}; agent Chrome folder ${cfg.agent.folder}, profile ${cfg.agent.profile}`);
    for (const h of Object.values(cfg.hats)) console.log(`  ${h.id.padEnd(12)}${h.account ? ` ${h.account}` : ""}`);
    console.log(`walls: ${cfg.walls.map((w) => `${w.path} -> ${w.hat}`).join(", ") || "none"}; everything else -> ${cfg.defaultHat}`);
    return;
  }
  if (cmd === "which") {
    const f = positional[0];
    try { console.log(resolveHat(cfg, f ? { base: f } : {}).hat); } catch (e) { die(e.message, 3); }
    return;
  }
  if (cmd === "status") {
    const run = findAgentChrome(cfg);
    const alive = run && run.port ? !!(await portAlive(run.port)) : false;
    const state = run ? (alive ? "running" : "open without the agent port") : "closed";
    let windows = [];
    if (alive) {
      const { connectCdp } = await import("./cdp.mjs");
      try { const cdp = await connectCdp(run.port); try { windows = await windowsOf(cdp); } finally { cdp.close(); } } catch {}
    }
    const { appHidden } = await import("./front.mjs");
    const marks = entries();
    const st = readState().agent || {};
    const out = {
      state, port: alive ? run.port : null, pid: run ? run.pid : null, hidden: run ? appHidden(run.pid) : null,
      windows: windows.length, tabs: windows.reduce((n, w) => n + w.tabs, 0),
      agentTabs: marks.filter((e) => !e.person).length, keptForPerson: marks.filter((e) => e.person).length,
      idleSince: st.pid === (run && run.pid) ? st.idleSince || null : null, idleQuitMinutes: cfg.agent.idleQuitMs / 60000,
      profile: profileDir(cfg), signedInToChromeAs: signedInAs(profileDir(cfg)),
    };
    if (flag("--json")) console.log(JSON.stringify(out));
    else {
      console.log(`agent Chrome: ${state}${alive ? ` on 127.0.0.1:${run.port}, process ${run.pid}${out.hidden ? ", hidden" : ""}` : ""} (${out.profile})`);
      if (alive) console.log(`  ${out.windows} window(s), ${out.tabs} tab(s); agent tabs ${out.agentTabs}, kept for a person ${out.keptForPerson}${out.idleSince ? `; idle since ${out.idleSince}, quits after ${out.idleQuitMinutes} minutes` : ""}`);
    }
    return;
  }
  if (cmd === "stop") {
    console.log((await stopAgentChrome(cfg, { why: "neo-browser stop" })) ? "stopped the agent Chrome" : "the agent Chrome was not running");
    return;
  }
  if (cmd === "accounts") {
    // Google's own list of the accounts signed in to the one profile (the one Chrome itself asks for).
    const { connectCdp } = await import("./cdp.mjs");
    const LIST = "https://accounts.google.com/ListAccounts?gpsia=1&source=ChromiumBrowser&json=standard";
    const t = await openTab(cfg, { url: LIST });
    record(t.targetId, cfg.defaultHat, t.port);
    let rows = [];
    const cdp = await connectCdp(t.port);
    try {
      let body = "";
      for (let i = 0; i < 40 && !body.includes("gaia.l.a"); i++) {
        await new Promise((r) => setTimeout(r, 250));
        body = (await cdp.inside(t.targetId, "Runtime.evaluate", { expression: "document.body ? document.body.innerText : ''", returnByValue: true }, 5000).catch(() => ({}))).result?.value || "";
      }
      const list = body.includes("[") ? JSON.parse(body.slice(body.indexOf("[")))[1] || [] : [];
      // Each row: [kind, 1, name, email, photo, signedIn(1)|expired(0), ...]
      rows = list.map((a, i) => ({ index: i, email: String(a[3]).toLowerCase(), signedIn: a[5] === 1 }));
    } finally {
      await cdp.send("Target.closeTarget", { targetId: t.targetId }).catch(() => {});
      cdp.close();
    }
    const out = Object.values(cfg.hats).map((h) => {
      const r = rows.find((x) => x.email === h.account);
      return { hat: h.id, account: h.account, state: !h.account ? "no Google account" : r ? (r.signedIn ? "signed in" : "signed out (expired)") : "not added" };
    });
    const others = rows.filter((r) => !Object.values(cfg.hats).some((h) => h.account === r.email));
    if (flag("--json")) console.log(JSON.stringify({ hats: out, others }));
    else {
      for (const r of out) console.log(`${r.hat.padEnd(12)} ${String(r.account || "").padEnd(30)} ${r.state}`);
      for (const r of others) console.log(`${"(no hat)".padEnd(12)} ${r.email.padEnd(30)} ${r.signedIn ? "signed in" : "signed out (expired)"}`);
    }
    return;
  }
  if (cmd === "watch" || cmd === "keepalive") {
    // `keepalive` is the old job's name (2026-12-03..07): it now runs the watch, which never starts
    // Chrome or opens a window.
    const { watch } = await import("./watch.mjs");
    await watch();
    return;
  }
  if (cmd === "signin") {
    // Setup: add the hat's Google account to the shared sign-in, in a person's tab (the tool's login
    // hook can finish it from the vault when an agent opens the same page).
    const hat = opt("--as") || die("signin needs --as <hat>");
    if (!cfg.hats[hat]) die(`there is no hat called ${hat}`);
    const acct = cfg.hats[hat].account;
    const page = acct
      ? `https://accounts.google.com/AddSession?continue=${encodeURIComponent(`https://myaccount.google.com/?authuser=${acct}`)}&Email=${encodeURIComponent(acct)}`
      : `https://accounts.google.com/AddSession?continue=${encodeURIComponent("https://myaccount.google.com/")}`;
    const t = await openTab(cfg, { url: page });
    record(t.targetId, hat, t.port, { person: true });
    console.log(`${hat}: Google's sign-in${acct ? ` for ${acct}` : ""} is open in a background tab of the agent Chrome (its Dock icon)`);
    return;
  }
  if (cmd === "tab" || cmd === "open") {
    const hat = pickHat(cfg, opt("--as"), opt("--folder"));
    const raw = positional[0] || null;
    const url = raw ? googleUrlFor(cfg, hat, /^[a-z]+:/i.test(raw) ? raw : `https://${raw}`).url : null;
    const before = findAgentChrome(cfg);
    const t = await openTab(cfg, { url });
    if (cmd === "open") {
      // A person's tab: no sweep closes it.
      record(t.targetId, hat, t.port, { person: true });
      const out = { hat, port: t.port, pid: t.pid, launched: !before, cdp: `http://127.0.0.1:${t.port}` };
      console.log(flag("--json") ? JSON.stringify(out) : `${hat}: agent Chrome ${before ? "already running" : "started"} on 127.0.0.1:${t.port}${url ? `, opened ${url}` : ""}`);
      return;
    }
    // For a script that drives a page itself: it uses that tab only (attach to targetId) and closes it
    // when done; it closes by itself once the owner process is gone.
    const owner = Number(opt("--owner")) || process.ppid;
    record(t.targetId, hat, t.port, { pid: owner });
    const ver = await portAlive(t.port);
    const out = { hat, port: t.port, cdp: `http://127.0.0.1:${t.port}`, targetId: t.targetId, ws: `ws://127.0.0.1:${t.port}/devtools/page/${t.targetId}`, browserWs: ver && ver.webSocketDebuggerUrl, owner };
    console.log(flag("--json") ? JSON.stringify(out) : `${hat}: tab ${t.targetId} on 127.0.0.1:${t.port}`);
    return;
  }
  die(`unknown command ${cmd}`);
}

main().catch((e) => {
  if (e instanceof WallError) die(`refused: ${e.message}`, 3);
  if (e instanceof BusyError) die(e.message, 4);
  die(e.message || String(e));
});
