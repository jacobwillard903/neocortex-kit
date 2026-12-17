// For a script that drives a website itself (a submit run, a reader): a background tab in the one
// agent Chrome's one window. Never a Chrome or a window of its own, never the keyboard.
//
//   import { hatTab } from "<kit>/neo-browser/src/script.mjs";
//   const tab = await hatTab("school", { folder: import.meta.dirname, url });
//   ... drive tab.page (patchright), or attach to tab.targetId over tab.cdp yourself ...
//   await tab.close();
//
// The tab belongs to the script: the tidy-up closes it once the script's process is gone, so a crash
// leaves nothing behind, and the agent Chrome quits by itself once no tab is left for a while. Never
// call browser.close() on the agent Chrome: it would close every agent's tabs. The walls hold: the hat
// must be one the script's folder may use, and a Google address opens as that hat's own account.
import { loadConfig } from "./config.mjs";
import { resolveHat } from "./walls.mjs";
import { openTab, portAlive } from "./chrome.mjs";
import { record, forget } from "./tidy.mjs";
import { guardWebAuthn } from "./quiet.mjs";
import { googleUrlFor } from "./google.mjs";

export { guardWebAuthn };

/** A tab for this script: { hat, port, cdp, targetId, ws } with no driver attached. */
export async function hatTarget(hat, { folder, url } = {}) {
  const cfg = loadConfig();
  const h = resolveHat(cfg, { hat, base: folder || process.cwd() }).hat;
  const t = await openTab(cfg, { url: url ? googleUrlFor(cfg, h, url).url : null });
  record(t.targetId, h, t.port, { pid: process.pid });
  const ver = await portAlive(t.port);
  return {
    hat: h, port: t.port, cdp: `http://127.0.0.1:${t.port}`, targetId: t.targetId,
    ws: `ws://127.0.0.1:${t.port}/devtools/page/${t.targetId}`, browserWs: ver && ver.webSocketDebuggerUrl,
    async close() { await fetch(`http://127.0.0.1:${t.port}/json/close/${t.targetId}`).catch(() => {}); forget(t.targetId); },
  };
}

/** The same tab with a patchright page on it: { ...hatTarget, browser, page }. */
export async function hatTab(hat, opts = {}) {
  const t = await hatTarget(hat, opts);
  const { chromium } = await import("patchright-core");
  const browser = await chromium.connectOverCDP(t.cdp, { timeout: 20000 });
  let page = null;
  for (let i = 0; i < 80 && !page; i++) {
    for (const p of browser.contexts()[0].pages()) {
      const s = await p.context().newCDPSession(p).catch(() => null);
      if (!s) continue;
      const id = await s.send("Target.getTargetInfo").then((r) => r.targetInfo.targetId).catch(() => null);
      s.detach().catch(() => {});
      if (id === t.targetId) { page = p; break; }
    }
    if (!page) await new Promise((r) => setTimeout(r, 100));
  }
  if (!page) { await t.close(); throw new Error("the tab opened but the driver never saw it"); }
  // Passkey requests answer to a made-up key while this script runs, never the Mac's passkey sheet,
  // which brings Chrome to the front (quiet.mjs). A hatTarget script that attaches itself does the same:
  // guardWebAuthn(page) on its own patchright page.
  await guardWebAuthn(page);
  return { ...t, browser, page, async close() { await page.close().catch(() => {}); forget(t.targetId); } };
}
