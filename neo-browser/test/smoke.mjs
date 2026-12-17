#!/usr/bin/env node
// Smoke test: talk to the tool server the way an agent app does.
//   node test/smoke.mjs [--cwd <folder>] [--url <url>] [--hat <hat>] [--folder <dir>] [--text]
// Without --url it only checks the handshake and the tool list.
import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (n) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : undefined; };
const cwd = opt("--cwd") || process.cwd();

const srv = spawn(join(here, "..", "bin", "neo-browser-mcp"), [], { cwd, stdio: ["pipe", "pipe", "inherit"] });
let buf = "";
const waiting = new Map();
srv.stdout.on("data", (d) => {
  buf += d;
  let i;
  while ((i = buf.indexOf("\n")) >= 0) {
    const line = buf.slice(0, i); buf = buf.slice(i + 1);
    const msg = JSON.parse(line);
    if (waiting.has(msg.id)) { waiting.get(msg.id)(msg); waiting.delete(msg.id); }
  }
});
let n = 0;
const rpc = (method, params) => new Promise((res) => { const id = ++n; waiting.set(id, res); srv.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n"); });
const tool = async (name, a) => {
  const r = await rpc("tools/call", { name, arguments: a });
  const t = ((r.result && r.result.content) || []).filter((c) => c.type === "text").map((c) => c.text).join("\n");
  return { error: !!(r.result && r.result.isError), text: t };
};

const init = await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "smoke", version: "1" } });
console.log("server:", init.result.serverInfo.name, init.result.protocolVersion);
const list = await rpc("tools/list", {});
console.log("tools:", list.result.tools.map((t) => t.name).join(", "));
console.log("status:", (await tool("browser_status", {})).text);
if (opt("--url")) {
  const o = await tool("browser_open", { url: opt("--url"), hat: opt("--hat"), folder: opt("--folder") });
  console.log("open:", o.error ? "ERROR" : "ok", o.text);
  if (!o.error && args.includes("--text")) console.log("text:", (await tool("browser_text", {})).text.slice(0, 1200));
}
srv.stdin.end();
