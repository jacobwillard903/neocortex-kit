// The walls: which hat a session may use.
//
// The rule, in order:
//   1. The working folder picks the hat (the wall map, longest match wins; the
//      rest of the NeoCortex folder and anything outside it get the default hat).
//   2. A session may name a narrower folder (`folder`), never a wider one or a
//      sibling: a session in work/ cannot say it is in school/.
//   3. A session that has already written files under one walled folder may not
//      use a different walled hat. A session at the top folder that has only
//      written under work/ gets the work hat by itself.
//   4. Once a session has used a hat, it keeps that hat.
import { readFileSync, readdirSync, statSync, existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { homedir } from "node:os";
import { join, relative, resolve, isAbsolute, sep } from "node:path";
import { real } from "./config.mjs";

export class WallError extends Error {}

function inside(base, p) {
  const r = relative(base, p);
  return r === "" || (!r.startsWith("..") && !isAbsolute(r));
}

/** Map a folder to a path relative to the NeoCortex folder, or null when outside.
 *  A git worktree of the NeoCortex folder counts as the NeoCortex folder. */
export function estatePath(cfg, folder) {
  const f = real(folder);
  if (inside(cfg.home, f)) return relative(cfg.home, f).split(sep).join("/");
  try {
    const common = execFileSync("git", ["-C", f, "rev-parse", "--path-format=absolute", "--git-common-dir"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], timeout: 3000 }).trim();
    if (real(common) === real(join(cfg.home, ".git"))) {
      const top = execFileSync("git", ["-C", f, "rev-parse", "--show-toplevel"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], timeout: 3000 }).trim();
      return relative(real(top), f).split(sep).join("/");
    }
  } catch {}
  return null;
}

export function hatForPath(cfg, rel) {
  if (rel === null) return cfg.defaultHat;
  const p = rel === "" ? "" : rel.replace(/\/*$/, "/");
  for (const w of cfg.walls) if (p.startsWith(w.path)) return w.hat;
  return cfg.defaultHat;
}

/** Find this session's transcript (Claude Code writes one per session id). */
function transcriptPath() {
  const id = process.env.CLAUDE_CODE_SESSION_ID;
  if (!id || !/^[0-9a-f-]{8,}$/i.test(id)) return null;
  const base = join(process.env.CLAUDE_CONFIG_DIR || join(homedir(), ".claude"), "projects");
  try {
    for (const d of readdirSync(base)) {
      const p = join(base, d, `${id}.jsonl`);
      if (existsSync(p)) return p;
    }
  } catch {}
  return null;
}

const WRITE_TOOL = /(^|_)(Edit|Write|MultiEdit|NotebookEdit)$/;
let writtenCache = { path: null, size: -1, hats: new Set() };

/** Walled hats this session has written files for (file edits only, never reads). */
export function writtenHats(cfg) {
  const p = transcriptPath();
  if (!p) return new Set();
  let size;
  try { size = statSync(p).size; } catch { return new Set(); }
  if (writtenCache.path === p && writtenCache.size === size) return writtenCache.hats;
  const hats = new Set();
  for (const line of readFileSync(p, "utf8").split("\n")) {
    if (!line.includes('"tool_use"') || !line.includes("file_path")) continue;
    let msg;
    try { msg = JSON.parse(line); } catch { continue; }
    const content = msg && msg.message && msg.message.content;
    if (!Array.isArray(content)) continue;
    for (const c of content) {
      if (c.type !== "tool_use" || !WRITE_TOOL.test(c.name || "")) continue;
      const fp = c.input && (c.input.file_path || c.input.notebook_path);
      if (typeof fp !== "string" || !isAbsolute(fp)) continue;
      const rel = estatePath(cfg, fp.replace(/\/[^/]*$/, "") || "/");
      const hat = rel === null ? null : hatForPath(cfg, rel);
      if (hat && hat !== cfg.defaultHat) hats.add(hat);
    }
  }
  writtenCache = { path: p, size, hats };
  return hats;
}

/** The folder this session works in: set by the harness when it starts the tool. */
export function sessionFolder() {
  return real(process.env.NEO_BROWSER_FOLDER || process.cwd());
}

/**
 * Decide the hat. Throws WallError with a plain reason when refused.
 * @param {object} cfg loadConfig()
 * @param {{hat?: string, folder?: string, locked?: string|null, base?: string}} req
 */
export function resolveHat(cfg, req = {}) {
  const base = req.base || sessionFolder();
  let folder = base;
  if (req.folder) {
    const f = real(resolve(base, req.folder));
    const baseRel = estatePath(cfg, base);
    const fRel = estatePath(cfg, f);
    const narrower = inside(base, f) || (baseRel !== null && fRel !== null && (baseRel === "" || (fRel + "/").startsWith(baseRel.replace(/\/*$/, "/"))));
    if (!narrower) throw new WallError(`folder ${req.folder} is outside this session's folder; a session can only narrow its folder`);
    folder = f;
  }
  const rel = estatePath(cfg, folder);
  const wallHat = hatForPath(cfg, rel);
  const written = writtenHats(cfg);

  const allowed = new Set([wallHat]);
  let auto = null;
  if (wallHat === cfg.defaultHat && !req.folder && written.size === 1) {
    auto = [...written][0];
    allowed.add(auto);
  }
  if (req.hat && !cfg.hats[req.hat]) throw new WallError(`there is no hat called ${req.hat}; hats: ${Object.keys(cfg.hats).join(", ")}`);
  const hat = req.hat || req.locked || auto || wallHat;

  if (req.locked && hat !== req.locked) throw new WallError(`this session already uses the ${req.locked} hat and cannot switch to ${hat}`);
  if (!allowed.has(hat) && !(req.locked && hat === req.locked)) {
    const where = rel === null ? "outside the NeoCortex folder" : `in ${rel || "the top folder"}`;
    throw new WallError(`the ${hat} hat is walled off from this session (it works ${where}, which uses the ${wallHat} hat)`);
  }
  if (hat !== cfg.defaultHat) {
    const other = [...written].filter((h) => h !== hat);
    if (other.length) throw new WallError(`this session has edited files that belong to the ${other.join(", ")} hat, so it cannot use the ${hat} hat`);
  }
  return { hat, folder, rel, wallHat };
}
