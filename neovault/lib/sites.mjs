// Which saved login belongs to which website.
const TWO_PART = new Set(["co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au", "co.nz", "co.jp", "com.br", "com.mx", "co.in", "co.za", "com.sg", "com.hk", "com.tr", "com.cn"]);

export function hostOf(u) {
  if (!u) return "";
  try {
    const s = /^[a-z][a-z0-9+.-]*:\/\//i.test(u) ? u : `https://${u}`;
    return new URL(s).hostname.toLowerCase().replace(/^www\./, "");
  } catch { return ""; }
}

export function baseDomain(host) {
  const parts = host.split(".");
  if (parts.length <= 2 || /^\d+\.\d+\.\d+\.\d+$/.test(host)) return host;
  const last2 = parts.slice(-2).join(".");
  return TWO_PART.has(last2) ? parts.slice(-3).join(".") : last2;
}

// Does a domain rule ("example.com") cover this host?
export const domainCovers = (rule, host) => host === rule || host.endsWith("." + rule);

// Best first: the same host, then the same base domain.
export function loginsForOrigin(logins, origin) {
  const host = hostOf(origin);
  const base = baseDomain(host);
  const scored = [];
  for (const l of logins) {
    let score = 0;
    for (const u of l.uris) {
      const h = hostOf(u);
      if (!h) continue;
      if (h === host) score = Math.max(score, 2);
      else if (baseDomain(h) === base) score = Math.max(score, 1);
    }
    if (score) scored.push({ l, score });
  }
  scored.sort((a, b) => b.score - a.score || String(b.l.revised).localeCompare(String(a.l.revised)));
  return scored.map((s) => s.l);
}
