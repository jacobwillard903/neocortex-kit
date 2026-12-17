// Where saved passwords live on a Mac, and how to read them.
// Scanning reads names, sites and usernames only. Passwords are unlocked at
// import time, after the person presses Import, and stay in memory.
import { existsSync, readdirSync, readFileSync, statSync, mkdtempSync, copyFileSync, openSync, writeSync, fsyncSync, closeSync, unlinkSync, rmSync } from "node:fs";
import { execFileSync, spawnSync } from "node:child_process";
import { homedir, tmpdir } from "node:os";
import { join, basename, extname } from "node:path";
import crypto from "node:crypto";
import { hostOf } from "../sites.mjs";
import { expand } from "../config.mjs";

const AS = join(homedir(), "Library", "Application Support");

// Chrome-family browsers: where their profiles live and the name of the
// Keychain entry that unlocks their saved passwords.
export const BROWSERS = [
  { name: "Google Chrome", dir: join(AS, "Google/Chrome"), key: "Chrome Safe Storage" },
  { name: "Chrome Beta", dir: join(AS, "Google/Chrome Beta"), key: "Chrome Safe Storage" },
  { name: "Chrome Canary", dir: join(AS, "Google/Chrome Canary"), key: "Chrome Safe Storage" },
  { name: "Chromium", dir: join(AS, "Chromium"), key: "Chromium Safe Storage" },
  { name: "Brave", dir: join(AS, "BraveSoftware/Brave-Browser"), key: "Brave Safe Storage" },
  { name: "Microsoft Edge", dir: join(AS, "Microsoft Edge"), key: "Microsoft Edge Safe Storage" },
  { name: "Arc", dir: join(AS, "Arc/User Data"), key: "Arc Safe Storage" },
  { name: "Vivaldi", dir: join(AS, "Vivaldi"), key: "Vivaldi Safe Storage" },
  { name: "Opera", dir: join(AS, "com.operasoftware.Opera"), key: "Opera Safe Storage" },
];

const STORES = ["Login Data", "Login Data For Account"];
const CHROME_EPOCH_MS = Date.UTC(1601, 0, 1);

function sqliteJson(file, sql) {
  const out = execFileSync("sqlite3", ["-readonly", "-json", file, sql], { encoding: "utf8", maxBuffer: 256 * 1024 * 1024 });
  return out.trim() ? JSON.parse(out) : [];
}

export function shred(path) {
  try {
    const size = statSync(path).size;
    const fd = openSync(path, "r+");
    for (let off = 0; off < size; off += 1 << 20) writeSync(fd, crypto.randomBytes(Math.min(1 << 20, size - off)), 0, Math.min(1 << 20, size - off), off);
    fsyncSync(fd);
    closeSync(fd);
    unlinkSync(path);
    return true;
  } catch { return false; }
}

// Read one password store through a private copy, so a running browser is not disturbed.
function readStore(file, withSecrets) {
  const dir = mkdtempSync(join(tmpdir(), "neovault-"));
  const copy = join(dir, "store");
  try {
    copyFileSync(file, copy);
    const cols = withSecrets ? ", hex(password_value) AS pw" : "";
    return sqliteJson(copy, `SELECT origin_url AS url, username_value AS username, date_password_modified AS changed, date_created AS created, blacklisted_by_user AS never${cols} FROM logins WHERE length(password_value) > 0`);
  } finally {
    shred(copy);
    rmSync(dir, { recursive: true, force: true });
  }
}

function chromeTime(us) {
  const n = Number(us || 0);
  return n > 0 ? CHROME_EPOCH_MS + Math.floor(n / 1000) : 0;
}

function profileInfo(userDataDir) {
  try {
    const ls = JSON.parse(readFileSync(join(userDataDir, "Local State"), "utf8"));
    return ls.profile?.info_cache || {};
  } catch { return {}; }
}

