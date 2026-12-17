// May a secret go to stdout right now?
//
// Yes when a person asked with --reveal at a terminal. Yes when the output is
// handed to another program: a shell's $(...) or a pipe into curl. No when it
// would land on a screen or in an agent's transcript: a bare call whose output
// is the same place the calling shell writes to, or a pipe read straight by the
// agent tool that started the shell.
import { execFileSync } from "node:child_process";

const SHELLS = /(^|\/)-?(bash|zsh|sh|dash|ksh|fish)$/;

function ancestors() {
  const out = [];
  let pid = process.ppid;
  for (let i = 0; i < 12 && pid > 1; i++) {
    const line = execFileSync("ps", ["-o", "ppid=,comm=", "-p", String(pid)], { encoding: "utf8" }).trim();
    if (!line) break;
    const [, ppid, comm] = line.match(/^(\d+)\s+(.*)$/) || [];
    out.push({ pid, comm });
    pid = Number(ppid);
  }
  return out;
}

// Open files per process, from lsof's machine format.
function openFiles(pids) {
  const text = execFileSync("lsof", ["-a", "-p", pids.join(","), "-F", "pftdn"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
  const byPid = new Map();
  let cur = null, f = null;
  for (const line of text.split("\n")) {
    const k = line[0], v = line.slice(1);
    if (k === "p") { cur = []; byPid.set(Number(v), cur); }
    else if (k === "f") { f = { fd: v }; cur.push(f); }
    else if (f && k === "t") f.type = v;
    else if (f && k === "d") f.dev = v;
    else if (f && k === "n") f.name = v;
  }
  return byPid;
}

export function stdoutVerdict({ reveal }) {
  if (process.stdout.isTTY) {
    return reveal && process.stdin.isTTY ? { ok: true } : { ok: false, why: "a secret is shown on a screen only with --reveal, typed by a person" };
  }
  try {
    const anc = ancestors();
    const files = openFiles([process.pid, ...anc.map((a) => a.pid)]);
    const mine = (files.get(process.pid) || []).find((x) => x.fd === "1");
    if (!mine) return { ok: false, why: "cannot tell where the output goes" };
    if (mine.type === "PIPE" || mine.type === "unix") {
      // Who reads the other end? A shell above us: $(...). A program above us
      // that is not a shell: the agent tool itself. Nobody above us: a pipe
      // into another program (curl, jq).
      const peer = (mine.name || "").replace(/^->/, "");
      for (const a of anc) {
        if ((files.get(a.pid) || []).some((x) => x.dev && x.dev === peer)) {
          return SHELLS.test(a.comm) ? { ok: true } : { ok: false, why: "the output goes straight to the program that started this shell" };
        }
      }
      return { ok: true };
    }
    // A file or a terminal: refused when it is where the calling shell writes
    // too (the transcript); allowed when the caller redirected it elsewhere.
    for (const a of anc) {
      const theirOut = (files.get(a.pid) || []).find((x) => x.fd === "1");
      if (theirOut && theirOut.type === mine.type && theirOut.name === mine.name) {
        return { ok: false, why: "a bare call prints into the transcript; use $(neovault get ...) inside a command, or neovault run" };
      }
    }
    return { ok: true };
  } catch {
    return { ok: false, why: "cannot tell where the output goes" };
  }
}
