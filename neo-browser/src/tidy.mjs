// Keep the agent Chrome tidy without ever closing a page a person is using.
//
// Every tab an agent makes is one small file in TABS_DIR, written only by the session that owns it,
// so two sessions never race on one file. An agent tab closes when its session ends (the agent is
// done), when its session is gone, or after IDLE_MS unused.
//
// A tab handed to a person (`neo-browser open`, or an agent's keep) is marked person: no sweep
// closes it. Its mark goes once the tab itself is gone. A page the person opened by hand has no file
// at all, so no sweep closes it either.
//
// The agent Chrome itself quits once no agent tab has been open for a while (idle.mjs; the person,
// 2026-12-07: "you always have chrome open when you're not using it").
import { mkdirSync, readdirSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { STATE_DIR } from "./config.mjs";

export const TABS_DIR = join(STATE_DIR, "tabs");
export const IDLE_MS = 15 * 60 * 1000;

export const alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === "EPERM"; } };
const file = (targetId) => join(TABS_DIR, `${targetId}.json`);

/**
 * Mark a tab as this session's and as used now. person: the tab is a person's, never closed by a
 * sweep. pid: the process that owns it (default this one); the tab closes once that process is gone.
 */
export function record(targetId, hat, port, { person = false, pid = process.pid } = {}) {
  if (!targetId) return;
  try {
    mkdirSync(TABS_DIR, { recursive: true });
    writeFileSync(file(targetId), JSON.stringify({ hat, port, pid, used: Date.now(), ...(person ? { person: true } : {}) }));
  } catch {}
}

/** A person needs this tab: no sweep closes it, and it holds the agent Chrome open for a while (idle.mjs). */
export function keepForPerson(targetId, hat, port) {
  record(targetId, hat, port, { person: true });
}

export function forget(targetId) {
  if (targetId) try { rmSync(file(targetId), { force: true }); } catch {}
}

export function entries() {
  let names = [];
  try { names = readdirSync(TABS_DIR).filter((n) => n.endsWith(".json")); } catch {}
  const out = [];
  for (const n of names) {
    try { out.push({ targetId: n.slice(0, -5), ...JSON.parse(readFileSync(join(TABS_DIR, n), "utf8")) }); } catch {}
  }
  return out;
}

/** The tabs on a port; "gone" when nothing listens there (that Chrome quit); null when it does not answer. */
export async function pages(port) {
  try {
    const r = await fetch(`http://127.0.0.1:${port}/json/list`, { signal: AbortSignal.timeout(2000) });
    if (!r.ok) return null;
    const list = await r.json();
    return Array.isArray(list) ? list.filter((t) => t.type === "page") : null;
  } catch (e) { return e && e.cause && e.cause.code === "ECONNREFUSED" ? "gone" : null; }
}

async function closeTarget(port, targetId) {
  await fetch(`http://127.0.0.1:${port}/json/close/${targetId}`, { signal: AbortSignal.timeout(2000) }).catch(() => {});
}

/**
 * Close stale agent tabs, and drop the marks of tabs that are gone (a Chrome that quit or does not
 * answer takes its tabs with it). Never closes a person's tab, never quits Chrome.
 */
export async function sweep() {
  const now = Date.now();
  const lists = new Map();
  const listOf = async (port) => { if (!lists.has(port)) lists.set(port, await pages(port)); return lists.get(port); };
  for (const e of entries()) {
    const ps = e.port ? await listOf(e.port) : "gone";
    // Nothing listens on its port (that Chrome quit), or Chrome answers and the tab is not in it: gone.
    if (ps === "gone" || (Array.isArray(ps) && !ps.some((p) => p.id === e.targetId))) { forget(e.targetId); continue; }
    if (!ps) continue; // Chrome busy for a moment: look again next time
    if (e.person) continue;
    if (alive(e.pid) && now - e.used <= IDLE_MS) continue;
    await closeTarget(e.port, e.targetId);
    forget(e.targetId);
  }
}