function chromeSource(browser, userDataDir, profileDir, info, extra) {
  const dir = join(userDataDir, profileDir);
  const stores = STORES.map((s) => join(dir, s)).filter((p) => existsSync(p));
  if (!stores.length) return null;
  let rows = [];
  for (const s of stores) {
    try { rows.push(...readStore(s, false)); } catch {}
  }
  rows = rows.filter((r) => !r.never && /^https?:/.test(r.url));
  if (!rows.length) return null;
  return {
    id: crypto.createHash("sha1").update(dir).digest("hex").slice(0, 10),
    kind: "browser", browser: browser.name, key: browser.key, dir, stores,
    label: extra ? `${browser.name} folder "${basename(userDataDir)}"` : `${browser.name}: ${info.name || profileDir}`,
    email: info.user_name || "", person: info.gaia_name || "", folder: extra ? basename(userDataDir) : "",
    count: rows.length,
    entries: rows.map((r) => ({ url: r.url, host: hostOf(r.url), username: r.username || "", name: hostOf(r.url), modified: chromeTime(r.changed || r.created) })),
  };
}

export function scanBrowsers(extraDirs = []) {
  const out = [];
  for (const b of BROWSERS) {
    if (!existsSync(b.dir)) continue;
    const info = profileInfo(b.dir);
    const profiles = existsSync(join(b.dir, "Default")) || Object.keys(info).length
      ? readdirSync(b.dir).filter((d) => d === "Default" || /^Profile \d+$/.test(d))
      : ["."];
    for (const p of profiles) {
      const s = chromeSource(b, b.dir, p, info[p] || {}, false);
      if (s) out.push(s);
    }
  }
  // Extra Chrome folders (one per hat, made by an agent browser) use Chrome's key.
  for (const pattern of extraDirs) {
    const parent = expand(pattern.replace(/\/\*$/, ""));
    if (!existsSync(parent)) continue;
    const dirs = pattern.endsWith("/*") ? readdirSync(parent).map((d) => join(parent, d)) : [parent];
    for (const d of dirs) {
      if (!existsSync(join(d, "Default"))) continue;
      const info = profileInfo(d);
      const s = chromeSource(BROWSERS[0], d, "Default", info.Default || {}, true);
      if (s) out.push(s);
    }
  }
  return out;
}

// ---- export files (Apple Passwords, Google, other password managers) ----

export function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", q = false;
  text = text.replace(/^﻿/, "");
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; }
      else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i++;
      row.push(cell); rows.push(row); row = []; cell = "";
    } else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows.filter((r) => r.some((c) => c !== ""));
}

const COLS = {
  url: ["url", "login_uri", "website", "web site", "uri", "origin", "hostname", "login url"],
  username: ["username", "login_username", "login", "user", "user name", "email", "e-mail", "login name"],
  password: ["password", "login_password", "pass"],
  name: ["name", "title"],
  totp: ["otpauth", "login_totp", "totp", "otp", "otpsecret", "one-time password", "2fa"],
  notes: ["notes", "note", "extra", "comments", "comment"],
  modified: ["timepasswordchanged", "modified", "lastmodified", "last modified"],
};

function mapHeader(header) {
  const h = header.map((x) => x.trim().toLowerCase());
  const m = {};
  for (const [k, names] of Object.entries(COLS)) {
    const i = h.findIndex((x) => names.includes(x));
    if (i >= 0) m[k] = i;
  }
  return m.password !== undefined && (m.url !== undefined || m.username !== undefined) ? m : null;
}

function guessKind(header, path) {
  const h = header.join(",").toLowerCase();
  if (h.startsWith("title,url,username,password,notes,otpauth")) return "Apple Passwords";
  if (h.startsWith("name,url,username,password")) return "Google Passwords";
  if (h.includes("login_uri")) return "Bitwarden";
  if (h.includes("timepasswordchanged")) return "Firefox";
  if (h.includes("grouping")) return "LastPass";
  if (h.includes("otpsecret")) return "Dashlane";
  if (h.includes("archived") && h.includes("otpauth")) return "1Password";
  return `Export file ${basename(path)}`;
}

