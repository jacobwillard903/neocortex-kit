// The person at the keyboard: which app is in front, how long since their last key press or mouse
// move, and hiding the agent Chrome (never showing or raising it).
//
// The agent Chrome never comes to the front (the person, 2026-12-04 and 2026-12-07): it starts hidden and
// its one window is made in the background (chrome.mjs). Hiding it is the only thing done to it here,
// and never while it is the app in front (then a person is using it).
import { execFileSync } from "node:child_process";

/** Seconds since the last keyboard or mouse input on this Mac (the HID idle time), or null. */
export function idleSeconds() {
  if (process.platform !== "darwin") return null;
  try {
    const out = execFileSync("ioreg", ["-c", "IOHIDSystem", "-d", "4"], { encoding: "utf8", timeout: 4000, maxBuffer: 8 << 20 });
    const m = out.match(/"HIDIdleTime" = (\d+)/);
    return m ? Number(BigInt(m[1]) / 1000000n) / 1000 : null;
  } catch { return null; }
}

/** The app in front: { pid, name }, or null. */
export function frontApp() {
  if (process.platform !== "darwin") return null;
  try {
    const asn = execFileSync("lsappinfo", ["front"], { encoding: "utf8", timeout: 3000 }).trim();
    if (!asn || asn === "[ NULL ]") return null;
    const pid = Number(execFileSync("lsappinfo", ["info", "-only", "pid", asn], { encoding: "utf8", timeout: 3000 }).replace(/\D+/g, "")) || null;
    const name = execFileSync("lsappinfo", ["info", "-only", "name", asn], { encoding: "utf8", timeout: 3000 }).trim().replace(/^"LSDisplayName"=/, "").replace(/^"|"$/g, "");
    return { pid, name };
  } catch { return null; }
}

// NSRunningApplication's hide and its hidden state, aimed at one app by process id. Never unhide.
const VISIBILITY = `ObjC.import('AppKit');
function run(a) {
  const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier(Number(a[0]));
  if (!app || app.isNil()) return 'none';
  return String(a[1] === 'hide' ? app.hide : app.hidden);
}`;
const visibility = (pid, what) => {
  try { return execFileSync("osascript", ["-l", "JavaScript", "-e", VISIBILITY, String(pid), what], { encoding: "utf8", timeout: 4000 }).trim(); } catch { return null; }
};

/** Hide the agent Chrome (Cmd-H by pid): no window of it on any screen. Not when it is the app in front. */
export function hideApp(chromePid) {
  if (process.platform !== "darwin" || !chromePid) return false;
  const f = frontApp();
  if (f && f.pid === chromePid) return false;
  visibility(chromePid, "hide");
  return true;
}

/** Is this app hidden? true, false, or null when the Mac cannot tell. */
export function appHidden(pid) {
  if (process.platform !== "darwin" || !pid) return null;
  const v = visibility(pid, "hidden");
  return v === "true" ? true : v === "false" ? false : null;
}
