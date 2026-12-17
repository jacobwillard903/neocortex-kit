// Google accounts in the one agent profile. Google keeps every signed-in account in one browser
// session (its multi-account sign-in), so all hats share it, and each page picks its account by
// address: `authuser=<email>` works on Gmail, Drive, Docs, Calendar, Meet and the rest.
//
// A hat's Google page goes to that hat's own account: an address with no account, or with a number
// (Google's /u/0, authuser=1, which point at whichever account signed in first), gets the hat's
// account added. An address naming an account of another hat is refused (the walls).
// accounts.google.com (sign-in, account chooser) is left alone: the login hook picks the hat's
// account there (login.mjs).

const SERVICE = /(^|\.)google\.com$/i;
const LEAVE = /^(accounts|www|ogs|apis|lh\d|ssl|fonts|play|chromewebstore|developers|support|policies|about|store|cloud)\.google\.com$|^google\.com$/i;

export class GoogleWallError extends Error {}

/** All accounts of every hat but this one (lowercase), minus this hat's own. */
function othersOf(cfg, hat) {
  const mine = new Set((cfg.hats[hat] && cfg.hats[hat].accounts) || []);
  const out = new Set();
  for (const [id, h] of Object.entries(cfg.hats)) if (id !== hat) for (const a of h.accounts || []) if (!mine.has(a)) out.add(a);
  return out;
}

/**
 * The address a hat opens for a url. Returns { url, changed }. Throws GoogleWallError when the url
 * names another hat's Google account. Non-Google addresses come back as they are.
 */
export function googleUrlFor(cfg, hat, raw) {
  let u;
  try { u = new URL(raw); } catch { return { url: raw, changed: false }; }
  if (!/^https?:$/.test(u.protocol) || !SERVICE.test(u.hostname) || LEAVE.test(u.hostname)) return { url: raw, changed: false };
  const account = cfg.hats[hat] && cfg.hats[hat].account;
  const others = othersOf(cfg, hat);
  const named = [u.searchParams.get("authuser"), ...(u.pathname.match(/\/u\/([^/]+)/) || []).slice(1)].filter(Boolean).map((x) => decodeURIComponent(x).toLowerCase());
  const foreign = named.find((x) => others.has(x));
  if (foreign) throw new GoogleWallError(`that Google address is for ${foreign}, an account of another hat; this session's hat (${hat}) uses ${account || "no Google account"}`);
  if (!account) return { url: raw, changed: false };
  const au = u.searchParams.get("authuser");
  // An account named by email that no other hat owns (the hat's own, or one only it may use): as is.
  if (au && au.includes("@")) return { url: raw, changed: false };
  // A number (or nothing) points at whichever account Google lists first: name the hat's own.
  u.searchParams.set("authuser", account);
  return { url: u.toString(), changed: true };
}
