// Neo Browser config: the one agent Chrome (one folder, one profile, one window), the hats, and the
// wall map (which part of the NeoCortex folder may use which hat).
//
// Sources, in order:
//   1. NEO_BROWSER_CONFIG, else ~/.neocortex/neo-browser/config.json
//      { home, hatsFile, defaultHat,
//        agentChrome: { program, folder, profile, port, idleQuitMinutes, savedLoginsHat },
//        hats: [{ id, account }], walls: { "work/": "work" } }
//      agentChrome: the one Chrome every hat shares. program: the Chrome program it runs (default: the
//      usual Mac path). profile: the one profile folder inside it (default "Default"); every hat works
//      in it, each as its own accounts. idleQuitMinutes: it quits by itself once no agent has had a tab
//      in it for this long (default 10). savedLoginsHat: the hat whose logins Chrome's own password
//      store holds (default the default hat); only that hat may fall back to them, every other hat
//      signs in from the vault only.
//      agentChrome.app and chrome are read only when program is not set. A setup that changed its
//      Chrome layout points them at a path that does not exist: tool servers still running older code
//      then refuse to start Chrome, with that path as the reason, instead of starting one.
//      account: the hat's own account (its Google account first). The vault's hat list adds the rest.
//   2. hatsFile (the vault's hat list). When it exists it is the one list of hats.
import { readFileSync, existsSync, realpathSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export const STATE_DIR = join(process.env.NEOCORTEX_HOME || join(homedir(), ".neocortex"), "neo-browser");
export const CONFIG_PATH = process.env.NEO_BROWSER_CONFIG || join(STATE_DIR, "config.json");
export const AGENT_DIR = join(STATE_DIR, "chrome");

export function expand(p) {
  if (!p || typeof p !== "string") return p;
  if (p === "~") return homedir();
  return p.startsWith("~/") ? join(homedir(), p.slice(2)) : p;
}

export function real(p) {
  try { return realpathSync(p); } catch { return p; }
}

function readJson(path) {
  try { return JSON.parse(readFileSync(path, "utf8")); } catch { return null; }
}

/** Turn any wall shape into [{ path: "work/", hat }], longest path first. */
function normWalls(w) {
  const out = [];
  if (Array.isArray(w)) {
    for (const x of w) if (x && (x.path || x.folder) && x.hat) out.push({ path: x.path || x.folder, hat: x.hat });
  } else if (w && typeof w === "object") {
    for (const [path, hat] of Object.entries(w)) if (typeof hat === "string") out.push({ path, hat });
  }
  return out
    .map((x) => ({ path: x.path.replace(/^\.?\/+/, "").replace(/\/*$/, "/"), hat: x.hat }))
    .sort((a, b) => b.path.length - a.path.length);
}

/** Read the vault's hat list. It may be an array, { hats: [...] } or { id: {...} }. */
function readHatsFile(path) {
  const doc = readJson(path);
  if (!doc) return null;
  let list = Array.isArray(doc) ? doc : Array.isArray(doc.hats) ? doc.hats : null;
  if (!list && doc.hats && typeof doc.hats === "object") list = Object.entries(doc.hats).map(([id, v]) => ({ id, ...v }));
  if (!list) return null;
  const hats = list.map((h) => (typeof h === "string" ? { id: h } : h)).filter((h) => h && h.id);
  const walls = normWalls(doc.walls || doc.wallMap || doc.wall_map);
  for (const h of hats) for (const f of h.folders || h.paths || []) walls.push(...normWalls([{ path: f, hat: h.id }]));
  const def = doc.defaultHat || doc.default || (hats.find((h) => h.default) || {}).id;
  return { hats, walls: walls.sort((a, b) => b.path.length - a.path.length), defaultHat: def };
}

const PROFILE_NAME = /^[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}$/;

export function loadConfig() {
  const cfg = readJson(CONFIG_PATH) || {};
  const home = real(expand(cfg.home) || join(homedir(), "neocortex"));
  const local = new Map((cfg.hats || []).map((h) => [h.id, h]));
  const fromVault = cfg.hatsFile && existsSync(expand(cfg.hatsFile)) ? readHatsFile(expand(cfg.hatsFile)) : null;

  const ids = fromVault ? fromVault.hats.map((h) => h.id) : [...local.keys()];
  const hats = {};
  for (const id of ids) {
    const l = local.get(id) || {};
    const v = (fromVault && fromVault.hats.find((h) => h.id === id)) || {};
    const accounts = [...new Set([l.account, ...(Array.isArray(l.accounts) ? l.accounts : []), v.account, ...(Array.isArray(v.accounts) ? v.accounts : [])]
      .filter((a) => typeof a === "string" && a.includes("@")).map((a) => a.toLowerCase()))];
    hats[id] = {
      id,
      label: v.label || v.name || l.label || id,
      // The hat's own account (its Google account first), and every account it may sign in as.
      account: accounts[0] || null,
      accounts,
    };
  }
  const walls = fromVault && fromVault.walls.length ? fromVault.walls : normWalls(cfg.walls);
  const defaultHat = (fromVault && fromVault.defaultHat) || cfg.defaultHat || ids[0] || null;
  const agent = cfg.agentChrome || {};
  const profile = String(agent.profile || "Default");
  if (!PROFILE_NAME.test(profile) || /^(System Profile|Guest Profile)$/i.test(profile)) throw new Error(`"${profile}" cannot be a Chrome profile folder name`);
  const idle = Number(agent.idleQuitMinutes);
  return {
    home,
    // The one Chrome every hat shares: its folder, its one profile, its remote control port (null:
    // pick a free one), and how long it may sit with no agent tab before it quits by itself.
    agent: {
      folder: real(expand(agent.folder) || AGENT_DIR),
      profile,
      port: Number(agent.port) || null,
      idleQuitMs: (Number.isFinite(idle) && idle > 0 ? idle : 10) * 60 * 1000,
      savedLoginsHat: agent.savedLoginsHat || defaultHat,
    },
    hats,
    walls: walls.filter((w) => hats[w.hat]),
    defaultHat,
    source: fromVault ? expand(cfg.hatsFile) : CONFIG_PATH,
    neovault: cfg.neovault || process.env.NEO_BROWSER_NEOVAULT || null,
    chrome: expand(agent.program) || expand(agent.app) || expand(cfg.chrome) || process.env.NEO_BROWSER_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    // Extra Chrome flags for the agent Chrome (the tests run it with --headless=new).
    chromeArgs: Array.isArray(cfg.chromeArgs) ? cfg.chromeArgs.map(String) : [],
  };
}
