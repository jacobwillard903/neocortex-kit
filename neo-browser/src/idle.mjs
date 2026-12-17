// The agent Chrome quits by itself once nobody uses it (the person, 2026-12-07: "you always have chrome
// open when you're not using it"). The next agent that needs a page starts it again, hidden.
//
// In use means any of:
//   - an agent's tab is open (a tab file whose session is alive; tidy.mjs closes the rest first);
//   - a tab kept for a person is open and was kept or used in the last PERSON_HOLD_MS;
//   - the agent Chrome is the app in front (a person is looking at it).
// Not in use for the whole of cfg.agent.idleQuitMs (10 minutes by default): it quits politely, so its
// cookies are saved; sign-ins kept only for the browser session survive too (chrome.mjs starts it
// with --restore-last-session). Run by the watch job (watch.mjs) and by every tool server's tidy-up.
import { findAgentChrome, stopAgentChrome, agentInFront, readState, updateAgentState, withLock } from "./chrome.mjs";
import { entries, sweep, pages, alive } from "./tidy.mjs";

export const PERSON_HOLD_MS = 2 * 60 * 60 * 1000;

/** Why the agent Chrome counts as in use now, or null when it is not. Pure, for the tests. */
export function inUse({ marks, open, front, now = Date.now() }) {
  const live = new Set(open);
  const agent = marks.filter((e) => !e.person && live.has(e.targetId) && alive(e.pid));
  if (agent.length) return `${agent.length} agent tab${agent.length > 1 ? "s" : ""} open`;
  const person = marks.filter((e) => e.person && live.has(e.targetId) && now - e.used <= PERSON_HOLD_MS);
  if (person.length) return `${person.length} tab${person.length > 1 ? "s" : ""} kept for a person`;
  if (front) return "a person has it in front";
  return null;
}

/**
 * One idle check: tidy first, then quit the agent Chrome when it has not been in use for
 * cfg.agent.idleQuitMs. Returns { state: "closed" | "in use" | "idle" | "quit" | "unknown", why?, idleFor? }.
 */
export async function idleCheck(cfg, { now = Date.now() } = {}) {
  return withLock("idle-check", async () => {
    const run = findAgentChrome(cfg);
    if (!run) return { state: "closed" };
    await sweep().catch(() => {});
    const list = run.port ? await pages(run.port) : null;
    if (!Array.isArray(list)) return { state: "unknown", why: "the agent Chrome does not answer" };
    const st = readState().agent || {};
    const fresh = st.pid === run.pid && st.attached && now - Date.parse(st.attached) < 60000;
    const why = fresh ? "an agent took it a moment ago" : inUse({ marks: entries(), open: list.map((p) => p.id), front: agentInFront(run.pid), now });
    if (why) {
      if (st.idleSince) updateAgentState((a) => { delete a.idleSince; return a; });
      return { state: "in use", why };
    }
    const since = st.pid === run.pid && st.idleSince ? Date.parse(st.idleSince) : null;
    if (!since) { updateAgentState((a) => ({ ...a, idleSince: new Date(now).toISOString() })); return { state: "idle", idleFor: 0 }; }
    const idleFor = now - since;
    if (idleFor < cfg.agent.idleQuitMs) return { state: "idle", idleFor };
    const gone = await stopAgentChrome(cfg, { why: `no agent tab for ${Math.round(idleFor / 60000)} minutes` });
    return { state: gone ? "quit" : "idle", idleFor };
  }, { staleMs: 60000 });
}
