// Sign-in steps that would open a window of the Mac or of Chrome, and with it take the person's
// keyboard, are stopped before they show.
//
// Why (measured on a Mac 2026-12-03, Chrome 158, macOS 26): Google's "Complete sign-in using your
// passkey" step asks the browser for a passkey as soon as the page loads, and Chrome hands that to the
// Mac's passkey sheet, which brings the agent Chrome to the front. And after a Google sign-in Chrome
// itself offers to sign the profile in to Chrome ("Make Chrome your own", "Sign in to Chrome? Set up a
// work profile"); two of those dialogs were left open in the agent Chrome by two hats' re-sign-ins.
//
// Three guards:
//   1. guardWebAuthn: every agent tab answers passkey, security key and Touch ID requests with a
//      made-up key held by the tool (Chrome's remote control WebAuthn domain). Chrome then asks no real
//      device and shows nothing: no Mac sheet, no Chrome passkey dialog. The made-up key never answers
//      (its "touch" never comes), so a site can neither sign in with it nor save a new passkey to it.
//      A tab kept for a person (keep) gets the real devices back, so their own passkey works there.
//   2. quietSigninPrefs: before the agent Chrome starts, its one profile is told not to offer
//      Chrome sign-in after a web sign-in (Chrome's own setting signin.interception_enabled, the pref
//      behind the SigninInterceptionEnabled policy) and to count the work-profile offer as declined
//      twice for every account (Chrome stops offering it after two declines). Read in Chromium source,
//      chrome/browser/signin/dice_web_signin_interceptor.cc.
//   3. declineSigninOffers: a Chrome sign-in offer already on screen is answered "Use Chrome without an
//      account" by a script inside the dialog (no mouse, no keys), or closed.
import { existsSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";

// --- 1. Passkeys, security keys, Touch ID ---

// A made-up built-in passkey device that never gets its touch: every request to it waits, so nothing
// is ever signed in with it or saved to it, and nothing shows on screen.
export const NO_KEY = {
  protocol: "ctap2",
  transport: "internal",
  hasResidentKey: true,
  hasUserVerification: true,
  isUserVerified: false,
  automaticPresenceSimulation: false,
};

/**
 * Point the tab's passkey requests at the made-up key, for as long as this process keeps its
 * connection (Chrome drops the setting when the connection that set it closes). page: a patchright
 * page. Returns true when the guard is on. Never throws.
 */
export async function guardWebAuthn(page, { tries = 4 } = {}) {
  if (!page || page.__neoWebAuthn) return !!(page && page.__neoWebAuthn);
  for (let i = 0; i < tries; i++) {
    let s = null;
    try {
      s = await page.context().newCDPSession(page);
      await s.send("WebAuthn.enable", { enableUI: false });
      try {
        await s.send("WebAuthn.addVirtualAuthenticator", { options: NO_KEY });
      } catch (e) {
        // The tab already has a made-up built-in key (Chrome allows one per tab): it is guarded.
        if (!/one internal authenticator/i.test(String(e && e.message))) throw e;
      }
      page.__neoWebAuthn = s;
      page.__neoWebAuthnError = null;
      // A pop-up the page opens (a "Sign in with Google" window) gets the same guard.
      if (!page.__neoPopupGuard) {
        page.__neoPopupGuard = true;
        page.on("popup", (p) => { guardWebAuthn(p).catch(() => {}); });
      }
      return true;
    } catch (e) {
      page.__neoWebAuthnError = String((e && e.message) || e).slice(0, 200);
      if (s) await s.detach().catch(() => {});
      // A tab made a moment ago can refuse while its first page commits: try again shortly.
      if (i + 1 < tries) await new Promise((r) => setTimeout(r, 250));
    }
  }
  return false;
}

/** A person takes the tab over: their real passkey and security keys work in it again. */
export async function unguardWebAuthn(page) {
  const s = page && page.__neoWebAuthn;
  if (!s) return;
  page.__neoWebAuthn = null;
  await s.send("WebAuthn.disable").catch(() => {});
  await s.detach().catch(() => {});
}

/** Is the tab's passkey guard on? */
export const webAuthnGuarded = (page) => !!(page && page.__neoWebAuthn);

// --- 2. Chrome's own sign-in offers, switched off in each profile before the agent Chrome starts ---

const DECLINED = "ProfileCreationInterceptionDeclinedPref";
// Chrome keys the decline count by a hash of the email cut to 0..255 ("email_<n>",
// DiceWebSigninInterceptor::GetPersistentEmailHash) and stops offering a work profile at 2.
const BUCKETS = 256;
const ENOUGH = 2;

/**
 * The changes one profile's Preferences needs so that Chrome offers no sign-in after a web sign-in.
 * Pure: returns { prefs, changed } with a copy changed only where needed.
 */
export function quietPrefs(prefs) {
  const p = prefs && typeof prefs === "object" ? JSON.parse(JSON.stringify(prefs)) : {};
  let changed = false;
  p.signin = p.signin && typeof p.signin === "object" ? p.signin : {};
  if (p.signin.interception_enabled !== false) { p.signin.interception_enabled = false; changed = true; }
  const d = p.signin[DECLINED] && typeof p.signin[DECLINED] === "object" ? p.signin[DECLINED] : {};
  for (let i = 0; i < BUCKETS; i++) {
    const k = `email_${i}`;
    if (!(Number(d[k]) >= ENOUGH)) { d[k] = ENOUGH; changed = true; }
  }
  p.signin[DECLINED] = d;
  return { prefs: p, changed };
}

/**
 * Write quietPrefs into the agent Chrome's profile. Only while the agent Chrome is NOT running (Chrome
 * keeps its settings in memory and writes them back over any change made under it); the caller checks
 * that. Returns the profiles changed.
 */
export function quietSigninPrefs(cfg) {
  const profile = (cfg.agent && cfg.agent.profile) || "Default";
  return quietProfileFolder(join(cfg.agent.folder, profile)) ? [profile] : [];
}

/** quietPrefs for one profile folder that no running Chrome has loaded. True when it changed it. */
export function quietProfileFolder(dir) {
  const f = join(dir, "Preferences");
  if (!existsSync(f)) return false;
  try {
    const { prefs, changed } = quietPrefs(JSON.parse(readFileSync(f, "utf8")));
    if (!changed) return false;
    const tmp = `${f}.neo-${process.pid}`;
    writeFileSync(tmp, JSON.stringify(prefs));
    renameSync(tmp, f);
    return true;
  } catch { return false; }
}

// --- 3. A Chrome sign-in offer already showing ---

/** Chrome's own sign-in and profile offers (dialogs and bubbles), by page address. */
export const isSigninOffer = (url) => typeof url === "string"
  && /^chrome:\/\/(signin-dice-web-intercept(\.top-chrome)?|managed-user-profile-notice|enterprise-profile-welcome|signin-email-confirmation|profile-customization)\//.test(url);

// Inside the dialog: press its "no" button by script (shadow roots included). Never the mouse or keys.
const DECLINE = `(() => {
  const no = /^(use chrome without an account|no,? thanks|not now|cancel|don.t sign in|stay signed out|continue without signing in)$/i;
  const seen = [];
  const walk = (root) => {
    for (const el of root.querySelectorAll("*")) {
      if (el.shadowRoot) walk(el.shadowRoot);
      if (/^(BUTTON|CR-BUTTON)$/.test(el.tagName) || el.getAttribute("role") === "button") seen.push(el);
    }
  };
  walk(document);
  const b = seen.find((el) => no.test((el.innerText || el.textContent || "").trim().replace(/\\s+/g, " ")));
  if (!b) return "";
  b.click();
  return (b.innerText || b.textContent || "").trim().replace(/\\s+/g, " ");
})()`;

/**
 * Answer every Chrome sign-in offer "no" (or close it). cdp: a cdp.mjs connection. ctx: only offers in
 * this profile (null: every profile). olderThan: only offers first seen at least this long ago, by a
 * Map of target id to first-seen time the caller keeps (seen). Returns [{ url, how }].
 */
export async function declineSigninOffers(cdp, { ctx = null, seen = null, olderThan = 0 } = {}) {
  const out = [];
  const now = Date.now();
  const targets = await cdp.targets();
  const offers = targets.filter((t) => isSigninOffer(t.url) && (!ctx || t.browserContextId === ctx));
  if (seen) {
    for (const id of [...seen.keys()]) if (!offers.some((t) => t.targetId === id)) seen.delete(id);
    for (const t of offers) if (!seen.has(t.targetId)) seen.set(t.targetId, now);
  }
  for (const t of offers) {
    if (seen && olderThan && now - seen.get(t.targetId) < olderThan) continue;
    let how = "";
    try {
      const r = await cdp.inside(t.targetId, "Runtime.evaluate", { expression: DECLINE, returnByValue: true }, 5000);
      how = (r && r.result && r.result.value) || "";
    } catch {}
    await new Promise((r) => setTimeout(r, 800));
    const still = (await cdp.targets()).some((x) => x.targetId === t.targetId);
    if (still) { await cdp.send("Target.closeTarget", { targetId: t.targetId }).catch(() => {}); how = how ? `${how}, then closed` : "closed"; }
    else how = how || "gone";
    if (seen) seen.delete(t.targetId);
    out.push({ url: t.url.replace(/[?#].*$/, ""), how });
  }
  return out;
}
