// Talk to one Chrome tab over its local debugging port (the Chrome DevTools Protocol).
// Only loopback addresses are allowed: a password never travels off this Mac.

export async function connectTab(cdpUrl, targetId) {
  const u = new URL(cdpUrl);
  if (!["127.0.0.1", "localhost", "[::1]"].includes(u.hostname)) throw new Error("the browser port must be on this Mac (127.0.0.1)");
  const list = await (await fetch(new URL("/json/list", u), { signal: AbortSignal.timeout(5000) })).json();
  const tab = list.find((t) => t.id === targetId);
  if (!tab) throw new Error("that tab is not open in this browser");
  if (!tab.webSocketDebuggerUrl) throw new Error("another tool holds that tab exclusively");
  const WS = globalThis.WebSocket;
  if (!WS) throw new Error("this Node has no WebSocket; NeoVault needs Node 22 or newer");
  const ws = new WS(tab.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error("could not reach the tab")); });
  let id = 0;
  const waiting = new Map();
  ws.onmessage = (ev) => {
    const m = JSON.parse(typeof ev.data === "string" ? ev.data : Buffer.from(ev.data).toString());
    if (m.id && waiting.has(m.id)) {
      const { res, rej } = waiting.get(m.id);
      waiting.delete(m.id);
      // Never pass the browser's own error text on: it can echo what was typed.
      m.error ? rej(new Error("the browser refused a step")) : res(m.result);
    }
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const n = ++id;
    waiting.set(n, { res, rej });
    ws.send(JSON.stringify({ id: n, method, params }));
    setTimeout(() => { if (waiting.delete(n)) rej(new Error("the browser did not answer in time")); }, 15000);
  });
  const evaluate = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error("a page script failed");
    return r.result.value;
  };
  return { send, evaluate, close: () => ws.close() };
}
