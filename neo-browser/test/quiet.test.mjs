// Sign-in steps that would open a Mac or Chrome window (and take the person's keyboard) are stopped
// before they show. Pure checks and fakes, no Chrome.
//   node --test test/quiet.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { NO_KEY, guardWebAuthn, unguardWebAuthn, webAuthnGuarded, quietPrefs, quietSigninPrefs, isSigninOffer, declineSigninOffers } from "../src/quiet.mjs";
import { isPasskeyStep, isLoginPage, PASSKEY_REASON } from "../src/login.mjs";

function fakePage({ fail = false } = {}) {
  const sent = [];
  let detached = false;
  const handlers = {};
  const page = {
    sent, handlers, get detached() { return detached; },
    on(ev, fn) { handlers[ev] = fn; },
    context() {
      return { newCDPSession: async () => ({
        send: async (m, p) => { if (fail) throw new Error("no WebAuthn"); sent.push([m, p]); return {}; },
        detach: async () => { detached = true; },
      }) };
    },
  };
  return page;
}

test("the made-up key never answers by itself, so nothing signs in with it or saves a passkey to it", () => {
  assert.equal(NO_KEY.automaticPresenceSimulation, false);
  assert.equal(NO_KEY.isUserVerified, false);
});

test("an agent tab gets the made-up key before it loads; a person's turn takes it off", async () => {
  const page = fakePage();
  assert.equal(await guardWebAuthn(page), true);
  assert.deepEqual(page.sent.map((s) => s[0]), ["WebAuthn.enable", "WebAuthn.addVirtualAuthenticator"]);
  assert.equal(page.sent[0][1].enableUI, false, "no Chrome passkey dialog either");
  assert.equal(webAuthnGuarded(page), true);
  assert.equal(await guardWebAuthn(page), true, "a second call adds no second key");
  assert.equal(page.sent.length, 2);
  assert.equal(typeof page.handlers.popup, "function", "pop-ups the page opens are guarded too");
  await unguardWebAuthn(page);
  assert.equal(webAuthnGuarded(page), false);
  assert.equal(page.sent.at(-1)[0], "WebAuthn.disable");
  assert.equal(page.detached, true);
});

test("a Chrome without the WebAuthn domain leaves the tab unguarded, never throws", async () => {
  const page = fakePage({ fail: true });
  assert.equal(await guardWebAuthn(page), false);
  assert.equal(webAuthnGuarded(page), false);
  assert.equal(page.detached, true);
});

test("a passkey sign-in step is told apart from a password page and from pages that only mention passkeys", () => {
  const google = { passkey: true, password: 0, otp: 0, captcha: false, signinWords: true, url: "https://accounts.google.com/v3/signin/challenge/pk?TL=x" };
  assert.equal(isPasskeyStep(google), true);
  assert.equal(isPasskeyStep({ ...google, signinWords: false }), true, "the address says challenge");
  assert.equal(isPasskeyStep({ ...google, password: 1 }), false, "a password box: the tool signs in");
  assert.equal(isPasskeyStep({ ...google, otp: 1 }), false, "a code box: the tool types the code");
  assert.equal(isPasskeyStep({ ...google, passkey: false }), false);
  assert.equal(isPasskeyStep({ passkey: true, password: 0, otp: 0, url: "https://github.com/sessions/two-factor/webauthn" }), true);
  assert.equal(isPasskeyStep({ passkey: true, password: 0, otp: 0, url: "https://login.microsoftonline.com/common/x" }), true);
  assert.equal(isPasskeyStep({ passkey: true, password: 0, otp: 0, url: "https://news.example.com/article/123", signinWords: true }), false, "an article about passkeys with a Sign in link");
  assert.equal(isPasskeyStep({ passkey: true, password: 0, otp: 0, url: "https://example.com/blog/author/kim" }), false, "blog and author are not sign-in words");
  assert.equal(isPasskeyStep({ passkey: true, passkeyAsk: true, password: 0, otp: 0, url: "https://example.com/x" }), true, "the page plainly asks for the key");
  assert.equal(isPasskeyStep(null), false);
  assert.match(PASSKEY_REASON, /person/);
  assert.equal(isLoginPage(google), false, "the tool never presses anything on it");
});

