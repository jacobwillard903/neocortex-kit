#!/usr/bin/env node
// Live check on the real agent Chrome (a Mac with a screen session): an agent tab's passkey, security
// key and Touch ID requests never reach the Mac's passkey sheet or a Chrome dialog, so the app in front
// never changes. Uses the hat of the folder it runs in, one background tab, closed at the end. Runs only
// while nobody has used the Mac's keyboard or mouse for a minute, and fails if the app in front changes
// at any moment of a request.
//   cd <estate>/<hat folder> && node <kit>/neo-browser/test/passkey.live.mjs
import assert from "node:assert/strict";

delete process.env.CLAUDE_CODE_SESSION_ID;
const { Session } = await import("../src/session.mjs");
const { idleSeconds, frontApp } = await import("../src/front.mjs");
const { webAuthnGuarded } = await import("../src/quiet.mjs");
const { probe, isPasskeyStep } = await import("../src/login.mjs");
const { forget } = await import("../src/tidy.mjs");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const NEED_IDLE = Number(process.env.PASSKEY_LIVE_IDLE || 60);
const idle0 = idleSeconds();
if (!(idle0 >= NEED_IDLE)) { console.log(`not run: the Mac was used ${idle0 === null ? "at an unknown time" : `${Math.round(idle0)} s ago`} (needs ${NEED_IDLE} s idle)`); process.exit(2); }
const front = () => { const f = frontApp(); return f ? `${f.pid} ${f.name}` : "none"; };
const front0 = front();
console.log(`front app before: ${front0}; idle ${Math.round(idle0)} s`);

// Watch the app in front every 100 ms for the whole run.
const seen = new Set([front0]);
let watching = true;
(async () => { while (watching) { seen.add(front()); await sleep(100); } })();

const session = new Session();
let page = null, failed = false;
const step = async (name, fn) => {
  const t0 = Date.now();
  const r = await fn();
  await sleep(300);
  assert.deepEqual([...seen], [front0], `${name}: the app in front changed (${[...seen].join(" -> ")})`);
  console.log(`ok  ${name} (${Date.now() - t0} ms; front app unchanged)${r !== undefined ? `: ${typeof r === "string" ? r : JSON.stringify(r)}` : ""}`);
  return r;
};

// A request the way a sign-in page makes it; cut off after ms. Returns how it ended (never a credential).
const ask = (kind, rpId, ms = 5000) => page.evaluate(async ({ kind, rpId, ms }) => {
  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), ms);
  const challenge = crypto.getRandomValues(new Uint8Array(32));
  const t0 = performance.now();
  try {
    const c = kind === "create"
      ? await navigator.credentials.create({ signal: ac.signal, publicKey: { challenge, rp: { name: "neo test", id: rpId }, user: { id: crypto.getRandomValues(new Uint8Array(16)), name: "neo-test", displayName: "neo test" }, pubKeyCredParams: [{ type: "public-key", alg: -7 }, { type: "public-key", alg: -257 }], authenticatorSelection: { residentKey: "preferred", userVerification: "preferred" }, timeout: ms } })
      : await navigator.credentials.get({ signal: ac.signal, publicKey: { challenge, rpId, userVerification: kind === "get-uv" ? "required" : "preferred", allowCredentials: kind === "get-allow" ? [{ type: "public-key", id: crypto.getRandomValues(new Uint8Array(32)), transports: ["internal", "hybrid", "usb"] }] : [], timeout: ms } });
    return `GOT A CREDENTIAL (${c && c.type})`;
  } catch (e) {
    return `${e.name} after ${Math.round(performance.now() - t0)} ms`;
  } finally { clearTimeout(t); }
}, { kind, rpId, ms });

try {
  await step("connect (the hat of this folder)", () => session.connect({}).then(() => session.hat));
  const id = await step("open an agent tab in the background", () => session.newTab());
  page = session.tab(id).page;
  assert.equal(webAuthnGuarded(page), true, `the tab has its passkey guard before it loads anything (${page.__neoWebAuthnError || "no error noted"})`);
  await step("load https://example.com", () => session.goto(page, "https://example.com/"));
  const platform = await page.evaluate(() => PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable()).catch((e) => e.message);
  console.log(`    the page sees a built-in authenticator: ${platform}`);
  for (const kind of ["get", "get-allow", "get-uv", "create"]) {
    const r = await step(`passkey request: ${kind}`, () => ask(kind, "example.com"));
    assert.doesNotMatch(r, /GOT A CREDENTIAL/, `${kind}: a credential came back`);
  }
  await step("another site in the same tab (https://example.org)", () => session.goto(page, "https://example.org/"));
  assert.equal(webAuthnGuarded(page), true);
  const r2 = await step("passkey request after the move: get", () => ask("get", "example.org"));
  assert.doesNotMatch(r2, /GOT A CREDENTIAL/);

  // Google's passkey step, as a page: the tool reports needs: person and presses nothing.
  const html = "<title>Sign in - Google Accounts</title><h1>Use your passkey to confirm it's really you</h1><p>Complete sign-in using your passkey</p><button>Try again</button><button>Try another way</button>";
  await step("a passkey sign-in step page", () => page.goto(`data:text/html,${encodeURIComponent(html)}`));
  const p = await probe(page);
  assert.equal(isPasskeyStep(p), true, "seen as a passkey step");
  const login = await step("the login hook on it", () => session.afterStep(id, page));
  assert.equal(login && login.needs, "person");

  // Kept for a person: the guard stays on while they are not at the tab (here: the Mac is idle).
  await step("keep the tab for a person (not at it)", async () => { session.keep(id); await sleep(4500); return webAuthnGuarded(page) ? "guard still on" : "GUARD OFF"; });
  assert.equal(webAuthnGuarded(page), true, "the guard lifts only when the person is at the tab");
} catch (e) {
  failed = true;
  console.log(`FAIL ${e.message}`);
} finally {
  watching = false;
  if (page && !page.isClosed()) { forget(page.__neoTarget); await page.close().catch(() => {}); }
  await session.closeAll().catch(() => {});
  if (session.keptWatch) clearInterval(session.keptWatch);
  const idle1 = idleSeconds();
  console.log(`front app after: ${front()}; seen during the run: ${[...seen].join(" | ")}; idle at the end ${idle1 === null ? "?" : Math.round(idle1)} s`);
  // Never browser.close(): on the agent Chrome it would close every hat's tabs. Exiting drops the connection.
}
process.exit(failed ? 1 : 0);
