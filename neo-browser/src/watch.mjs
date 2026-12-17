// The watch job: tidies the agent Chrome and quits it once nobody uses it. It never starts Chrome and
// never opens, shows or moves a window.
//
// Run at login by the Mac's launcher (launchd, KeepAlive) as `neo-browser watch`. Every pass (30 s):
//   1. closes agent tabs whose session is gone or idle (tidy.mjs);
//   2. quits the agent Chrome after cfg.agent.idleQuitMs with no agent tab (idle.mjs);
//   3. answers "no" to Chrome's own "sign in to Chrome?" offers left open 10 minutes (quiet.mjs).
// Replaces the keep-alive job of 2026-12-03..07, which started the agent Chrome and kept a window open
// for every hat (the person, 2026-12-07: "you always have chrome open when you're not using it").
import { loadConfig } from "./config.mjs";
import { findAgentChrome } from "./chrome.mjs";
import { idleCheck } from "./idle.mjs";
import { connectCdp } from "./cdp.mjs";
import { declineSigninOffers } from "./quiet.mjs";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const say = (s) => console.log(`${new Date().toISOString()} ${s}`);

export const OFFER_GRACE_MS = 10 * 60 * 1000;
const OFFERS_SEEN = new Map(); // offer target id -> first seen (this process)

async function leftoverOffers(cfg) {
  const run = findAgentChrome(cfg);
  if (!run || !run.port) return [];
  const cdp = await connectCdp(run.port);
  try { return await declineSigninOffers(cdp, { seen: OFFERS_SEEN, olderThan: OFFER_GRACE_MS }); } finally { cdp.close(); }
}

/** One pass. Returns { idle, offers }. */
export async function watchPass(cfg) {
  const idle = await idleCheck(cfg);
  const offers = idle.state === "closed" || idle.state === "quit" ? [] : await leftoverOffers(cfg).catch(() => []);
  return { idle, offers };
}

/** Passes for good (the launchd job). Prints a line only when the state changes. */
export async function watch({ everyMs = 30000 } = {}) {
  let last = "";
  for (;;) {
    try {
      const cfg = loadConfig();
      const r = await watchPass(cfg);
      const i = r.idle;
      const line = `agent Chrome ${i.state}${i.why ? ` (${i.why})` : ""}${r.offers.length ? `; sign-in offers answered: ${r.offers.map((o) => o.how).join(", ")}` : ""}`;
      if (line !== last || i.state === "quit") say(line);
      last = line;
    } catch (e) {
      say(`pass failed: ${String(e.message || e).slice(0, 300)}`);
    }
    await sleep(everyMs);
  }
}
