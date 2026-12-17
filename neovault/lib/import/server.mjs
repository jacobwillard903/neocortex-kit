// The one local confirm page for an import. Loopback only, behind a random
// token in the address. Passwords never reach the page.
import http from "node:http";
import crypto from "node:crypto";
import { readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { scanBrowsers, scanFiles, unlockSource, shred } from "./sources.mjs";
import { describeSource, plan } from "./sort.mjs";
import { hostOf } from "../sites.mjs";

const PAGE = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "page.html"));

export function scanAll(cfg, files, section) {
  const browsers = process.env.NEOVAULT_NO_BROWSERS ? [] : scanBrowsers(cfg.browserFolders || []);
  const fromFiles = scanFiles(files, !process.env.NEOVAULT_NO_BROWSERS);
  // --as <section>: the files named with --file belong to that person.
  if (section) for (const s of fromFiles) if (files.some((f) => s.path.endsWith(f.replace(/^~/, "")))) s.section = section;
  return [...browsers, ...fromFiles];
}

export function view(sources, hats, ticks, overrides) {
  const p = plan(sources, hats, ticks, overrides);
  return {
    hats: hats.sections.map((h) => ({ id: h.id, name: h.name })),
    sources: sources.map((s) => {
      const d = describeSource(s, hats);
      return { id: s.id, kind: s.kind, label: s.label, email: s.email, person: d.mine ? "" : s.person || s.email, count: s.count, hat: d.hat, tickedByDefault: d.tickedByDefault };
    }),
    plan: p.summary,
  };
}

// Put the chosen logins into each hat's folder. Same site and username already
// there: kept when identical, replaced only when the import is newer.
export async function runImport({ owner, cfg, hats, sources, ticks, overrides }) {
  const unlocked = sources.map((s) => {
    const d = describeSource(s, hats);
    if (!(ticks[s.id] ?? d.tickedByDefault)) return { ...s, entries: [] };
    return { ...s, entries: unlockSource(s) };
  });
  const { list } = plan(unlocked, hats, ticks, overrides);
  await owner.sync();
  const cols = owner.collections();
  const counts = { added: 0, updated: 0, same: 0, keptVault: 0 };
  for (const h of hats.sections) {
    const orgId = cfg.orgs?.[h.id];
    const mine = list.filter((e) => e.hat === h.id);
    if (!mine.length) continue;
    if (!orgId) throw new Error(`the "${h.id}" section has no vault folder yet; run neovault init first`);
    const col = cols.find((c) => c.orgId === orgId);
    const existing = new Map();
    for (const l of owner.logins(orgId)) for (const u of l.uris) existing.set(`${hostOf(u)}|${l.username.toLowerCase()}`, l);
    const fresh = [];
    for (const e of mine) {
      const have = existing.get(`${e.host}|${e.username.toLowerCase()}`);
      if (!have) { fresh.push(e); continue; }
      if (owner.secret(have, "password") === e.password) { counts.same++; continue; }
      if (e.modified && e.modified > Date.parse(have.revised || 0)) {
        await owner.updateLogin(orgId, have.id, {
          name: have.name, url: have.uris[0], username: have.username, password: e.password,
          totp: owner.secret(have, "totp") || e.totp, notes: owner.secret(have, "notes") || e.notes,
        }, [col.id]);
        counts.updated++;
      } else counts.keptVault++;
    }
    await owner.importToOrg(orgId, col.id, col.name, fresh);
    counts.added += fresh.length;
  }
  let shredded = 0;
  for (const s of unlocked) if (s.kind === "file" && s.entries.length && shred(s.path)) shredded++;
  for (const s of unlocked) for (const e of s.entries) { e.password = ""; e.totp = ""; }
  return { ...counts, shredded };
}

export function serve({ cfg, hats, files, section, loginOwner, port = 0, onDone }) {
  const token = crypto.randomBytes(18).toString("base64url");
  let sources = scanAll(cfg, files, section);
  let busy = false;
  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, "http://127.0.0.1");
    const send = (code, body, type = "application/json") => { res.writeHead(code, { "Content-Type": type, "Cache-Control": "no-store" }); res.end(type === "application/json" ? JSON.stringify(body) : body); };
    if (url.searchParams.get("t") !== token) return send(403, { error: "wrong page address" });
    if (req.method === "GET" && url.pathname === "/") return send(200, PAGE, "text/html; charset=utf-8");
    let body = {};
    if (req.method === "POST") {
      const chunks = [];
      for await (const c of req) chunks.push(c);
      try { body = JSON.parse(Buffer.concat(chunks).toString() || "{}"); } catch {}
    }
    const ticks = body.ticks || {}, overrides = body.overrides || {};
    try {
      if (url.pathname === "/api/scan") { sources = scanAll(cfg, files, section); return send(200, view(sources, hats, ticks, overrides)); }
      if (url.pathname === "/api/plan") return send(200, view(sources, hats, ticks, overrides));
      if (url.pathname === "/api/open-passwords") { spawn("open", ["-a", "Passwords"], { stdio: "ignore", detached: true }).unref(); return send(200, { ok: true }); }
      if (url.pathname === "/api/import" && req.method === "POST") {
        if (busy) return send(409, { ok: false, error: "an import is already running" });
        busy = true;
        try {
          const owner = await loginOwner();
          const r = await runImport({ owner, cfg, hats, sources, ticks, overrides });
          const message = `${r.added} logins added, ${r.updated} updated, ${r.same} were already there` +
            (r.keptVault ? `, ${r.keptVault} kept the vault's newer copy` : "") + (r.shredded ? `. ${r.shredded} export files erased.` : ".");
          send(200, { ok: true, message, ...r });
          onDone?.(r);
        } finally { busy = false; }
        return;
      }
      send(404, { error: "not found" });
    } catch (e) {
      send(500, { ok: false, error: e.message });
    }
  });
  return new Promise((resolve) => server.listen(port, "127.0.0.1", () => resolve({ server, url: `http://127.0.0.1:${server.address().port}/?t=${token}` })));
}
