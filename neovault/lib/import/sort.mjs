// Sort imported logins into hats and merge duplicates.
// Sorts into sections (one per person). Order: a person's choice on the confirm
// page, then the source (whose browser profile or account it came from), then
// the login's email domain, then the website's domain, then the default section.
import { baseDomain, domainCovers } from "../sites.mjs";

const lower = (s) => String(s || "").toLowerCase();

// Is this source the owner's own (ticked by default) or another person's?
export function describeSource(src, hats) {
  const email = lower(src.email);
  const own = new Set([...(hats.owner?.emails || []), ...(hats.sections.find((h) => h.id === hats.defaultSection)?.accounts || [])].map(lower));
  let hat = src.section || null;
  if (!hat && email) hat = hats.sections.find((h) => (h.accounts || []).map(lower).includes(email))?.id || null;
  if (!hat && src.folder) hat = hats.sections.find((h) => (h.browserFolders || []).some((f) => lower(src.folder).startsWith(lower(f))))?.id || null;
  if (!hat && email) hat = hatByEmail(email, hats);
  const mine = src.kind !== "browser" || !email || own.has(email);
  return { hat: hat || hats.defaultSection, mine, tickedByDefault: mine };
}

function hatByEmail(email, hats) {
  const dom = email.includes("@") ? email.split("@")[1] : "";
  if (!dom) return null;
  return hats.sections.find((h) => (h.emailDomains || []).some((d) => domainCovers(lower(d), dom)))?.id || null;
}

function hatBySite(host, hats) {
  let best = null;
  for (const h of hats.sections) for (const d of h.domains || []) {
    if (domainCovers(lower(d), host) && (!best || d.length > best.len)) best = { id: h.id, len: d.length };
  }
  return best?.id || null;
}

export function hatFor(entry, srcHat, hats, overrides = {}) {
  const site = baseDomain(entry.host);
  if (overrides[site]) return { hat: overrides[site], why: "your choice" };
  const owner = hats.sections.find((h) => (h.accounts || []).map(lower).includes(lower(entry.username)));
  if (owner) return { hat: owner.id, why: "its login is that person's own account" };
  if (srcHat !== hats.defaultSection) return { hat: srcHat, why: "its source" };
  const byEmail = hatByEmail(lower(entry.username), hats);
  if (byEmail) return { hat: byEmail, why: "its login email" };
  const bySite = hatBySite(entry.host, hats);
  if (bySite) return { hat: bySite, why: "the website" };
  return { hat: srcHat, why: "default" };
}

// ticks: { sourceId: true|false }. Returns the merged list and a summary with no secrets.
export function plan(sources, hats, ticks = {}, overrides = {}) {
  const merged = new Map();
  let total = 0, dupes = 0;
  for (const src of sources) {
    const d = describeSource(src, hats);
    const on = ticks[src.id] ?? d.tickedByDefault;
    if (!on) continue;
    for (const e of src.entries) {
      if (!e.host) continue;
      if ((hats.ignore || []).some((w) => lower(`${e.username} ${e.host}`).includes(lower(w)))) continue;
      total++;
      const { hat, why } = hatFor(e, d.hat, hats, overrides);
      const key = `${hat}|${e.host}|${lower(e.username)}`;
      const prev = merged.get(key);
      if (prev) {
        dupes++;
        if ((e.modified || 0) > (prev.modified || 0)) merged.set(key, { ...e, hat, why, sourceId: src.id });
      } else merged.set(key, { ...e, hat, why, sourceId: src.id });
    }
  }
  const list = [...merged.values()];
  const byHat = {};
  for (const h of hats.sections) byHat[h.id] = 0;
  const sites = new Map();
  for (const e of list) {
    byHat[e.hat] = (byHat[e.hat] || 0) + 1;
    const site = baseDomain(e.host);
    const s = sites.get(site) || { site, hats: {}, logins: 0, usernames: new Set(), why: e.why };
    s.hats[e.hat] = (s.hats[e.hat] || 0) + 1;
    s.logins++;
    if (e.username) s.usernames.add(e.username);
    sites.set(site, s);
  }
  return {
    list,
    summary: {
      total, merged: dupes, kept: list.length, byHat,
      sites: [...sites.values()].map((s) => ({ ...s, usernames: [...s.usernames].slice(0, 4) })).sort((a, b) => b.logins - a.logins || a.site.localeCompare(b.site)),
    },
  };
}