function readExport(path, withSecrets) {
  const text = readFileSync(path, "utf8");
  if (extname(path).toLowerCase() === ".json") {
    const doc = JSON.parse(text);
    if (doc.encrypted || !Array.isArray(doc.items)) return null;
    const entries = doc.items.filter((i) => i.type === 1 && i.login).map((i) => {
      const url = i.login.uris?.[0]?.uri || "";
      const e = { url, host: hostOf(url), username: i.login.username || "", name: i.name || hostOf(url), modified: Date.parse(i.revisionDate || "") || 0 };
      if (withSecrets) Object.assign(e, { password: i.login.password || "", totp: i.login.totp || "", notes: i.notes || "" });
      return e;
    });
    return { kind: "Bitwarden", entries };
  }
  const rows = parseCsv(text);
  if (rows.length < 1) return null;
  const m = mapHeader(rows[0]);
  if (!m) return null;
  const cell = (r, k) => (m[k] === undefined ? "" : (r[m[k]] || "").trim());
  const entries = rows.slice(1).filter((r) => cell(r, "password")).map((r) => {
    const url = cell(r, "url");
    const mod = cell(r, "modified");
    const e = { url, host: hostOf(url), username: cell(r, "username"), name: cell(r, "name") || hostOf(url), modified: mod ? (/^\d+$/.test(mod) ? Number(mod) : Date.parse(mod) || 0) : 0 };
    if (withSecrets) Object.assign(e, { password: cell(r, "password"), totp: cell(r, "totp"), notes: cell(r, "notes") });
    return e;
  });
  return { kind: guessKind(rows[0], path), entries };
}

export function exportFolders() {
  const h = homedir();
  return [join(h, "Downloads"), join(h, "Desktop"), join(h, "Documents"), join(h, "Library/Mobile Documents/com~apple~CloudDocs")];
}

export function scanFiles(extraFiles = [], lookInFolders = true) {
  const out = [];
  const candidates = new Set(extraFiles.map(expand));
  for (const d of lookInFolders ? exportFolders() : []) {
    let names = [];
    try { names = readdirSync(d); } catch { continue; }
    for (const n of names) {
      if (!/\.(csv|json)$/i.test(n)) continue;
      const p = join(d, n);
      try {
        const st = statSync(p);
        if (st.isFile() && st.size < 50 * 1024 * 1024) candidates.add(p);
      } catch {}
    }
  }
  for (const p of candidates) {
    try {
      const head = readFileSync(p, "utf8").slice(0, 4096);
      if (!/password/i.test(head)) continue;
      const r = readExport(p, false);
      if (!r || !r.entries.length) continue;
      out.push({
        id: crypto.createHash("sha1").update(p).digest("hex").slice(0, 10),
        kind: "file", label: `${r.kind} (${p.replace(homedir(), "~")})`, path: p, fileKind: r.kind,
        email: "", person: "", count: r.entries.length, entries: r.entries,
      });
    } catch {}
  }
  return out;
}

// ---- unlocking at import time ----

const keyCache = new Map();

// Asking the Keychain for a browser's key shows the Mac's "Allow" box once.
export function browserKey(service) {
  if (keyCache.has(service)) return keyCache.get(service);
  const r = spawnSync("security", ["find-generic-password", "-w", "-s", service], { encoding: "utf8", timeout: 180000 });
  if (r.status !== 0) throw new Error(`the Mac did not hand over "${service}" (the Allow box was closed or timed out)`);
  const key = crypto.pbkdf2Sync(r.stdout.replace(/\n$/, ""), "saltysalt", 1003, 16, "sha1");
  keyCache.set(service, key);
  return key;
}

function decryptChrome(hex, key) {
  const buf = Buffer.from(hex, "hex");
  const tag = buf.subarray(0, 3).toString();
  if (tag !== "v10" && tag !== "v11") throw new Error(`unknown browser lock "${tag}"`);
  const d = crypto.createDecipheriv("aes-128-cbc", key, Buffer.alloc(16, 0x20));
  return Buffer.concat([d.update(buf.subarray(3)), d.final()]).toString("utf8");
}

export function unlockSource(src) {
  if (src.kind === "file") return readExport(src.path, true).entries;
  const key = browserKey(src.key);
  const out = [];
  for (const store of src.stores) {
    for (const r of readStore(store, true)) {
      if (r.never || !/^https?:/.test(r.url)) continue;
      out.push({ url: r.url, host: hostOf(r.url), username: r.username || "", name: hostOf(r.url), modified: chromeTime(r.changed || r.created), password: decryptChrome(r.pw, key), totp: "", notes: "" });
    }
  }
  return out;
}