test("Chrome's sign-in offers are switched off in a profile: interception off, work-profile offer declined for every account", () => {
  const before = { signin: { allowed: true, ProfileCreationInterceptionDeclinedPref: { email_106: 1, email_70: 3 } }, other: { keep: 1 } };
  const { prefs, changed } = quietPrefs(before);
  assert.equal(changed, true);
  assert.equal(prefs.signin.interception_enabled, false);
  assert.equal(prefs.signin.allowed, true, "Chrome sign-in itself is left alone");
  const d = prefs.signin.ProfileCreationInterceptionDeclinedPref;
  assert.equal(Object.keys(d).length, 256);
  assert.equal(d.email_106, 2);
  assert.equal(d.email_70, 3, "a higher count stays");
  assert.equal(d.email_0, 2);
  assert.equal(d.email_255, 2);
  assert.deepEqual(prefs.other, { keep: 1 });
  assert.equal(before.signin.interception_enabled, undefined, "the input is not changed");
  assert.equal(quietPrefs(prefs).changed, false, "a second pass changes nothing");
});

test("quietSigninPrefs writes the agent Chrome's one profile once, and skips a missing one", () => {
  const dir = mkdtempSync(join(tmpdir(), "nb-quiet-"));
  try {
    mkdirSync(join(dir, "a"));
    writeFileSync(join(dir, "a", "Preferences"), JSON.stringify({ signin: { allowed: true }, profile: { name: "A" } }));
    const cfg = { agent: { folder: dir, profile: "a" } };
    assert.deepEqual(quietSigninPrefs({ agent: { folder: dir, profile: "b" } }), [], "no such profile yet");
    assert.deepEqual(quietSigninPrefs(cfg), ["a"]);
    const p = JSON.parse(readFileSync(join(dir, "a", "Preferences"), "utf8"));
    assert.equal(p.signin.interception_enabled, false);
    assert.equal(p.profile.name, "A");
    assert.deepEqual(quietSigninPrefs(cfg), [], "nothing left to change");
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("Chrome's sign-in offers are known by address; normal pages are not", () => {
  assert.equal(isSigninOffer("chrome://managed-user-profile-notice/"), true);
  assert.equal(isSigninOffer("chrome://signin-dice-web-intercept.top-chrome/chrome-signin"), true);
  assert.equal(isSigninOffer("chrome://signin-dice-web-intercept/"), true);
  assert.equal(isSigninOffer("chrome://settings/"), false);
  assert.equal(isSigninOffer("https://accounts.google.com/"), false);
  assert.equal(isSigninOffer("chrome://omnibox-popup.top-chrome/"), false);
});

function fakeCdp(targets, { answers = true } = {}) {
  let list = [...targets];
  const calls = [];
  return {
    calls,
    targets: async () => list,
    inside: async (id, m) => { calls.push(["inside", id, m]); if (answers) list = list.filter((t) => t.targetId !== id); return { result: { value: answers ? "Use Chrome Without an Account" : "" } }; },
    send: async (m, p) => { calls.push([m, p.targetId]); list = list.filter((t) => t.targetId !== p.targetId); return {}; },
  };
}

test("an offer is answered no in its own profile only; one that will not answer is closed", async () => {
  const targets = [
    { targetId: "A", url: "chrome://managed-user-profile-notice/", browserContextId: "p1" },
    { targetId: "B", url: "chrome://signin-dice-web-intercept.top-chrome/chrome-signin", browserContextId: "p2" },
    { targetId: "K", url: "data:text/html,keeper", browserContextId: "p1" },
  ];
  const cdp = fakeCdp(targets);
  const r = await declineSigninOffers(cdp, { ctx: "p1" });
  assert.deepEqual(r, [{ url: "chrome://managed-user-profile-notice/", how: "Use Chrome Without an Account" }]);
  assert.equal((await cdp.targets()).length, 2, "the other profile's offer and the keeper tab stay");

  const stuck = fakeCdp([targets[1]], { answers: false });
  const r2 = await declineSigninOffers(stuck, {});
  assert.equal(r2[0].how, "closed");
  assert.deepEqual(stuck.calls.at(-1), ["Target.closeTarget", "B"]);
});

test("the watch job waits before answering an offer a person may still be reading", async () => {
  const seen = new Map();
  const cdp = fakeCdp([{ targetId: "A", url: "chrome://managed-user-profile-notice/", browserContextId: "p1" }]);
  assert.deepEqual(await declineSigninOffers(cdp, { seen, olderThan: 60000 }), []);
  assert.equal(seen.size, 1);
  seen.set("A", Date.now() - 61000);
  assert.equal((await declineSigninOffers(cdp, { seen, olderThan: 60000 })).length, 1);
  assert.equal(seen.size, 0);
});
