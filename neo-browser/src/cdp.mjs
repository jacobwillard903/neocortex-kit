// A small raw remote control client for the agent Chrome. The driver (patchright-core) cannot send a
// command through a session it did not make, and the profile steps need exactly that: a command run
// inside one profile's own extension worker (chrome.mjs openInHat). Node 20 has no WebSocket of its
// own, so this uses the one the driver ships.
import { ws as WebSocketClient } from "patchright-core/lib/utilsBundle";

export async function connectCdp(port, { timeout = 10000 } = {}) {
  const ver = await (await fetch(`http://127.0.0.1:${port}/json/version`, { signal: AbortSignal.timeout(timeout) })).json();
  const sock = new WebSocketClient(ver.webSocketDebuggerUrl, { perMessageDeflate: false, maxPayload: 256 * 1024 * 1024 });
  await new Promise((res, rej) => {
    const t = setTimeout(() => rej(new Error("Chrome's remote control did not answer")), timeout);
    sock.once("open", () => { clearTimeout(t); res(); });
    sock.once("error", (e) => { clearTimeout(t); rej(e); });
  });
  let n = 0;
  const waiting = new Map();
  const listeners = new Map(); // method -> Set(fn(params, sessionId))
  sock.on("message", (data) => {
    let m;
    try { m = JSON.parse(String(data)); } catch { return; }
    if (m.id && waiting.has(m.id)) { const w = waiting.get(m.id); waiting.delete(m.id); clearTimeout(w.t); m.error ? w.rej(new Error(m.error.message)) : w.res(m.result); return; }
    if (m.method && listeners.has(m.method)) for (const fn of listeners.get(m.method)) { try { fn(m.params || {}, m.sessionId); } catch {} }
  });
  sock.on("close", () => { for (const w of waiting.values()) { clearTimeout(w.t); w.rej(new Error("Chrome's remote control closed")); } waiting.clear(); });
  const send = (method, params = {}, sessionId, ms = timeout) => new Promise((res, rej) => {
    if (sock.readyState !== 1) return rej(new Error("Chrome's remote control is closed"));
    const id = ++n;
    const t = setTimeout(() => { waiting.delete(id); rej(new Error(`${method} timed out`)); }, ms);
    waiting.set(id, { res, rej, t });
    sock.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });
  return {
    send,
    targets: async () => (await send("Target.getTargets")).targetInfos,
    /** Run one command inside a target (attach, send, detach). */
    async inside(targetId, method, params, ms) {
      const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
      try { return await send(method, params, sessionId, ms); } finally { send("Target.detachFromTarget", { sessionId }).catch(() => {}); }
    },
    /** Listen for an event; returns a function that stops listening. */
    on(method, fn) {
      if (!listeners.has(method)) listeners.set(method, new Set());
      listeners.get(method).add(fn);
      return () => listeners.get(method).delete(fn);
    },
    close() { try { sock.close(); } catch {} },
  };
}

export async function withCdp(port, fn) {
  const cdp = await connectCdp(port);
  try { return await fn(cdp); } finally { cdp.close(); }
}
