// Where NeoVault keeps things, the hat list, the wall check, and the Keychain.
// Secrets live only in the macOS Keychain as ccenv.NEOVAULT_*; config.json holds
// no secret (addresses, ids, paths).
import { readFileSync, writeFileSync, existsSync, mkdirSync, realpathSync } from "node:fs";
import { execFileSync, spawnSync } from "node:child_process";
import { homedir } from "node:os";
import { randomBytes, createCipheriv, createDecipheriv } from "node:crypto";
import { join, dirname, relative, resolve, sep } from "node:path";

export const HOME = process.env.NEOVAULT_HOME || join(homedir(), ".neocortex", "neovault");
export const CONFIG_PATH = join(HOME, "config.json");

export const expand = (p) => (p && p.startsWith("~/") ? join(homedir(), p.slice(2)) : p);

export function loadConfig() {
  if (!existsSync(CONFIG_PATH)) throw new Error(`NeoVault is not set up on this Mac yet (no ${CONFIG_PATH})`);
  return JSON.parse(readFileSync(CONFIG_PATH, "utf8"));
}

export function saveConfig(cfg) {
  mkdirSync(dirname(CONFIG_PATH), { recursive: true });
  writeFileSync(CONFIG_PATH, JSON.stringify(cfg, null, 2) + "\n", { mode: 0o600 });
}

// Hats are identities an agent works as (one browser each). Sections are the
// vault's folders, one per person whose logins they hold. A hat reads the
// sections in its "vault" list. With no sections, each hat is its own section.
export function loadHats(cfg) {
  const doc = JSON.parse(readFileSync(expand(cfg.hats), "utf8"));
  const ids = new Set(doc.hats.map((h) => h.id));
  if (!ids.has(doc.default)) throw new Error(`hats.json: the default hat "${doc.default}" is not in the list`);
  const sections = doc.sections || doc.hats.map((h) => ({ id: h.id, name: h.name, accounts: h.accounts, emailDomains: h.emailDomains, domains: h.domains, browserFolders: h.browserFolders }));
  const sectionIds = new Set(sections.map((s) => s.id));
  for (const h of doc.hats) {
    h.vault = h.vault || [h.id];
    for (const v of h.vault) if (!sectionIds.has(v)) throw new Error(`hats.json: hat "${h.id}" reads section "${v}", which is not in the list`);
  }
  const defaultSection = doc.defaultSection || doc.hats.find((h) => h.id === doc.default).vault[0];
  return { ...doc, sections, defaultSection };
}

export const sectionsOf = (hats, hat) => hats.hats.find((h) => h.id === hat)?.vault || [];

// The estate root and every git worktree of it count as the same folder tree,
// so an agent working in a worktree gets the same wall as in the main folder.
function estateRelative(cwd, root) {
  const real = (p) => { try { return realpathSync(p); } catch { return resolve(p); } };
  const r = real(root);
  const c = real(cwd);
  if (c === r || c.startsWith(r + sep)) return relative(r, c);
  try {
    const out = execFileSync("git", ["-C", c, "rev-parse", "--show-toplevel", "--git-common-dir"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim().split("\n");
    const top = real(out[0]);
    const common = real(resolve(c, out[1]));
    if (common === join(r, ".git")) return relative(top, c);
  } catch {}
  return null;
}

// Which hat may a caller in this folder use? Longest matching folder wins;
// anything else gets the default hat.
export function hatForFolder(hats, root, cwd = process.cwd()) {
  const rel = estateRelative(cwd, expand(root));
  if (rel === null) return hats.default;
  const path = rel.split(sep).join("/") + "/";
  let best = null;
  for (const h of hats.hats) {
    for (const f of h.folders || []) {
      const dir = f.endsWith("/") ? f : f + "/";
      if (path.startsWith(dir) && (!best || dir.length > best.len)) best = { id: h.id, len: dir.length };
    }
  }
  return best ? best.id : hats.default;
}

export function checkWall(cfg, hats, hat) {
  if (!hats.hats.some((h) => h.id === hat)) return `there is no hat called "${hat}"`;
  const allowed = hatForFolder(hats, cfg.root);
  if (allowed !== hat) return `this folder may use the "${allowed}" hat only, not "${hat}"`;
  return null;
}

export const keychainName = (name) => `ccenv.${name}`;

export function keychainGet(name) {
  const r = spawnSync("security", ["find-generic-password", "-s", keychainName(name), "-w"], { encoding: "utf8", timeout: 15000 });
  if (r.status !== 0) return null;
  return r.stdout.replace(/\n$/, "");
}

// The secret goes in through security's own command prompt on stdin (as hex),
// never on a command line where ps can see it. Its password prompt cuts
// values at 128 characters, so it is not used.
export function keychainSet(name, secret, note) {
  if (Buffer.byteLength(secret) > 1500) throw new Error("too long for the Keychain prompt");
  const q = (v) => `"${String(v).replace(/["\\]/g, "")}"`;
  const line = `add-generic-password -U -a ccenv -s ${q(keychainName(name))} -l ${q(keychainName(name))} -j ${q(note || "NeoVault")} -X ${Buffer.from(secret, "utf8").toString("hex")}\n`;
  const r = spawnSync("security", ["-i"], { input: line, encoding: "utf8", timeout: 15000 });
  if (r.status !== 0 || /error|usage/i.test(r.stderr || "")) throw new Error(`could not save ${keychainName(name)} in the Keychain`);
}

// A saved sign-in (refresh token and the still-locked keys) is too long for the
// Keychain prompt, so it lives in a file locked with a key that is in the Keychain.
export function sessionCache(name) {
  const file = join(HOME, "sessions", `${name}.enc`);
  const keyOf = () => {
    let k = keychainGet(`${PREFIX}SESSION_KEY`);
    if (!k) { k = randomBytes(32).toString("hex"); keychainSet(`${PREFIX}SESSION_KEY`, k, "NeoVault key for saved sign-ins"); }
    return Buffer.from(k, "hex");
  };
  return {
    get() {
      try {
        const buf = readFileSync(file);
        const d = createDecipheriv("aes-256-gcm", keyOf(), buf.subarray(0, 12));
        d.setAuthTag(buf.subarray(12, 28));
        return JSON.parse(Buffer.concat([d.update(buf.subarray(28)), d.final()]).toString());
      } catch { return null; }
    },
    set(v) {
      const iv = randomBytes(12);
      const c = createCipheriv("aes-256-gcm", keyOf(), iv);
      const ct = Buffer.concat([c.update(JSON.stringify(v)), c.final()]);
      mkdirSync(dirname(file), { recursive: true, mode: 0o700 });
      writeFileSync(file, Buffer.concat([iv, c.getAuthTag(), ct]), { mode: 0o600 });
    },
  };
}

// Tests use their own prefix so they never touch the real entries.
const PREFIX = process.env.NEOVAULT_KEYCHAIN_PREFIX || "NEOVAULT_";
export const agentSecretName = (hat) => `${PREFIX}AGENT_${hat.toUpperCase().replace(/[^A-Z0-9]/g, "_")}`;
export const OWNER_SECRET = `${PREFIX}OWNER`;
export const ADMIN_SECRET = `${PREFIX}ADMIN_TOKEN`;
