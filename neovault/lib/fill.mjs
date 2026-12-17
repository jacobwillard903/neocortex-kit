// Fill a login form in one Chrome tab. NeoVault types the values itself over the
// local debugging port; nothing secret is printed, logged, or returned.
import crypto from "node:crypto";
import { connectTab } from "./cdp.mjs";
import { loginsForOrigin } from "./sites.mjs";
import { totp } from "./totp.mjs";

// Runs inside the page. Finds the visible username, password and code boxes
// and tags them. Returns only which boxes exist, never any value.
const FIND = (tag) => `(() => {
  const seen = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.visibility !== "hidden" && s.display !== "none" && !el.disabled && !el.readOnly; };
  const inputs = [...document.querySelectorAll("input")].filter(seen);
  for (const el of document.querySelectorAll("[data-neovault]")) el.removeAttribute("data-neovault");
  const said = (el) => [el.name, el.id, el.autocomplete, el.placeholder, el.getAttribute("aria-label")].join(" ").toLowerCase();
  const pass = inputs.find((el) => el.type === "password" && !/one-time|otp|code/.test(said(el)));
  const textish = (el) => ["text", "email", "tel", ""].includes(el.type);
  // An underscore counts as a break here: GitHub's code box is named app_otp.
  const otp = inputs.find((el) => (el.autocomplete === "one-time-code" || /(^|[^a-z0-9])(otp|totp|2fa|mfa|one.?time|verification|security code|auth.?code|code)([^a-z0-9]|$)/.test(said(el))) && el !== pass && (textish(el) || el.type === "number" || el.type === "password"));
  let user = null;
  const userish = (el) => textish(el) && el !== otp && (/user|email|login|account|phone|identifier|e-mail/.test(said(el)) || el.type === "email");
  if (pass) {
    const before = inputs.filter((el) => el !== pass && textish(el) && el !== otp && (el.compareDocumentPosition(pass) & Node.DOCUMENT_POSITION_FOLLOWING));
    user = before.reverse().find(userish) || before[0] || null;
  } else if (!otp) {
    user = inputs.find(userish) || null;
  }
  if (user) user.setAttribute("data-neovault", "${tag}-user");
  if (pass) pass.setAttribute("data-neovault", "${tag}-pass");
  if (otp) otp.setAttribute("data-neovault", "${tag}-otp");
  // The account a password-only page is for (Google shows it as text above the box).
  const shown = [...new Set((document.body.innerText.match(/[\\w.+-]+@[\\w-]+(\\.[\\w-]+)+/g) || []).map((x) => x.toLowerCase()))].slice(0, 20);
  return { user: !!user, pass: !!pass, otp: !!otp, typed: user ? user.value : "", shown };
})()`;

const FOCUS = (tag, box) => `(() => { const el = document.querySelector('[data-neovault="${tag}-${box}"]');
  if (!el) return false; el.focus(); el.select && el.select(); return true; })()`;
const LENGTH = (tag, box) => `(() => { const el = document.querySelector('[data-neovault="${tag}-${box}"]'); return el ? el.value.length : -1; })()`;

async function typeInto(tab, tag, box, value) {
  if (!(await tab.evaluate(FOCUS(tag, box)))) return false;
  await tab.send("Input.insertText", { text: value });
  return (await tab.evaluate(LENGTH(tag, box))) === value.length;
}

export async function fill({ session, orgIds, cdp, target, otp: wantOtp, username, submit }) {
  const tab = await connectTab(cdp, target);
  try {
    const origin = await tab.evaluate("location.origin");
    if (!/^https?:/.test(origin)) return { filled: false, fields: [], reason: "this tab is not a website" };
    const tag = crypto.randomBytes(4).toString("hex");
    const found = await tab.evaluate(FIND(tag));
    if (!found.user && !found.pass && !found.otp) return { filled: false, fields: [], reason: "no sign-in boxes on this page" };

    let matches = loginsForOrigin(orgIds.flatMap((o) => session.logins(o)), origin);
    const pickBy = username || (found.user ? null : found.typed) || null;
    if (pickBy) matches = matches.filter((l) => l.username.toLowerCase() === pickBy.toLowerCase());
    if (!matches.length) return { filled: false, fields: [], reason: `no saved login for ${new URL(origin).hostname} in this hat` };
    // A password box with no username box: never guess the account. Use the
    // login whose username the page shows; with none shown, only a single login.
    if (!found.user && !pickBy) {
      const named = (u) => found.shown.some((e) => e === u || (!u.includes("@") && e.split("@")[0] === u));
      const onPage = matches.filter((l) => named(l.username.toLowerCase()));
      if (onPage.length) matches = onPage;
      else if (found.shown.length || matches.length > 1) {
        return { filled: false, fields: [], reason: `this page asks for the password of ${found.shown[0] || "an account it does not name"}, and no saved login matches it; pass --username` };
      }
    }
    const login = matches[0];

    const fields = [];
    let last = null;
    if (found.user && login.username) {
      if (await typeInto(tab, tag, "user", session.secret(login, "username"))) { fields.push("username"); last = "user"; }
    }
    if (found.pass && login.hasPassword) {
      if (await typeInto(tab, tag, "pass", session.secret(login, "password"))) { fields.push("password"); last = "pass"; }
    }
    if (wantOtp && found.otp && login.hasTotp) {
      if (await typeInto(tab, tag, "otp", totp(session.secret(login, "totp")))) { fields.push("otp"); last = "otp"; }
    }
    if (!fields.length) {
      const why = wantOtp && found.otp && !login.hasTotp ? "this login has no saved 2FA secret" : "the boxes did not take the typing";
      return { filled: false, fields, login: login.username, reason: why };
    }
    if (submit && last) {
      await tab.evaluate(FOCUS(tag, last).replace("el.select && el.select();", ""));
      for (const type of ["keyDown", "keyUp"]) {
        await tab.send("Input.dispatchKeyEvent", { type, key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, ...(type === "keyDown" ? { text: "\r" } : {}) });
      }
    }
    const more = matches.length > 1 ? `; ${matches.length} logins fit this site, used the newest (pick one with --username)` : "";
    return { filled: true, fields, login: login.username, reason: `filled from ${login.name}${more}` };
  } finally {
    tab.close();
  }
}
