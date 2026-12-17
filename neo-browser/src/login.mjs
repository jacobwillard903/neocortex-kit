// The login hook. When a tab lands on a sign-in page, the tool signs in by itself:
//   1. the vault fills it (`neovault fill`), when the vault has this site for the hat;
//   2. else, for the hat whose logins Chrome's own password store holds, Chrome fills its saved
//      password, and the tool presses Sign in;
//   3. a code page: the vault types the 2FA code (--otp), else the newest texted code.
// Nothing here ever reads, returns or logs a password or a code. The page is read
// with yes/no and length checks only, and buttons are pressed by position.
import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { clickAt as humanClickAt, typeKeys, pressKey } from "./human.mjs";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** What kind of page is this? Only yes/no facts and counts come back. */
const PROBE = () => {
  const vis = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    // Off-screen, see-through or aria-hidden boxes are not for the person (Google keeps a hidden email
    // box on its password and 2-Step pages for password managers).
    return r.width > 2 && r.height > 2 && r.right > 0 && r.bottom > 0 && s.visibility !== "hidden" && s.display !== "none" && Number(s.opacity) > 0.05 && !el.disabled && !el.closest('[aria-hidden="true"]');
  };
  const q = (sel) => [...document.querySelectorAll(sel)].filter(vis);
  const pw = q("input[type=password]");
  const user = q('input[type=email],input[autocomplete~=username],input[autocomplete~=email],input[name=identifier],input[name*=user i],input[name*=login i],input[name*=email i],input[id*=user i],input[id*=email i],input[id*=login i]').filter((e) => !/^(password|hidden|checkbox|radio|submit|button)$/.test(e.type));
  const otp = q('input[autocomplete=one-time-code],input[name*=otp i],input[id*=otp i],input[name*=totp i],input[name*=code i],input[id*=code i],input[name*=pin i][maxlength],input[inputmode=numeric][maxlength]').filter((e) => e.type !== "password" && !(e.maxLength > 12));
  const text = (document.body ? document.body.innerText : "").slice(0, 20000);
  // Only a captcha the person can see counts; many sign-in pages carry a hidden one.
  const captcha = q('iframe[src*="recaptcha"],iframe[src*="hcaptcha"],iframe[src*="challenges.cloudflare"],iframe[title*="captcha" i],[class*="g-recaptcha"],[id*="captcha" i]').some((e) => { const r = e.getBoundingClientRect(); return r.width > 60 && r.height > 40; });
  const passkey = /\b(passkeys?|security keys?|use your (phone|device)|touch id|face id|windows hello)\b/i.test(text);
  const passkeyAsk = /\b(use your passkey|sign in with (a |your )?passkey|sign-in using your passkey|(insert|touch|use) (a |your )?security key|verify (it'?s you|your identity) with (a |your )?(passkey|security key))\b/i.test(text);
  const push = /duosecurity\.com$|\.okta\.com$/.test(location.host) || /\b(duo push|approve (the|this) (sign-in|request)|check (your phone|for a duo push)|tap (yes|the number)|sent a notification|open (the )?(duo|authenticator) app)\b/i.test(text);
  const risky = /\b(delete (your )?account|change (your )?password|new password|confirm (your )?password|payment|transfer|wire)\b/i.test(text) || pw.length > 1 || q("input[autocomplete~=new-password]").length > 0;
  const submits = q('button,input[type=submit],[role=button]').map((b) => {
    const label = (b.innerText || b.value || b.getAttribute("aria-label") || "").trim().toLowerCase();
    const r = b.getBoundingClientRect();
    return { label: label.slice(0, 40), x: r.x + r.width / 2, y: r.y + r.height / 2, width: r.width, height: r.height, submit: b.type === "submit" };
  });
  const pick = (re) => submits.find((b) => re.test(b.label)) || null;
  const submit = pick(/^(sign in|log in|login|log on|sign on|next|continue|submit|verify|confirm)$/) || pick(/\b(sign in|log in|login|next|continue|verify)\b/) || submits.find((b) => b.submit) || null;
  const center = (el) => { const r = el.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, width: r.width, height: r.height }; };
  // Google's account chooser (many accounts share one browser): each account row carries its email.
  const google = /(^|\.)accounts\.google\.com$/.test(location.hostname);
  const chooser = google ? q("[data-identifier],[data-email]").map((el) => ({ email: String(el.getAttribute("data-identifier") || el.getAttribute("data-email") || "").toLowerCase(), ...center(el) })).filter((x) => x.email.includes("@")) : [];
  const anotherEl = google ? q("li,div[role=link],[role=button],button").find((el) => /^use another account$/i.test((el.innerText || "").trim())) : null;
  // Google's 2-Step Verification: "Try another way", and the authenticator-app choice it lists.
  const tryOtherEl = google ? q("button,[role=button],a,div[role=link]").find((el) => /^try another way$/i.test((el.innerText || "").trim())) : null;
  const authAppEl = google ? q("li,div[role=link],[role=button],button").filter((el) => /authenticator app/i.test(el.innerText || "") && (el.innerText || "").length < 200).pop() : null;
  return {
    url: location.href,
    origin: location.origin,
    password: pw.length,
    passwordAutofilled: pw.some((e) => e.matches(":-webkit-autofill")),
    passwordHasText: pw.some((e) => e.value.length > 0),
    user: user.length,
    userAutofilled: user.some((e) => e.matches(":-webkit-autofill")),
    userHasText: user.some((e) => e.value.length > 0),
    otp: otp.length,
    captcha,
    passkey,
    passkeyAsk,
    push,
    risky,
    signinWords: /\b(sign in|log in|login|sign on|log on|enter your password|verify it'?s you|2-step|two-factor|verification code)\b/i.test(text + " " + document.title),
    submit: submit && { x: submit.x, y: submit.y, width: submit.width, height: submit.height, label: submit.label },
    userAt: user[0] ? center(user[0]) : null,
    passwordAt: pw[0] ? center(pw[0]) : null,
    otpAt: otp[0] ? center(otp[0]) : null,
    chooser,
    anotherAt: anotherEl ? center(anotherEl) : null,
    tryOtherAt: tryOtherEl ? center(tryOtherEl) : null,
    authAppAt: authAppEl ? center(authAppEl) : null,
  };
};

export async function probe(page) {
  try { return await page.evaluate(PROBE); } catch { return null; }
}

/**
 * A sign-in step that wants a passkey, a security key, Touch ID or Face ID, and no password or code
 * box. The tool never does these: they open the Mac's passkey sheet, which brings Chrome to the front
 * and takes the person's keyboard (measured 2026-12-03). In an agent tab the request goes to a made-up
 * key that never answers (quiet.mjs guardWebAuthn), so nothing shows; this tells the agent why the page
 * waits.
 */
export function isPasskeyStep(p) {
  if (!p || !p.passkey || p.password || p.otp || p.captcha) return false;
  // A sign-in address (a whole word of it, so a blog or an author page does not count), or the page
  // plainly asks for the key.
  const words = String(p.url || "").toLowerCase().split(/[^a-z0-9]+/);
  const signinUrl = words.some((w) => /^(signin|login|logon|auth|authn|authenticate|authentication|authorize|oauth|oauth2|challenge|webauthn|passkeys?|verify|verification|2fa|mfa|sso|identifier)$/.test(w))
    || /\b(sign|log)[-_]in\b/i.test(p.url || "");
  return !!(signinUrl || p.passkeyAsk);
}

export const PASSKEY_REASON = "the site wants a passkey or security key (Touch ID). The tool kept the Mac's passkey window from opening, so nothing came to the front. Ask the person: they finish it in this tab (keep it first with browser_tabs action keep; their own passkey works there once they click into the agent Chrome), or click the page's \"Try another way\" and pick the password, then call browser_login";

/** A page where the tool may sign in by itself. */
export function isLoginPage(p) {
  if (!p) return false;
  if (p.risky) return false;
  if (p.chooser && p.chooser.length && !p.password && !p.otp) return true;
  if (p.otp && p.signinWords) return true;
  if (p.password === 1) return true;
  return p.user > 0 && p.password === 0 && p.signinWords && /\b(sign|log|login|auth|account|identifier|sso|session)\b/i.test(p.url);
}

/** Does the vault hold a 2FA code (an authenticator secret) for this account on this site? Never reads it. */
async function vaultHasOtp(vault, hat, host, account, cwd) {
  if (!vault || !account) return false;
  const out = await new Promise((res) => execFile(vault, ["list", "--hat", hat], { cwd, timeout: 15000, encoding: "utf8", maxBuffer: 4 << 20 }, (err, stdout) => res(err ? "" : String(stdout || ""))));
  for (const line of out.split("\n")) {
    let x;
    try { x = JSON.parse(line); } catch { continue; }
    const sites = Array.isArray(x.sites) ? x.sites : [];
    if (String(x.username || "").toLowerCase() === account.toLowerCase() && sites.some((s) => host === s || host.endsWith("." + s)) && Array.isArray(x.has) && x.has.includes("otp")) return true;
  }
  return false;
}

function findVault(cfg) {
  const cands = [cfg.neovault, join(homedir(), ".neocortex", "bin", "neovault"), join(homedir(), ".local", "bin", "neovault"), "/opt/homebrew/bin/neovault", "/usr/local/bin/neovault"].filter(Boolean);
  return cands.find((c) => existsSync(c)) || null;
}

function runJson(cmd, args, cwd, ms = 30000) {
  return new Promise((res) => {
    execFile(cmd, args, { cwd, timeout: ms, encoding: "utf8", maxBuffer: 1 << 20 }, (err, stdout) => {
      const line = String(stdout || "").trim().split("\n").filter(Boolean).pop() || "";
      try { res({ ok: !err, json: JSON.parse(line) }); } catch { res({ ok: false, json: null }); }
    });
  });
}

async function targetId(page) {
  const s = await page.context().newCDPSession(page);
  try { return (await s.send("Target.getTargetInfo")).targetInfo.targetId; } finally { s.detach().catch(() => {}); }
}

async function settle(page, ms = 2500) {
  await Promise.race([page.waitForLoadState("domcontentloaded").catch(() => {}), sleep(ms)]);
  await sleep(600);
}

/** Newest texted code that arrived after `since` (ms). Only digits come back, never logged. */
async function textedCode(since, waitMs = 60000) {
  const db = join(homedir(), "Library", "Messages", "chat.db");
  if (!existsSync(db)) return null;
  const appleNs = BigInt(Math.floor(since / 1000) - 978307200) * 1000000000n;
  const sql = `select m.text as t, hex(m.attributedBody) as b from message m where m.is_from_me = 0 and m.date > ${appleNs} order by m.date desc limit 5;`;
  const end = Date.now() + waitMs;
  while (Date.now() < end) {
    const rows = await new Promise((res) => {
      execFile("sqlite3", ["-readonly", "-json", db, sql], { timeout: 5000, encoding: "utf8" }, (err, out) => {
        try { res(err ? [] : JSON.parse(out || "[]")); } catch { res([]); }
      });
    });
    for (const r of rows) {
      let body = r.t || "";
      if (!body && r.b) body = Buffer.from(r.b, "hex").toString("utf8").replace(/[^\x20-\x7e]+/g, " ");
      if (!/\b(code|verification|verify|one-time|otp|passcode|pin)\b/i.test(body)) continue;
      const m = body.match(/(?<![\d-])(\d{4,8})(?![\d-])/);
      if (m) return m[1];
    }
    await sleep(3000);
  }
  return null;
}

// A trusted click by position, moved there like a person's mouse (human.mjs), into the tab only.
async function clickAt(page, at) {
  await humanClickAt(page, at);
}

/**
 * Sign the tab in. Returns { filled, via, reason, needs? } and nothing secret.
 * @param {{cfg, hat, port, page, cwd, otp?: boolean, force?: boolean}} o
 */
export async function signIn(o) {
  const { cfg, hat, port, page, cwd } = o;
  const started = Date.now();
  let p = await probe(page);
  if (!p) return { filled: false, reason: "could not read the page" };
  if (!o.force && !isLoginPage(p)) return { filled: false, reason: p.risky ? "this page asks for a password for something other than signing in; not touched" : "no sign-in form on this page" };
  if (p.captcha) return { filled: false, needs: "person", reason: "a captcha is on the page; ask the person to solve it in the window" };
  if (p.passkey && !p.password && !p.otp) return { filled: false, needs: "person", reason: PASSKEY_REASON };

  const vault = findVault(cfg);
  let via = null;
  const steps = [];
  let triedOtherWay = false;
  const hatAccount = (cfg.hats && cfg.hats[hat] && cfg.hats[hat].account) || null;
  const onGoogle = (x) => { try { return /(^|\.)accounts\.google\.com$/i.test(new URL(x.origin).hostname); } catch { return false; } };

  for (let round = 0; round < 8; round++) {
    p = await probe(page);
    if (!p) break;
    if (p.captcha) return { filled: steps.length > 0, via, steps, needs: "person", reason: "a captcha appeared; ask the person to solve it in the window" };
    // Google's phone prompt: when the vault holds the account's authenticator code, take "Try another
    // way" and the authenticator app instead, once; the code page below types it.
    const phonePrompt = p.push && !p.otp && !p.password;
    const otherWayLeft = !triedOtherWay && !!p.tryOtherAt;
    if (phonePrompt && onGoogle(p) && otherWayLeft && (await vaultHasOtp(vault, hat, "accounts.google.com", hatAccount, cwd))) {
      triedOtherWay = true;
      await clickAt(page, p.tryOtherAt);
      steps.push("another way");
      await settle(page);
      // Google takes a few seconds to show its list of other ways.
      for (let i = 0; i < 16; i++) { const x = await probe(page); if (!x || x.url !== p.url || x.authAppAt) break; await sleep(500); }
      continue;
    }
    if (onGoogle(p) && triedOtherWay && p.authAppAt && !p.otp && !p.password) {
      await clickAt(page, p.authAppAt);
      steps.push("authenticator app");
      await settle(page);
      for (let i = 0; i < 16; i++) { const x = await probe(page); if (!x || x.otp || x.url !== p.url) break; await sleep(500); }
      continue;
    }
    if (p.push && !p.otp && !p.password) return { filled: true, via, steps, needs: "person", reason: "the site sent an approve request to the person's phone (Google: \"Tap Yes\" on their phone); ask them to approve it, then wait for the page to move on. Keep the tab (browser_tabs action keep) so it stays while they do" };
    // A passkey step after the password (Google's "Complete sign-in using your passkey"): stop here.
    if (isPasskeyStep(p)) return { filled: steps.length > 0, via, steps, needs: "person", reason: PASSKEY_REASON };

    // Google's account chooser: the hat's own account, else "Use another account" (then its sign-in).
    if (p.chooser && p.chooser.length && !p.password && !p.otp) {
      const account = (cfg.hats && cfg.hats[hat] && cfg.hats[hat].account) || null;
      if (!account) return { filled: steps.length > 0, via, steps, needs: "person", reason: `Google asks which account; the ${hat} hat has no Google account on file` };
      const row = p.chooser.find((x) => x.email === account);
      const at = row || p.anotherAt;
      if (!at) return { filled: steps.length > 0, via, steps, needs: "person", reason: `Google asks which account and ${account} is not in its list` };
      await clickAt(page, at);
      steps.push(row ? "account" : "another account");
      await settle(page);
      continue;
    }

    // A code page.
    if (p.otp && !p.password) {
      let typed = false;
      if (vault) {
        const r = await runJson(vault, ["fill", "--hat", hat, "--cdp", `http://127.0.0.1:${port}`, "--target", await targetId(page), "--otp"], cwd);
        typed = !!(r.json && r.json.filled);
        if (typed) via = via || "vault";
      }
      if (!typed) {
        const code = await textedCode(started, o.codeWaitMs ?? 60000);
        if (code && p.otpAt) {
          await clickAt(page, p.otpAt);
          await typeKeys(page, code);
          typed = true;
          via = via || "texted code";
        }
      }
      if (!typed) return { filled: steps.length > 0, via, steps, needs: "person", reason: "the site wants a code and none came in; ask the person for it (or pass otp with the vault)" };
      steps.push("code");
      p = await probe(page);
      if (p && p.submit) await clickAt(page, p.submit);
      await settle(page);
      continue;
    }

    // A username or password page.
    if (p.password || p.user) {
      let filled = false;
      // A hat's Google sign-in is its own account. A hat can hold many Google logins (a person
      // section is shared), so never let the vault pick one by date: that once signed a hat into
      // the wrong Gmail. Other sites try the hat's account first, then any.
      const account = (cfg.hats && cfg.hats[hat] && cfg.hats[hat].account) || null;
      let googleHost = false;
      try { googleHost = /(^|\.)accounts\.google\.com$/i.test(new URL(p.origin).hostname); } catch {}
      const ownAccountOnly = !!(account && googleHost);
      if (vault) {
        const has = await runJson(vault, ["has", "--hat", hat, "--origin", p.origin], cwd, 10000);
        if (has.json && has.json.has) {
          const args = ["fill", "--hat", hat, "--cdp", `http://127.0.0.1:${port}`, "--target", await targetId(page)];
          if (o.otp) args.push("--otp");
          let r = account ? await runJson(vault, [...args, "--username", account], cwd) : null;
          if (!(r && r.json && r.json.filled) && !ownAccountOnly) r = await runJson(vault, args, cwd);
          filled = !!(r && r.json && r.json.filled);
          if (filled) via = "vault";
        }
        if (!filled && ownAccountOnly) {
          // The page may be moving on under the fill (a password page turning into a 2-Step page,
          // which Google takes seconds to do): look again before giving up.
          let again = await probe(page);
          const moved = (x) => x && (x.url !== p.url || (!x.user && !x.password));
          for (let i = 0; i < 20 && again && !moved(again); i++) { await sleep(500); again = await probe(page); }
          if (moved(again)) continue;
          return { filled: steps.length > 0, via, steps, needs: "person", reason: `no saved password for ${account} in the ${hat} hat; ask the person to sign in to it once in the tab` };
        }
      }
      // Chrome's own saved logins sit in the one profile every hat shares: only the hat whose logins
      // they are (cfg.agent.savedLoginsHat) may fall back to them. Every other hat signs in from the
      // vault only, so a folder never gets a login of another hat.
      const chromeLogins = !cfg.agent || !cfg.agent.savedLoginsHat || cfg.agent.savedLoginsHat === hat;
      if (!filled && !chromeLogins) return { filled: steps.length > 0, via, steps, needs: "person", reason: `no saved login for ${p.origin} in the ${hat} hat's vault; ask the person to save it there (neovault import) or sign in once in the tab` };
      if (!filled) {
        // Chrome fills saved logins by itself on load; give it a moment.
        for (let i = 0; i < 6 && !(p.passwordAutofilled || p.userAutofilled || p.passwordHasText); i++) { await sleep(400); p = await probe(page); if (!p) break; }
        if (p && !(p.passwordAutofilled || p.userAutofilled) && (p.userAt || p.passwordAt)) {
          // Ask Chrome for its saved login: focus the field, pick the first suggestion.
          await clickAt(page, p.userAt || p.passwordAt);
          await sleep(500);
          await pressKey(page, "ArrowDown");
          await sleep(300);
          const preview = await probe(page);
          // Chrome previews a highlighted suggestion in the fields. No preview means no
          // saved login: press Escape, never Enter (Enter would send an empty form).
          if (preview && (preview.userAutofilled || preview.passwordAutofilled)) {
            await pressKey(page, "Enter");
            await sleep(700);
          } else {
            await pressKey(page, "Escape");
          }
          p = await probe(page);
        }
        filled = !!(p && (p.passwordAutofilled || (p.password === 0 && (p.userAutofilled || p.userHasText))));
        if (filled) via = via || "chrome";
      }
      if (!filled) return { filled: steps.length > 0, via, steps, reason: steps.length ? "signed in part way; the next step has no saved login" : `no saved login for ${p ? p.origin : "this site"} in the ${hat} hat` };
      steps.push(p.password ? "password" : "username");
      const before = p.url;
      if (p.submit) await clickAt(page, p.submit); else await pressKey(page, "Enter");
      await settle(page);
      // Some sites (Google) take a few seconds to move on: wait for the page to change before judging.
      let after = await probe(page);
      for (let i = 0; i < 16 && after && after.url === before && after.password && p.password && !after.otp; i++) { await sleep(500); after = await probe(page); }
      if (after && after.url === before && after.password && p.password && !after.otp && after.passwordHasText) {
        // Still on the page with the password typed in: the press may have landed while the page was
        // busy. Press Enter in the field once more, then wait again.
        await pressKey(page, "Enter");
        for (let i = 0; i < 16 && after && after.url === before && after.password && !after.otp; i++) { await sleep(500); after = await probe(page); }
      }
      if (after && after.url === before && after.password && p.password && !after.otp) {
        return { filled: true, via, steps, reason: "the saved login was typed but the site stayed on the sign-in page; it may be wrong or old" };
      }
      continue;
    }
    break;
  }
  p = await probe(page);
  if (p && p.push) return { filled: steps.length > 0, via, steps, needs: "person", reason: "the site sent an approve request to the person's phone; ask them to approve it, then wait for the page to move on" };
  if (isPasskeyStep(p)) return { filled: steps.length > 0, via, steps, needs: "person", reason: PASSKEY_REASON };
  const still = p && isLoginPage(p);
  return { filled: steps.length > 0, via, steps, signedIn: !still, reason: still ? "still on a sign-in page after the saved login" : "signed in" };
}
