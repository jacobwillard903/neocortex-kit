#!/usr/bin/env node
/**
 * What is left to set up? Reads the setup state file and the kit's step
 * scripts and prints one plan, so the finish-setup skill never repeats a done
 * step and never has to guess which steps exist.
 *
 *   node steps.mjs                 the plan as JSON
 *   node steps.mjs --decline <s>   remember that the person said "skip <s>"
 *   node steps.mjs --undecline <s> forget that
 *
 * Kit: $NEOCORTEX_KIT, else the state file's "kit", else <home>/kit, else
 * ~/neocortex-kit. A folder is a kit when it holds setup/setup.sh.
 * Home: $NEOCORTEX_HOME, else ~/.neocortex (state file: setup-state.json).
 * Steps: setup/steps/NN-<name>.sh. Below 30 is the base (the setup app runs
 * it); 30 and up are the extras this skill runs.
 */
import { readFileSync, writeFileSync, existsSync, readdirSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";

const HOME = process.env.NEOCORTEX_HOME || join(homedir(), ".neocortex");
const STATE_PATH = join(HOME, "setup-state.json");
const DECLINED_PATH = join(HOME, "finish-setup.json");
const FIRST_EXTRA = 30;

/** The package, in the order the person meets it. `match` finds the step by name. */
const PIECES = [
  { piece: "memory", label: "Memory", match: /memory/ },
  { piece: "guards", label: "Safety guards and reply rules", match: /guards/ },
  { piece: "defaults", label: "Talk style and settings", match: /defaults/ },
  { piece: "neovault", label: "NeoVault", match: /vault/ },
  { piece: "neo-router", label: "Neo Router", match: /router/ },
  { piece: "neo-browser", label: "Neo Browser", match: /browser/ },
  { piece: "tailscale", label: "Tailscale and your phone", match: /tailscale|phone/ },
  { piece: "neospeak", label: "NeoSpeak", match: /speak/ },
  { piece: "neotracker", label: "NeoTracker", match: /tracker/ },
  { piece: "upkeep", label: "Upkeep", match: /upkeep/ },
  { piece: "voice", label: "Talk out loud", match: /^voice$/, question: true },
  { piece: "backup", label: "Folder backup", match: /backup/, question: true },
  { piece: "distill", label: "Notes from your chats", match: /distill/, question: true },
  { piece: "brain-nightly", label: "Night brain updates", match: /brain/, question: true },
];

const readJson = (p) => { try { return JSON.parse(readFileSync(p, "utf8")); } catch { return null; } };
const isKit = (d) => !!d && existsSync(join(d, "setup", "setup.sh"));

const state = readJson(STATE_PATH) || {};
const declined = readJson(DECLINED_PATH) || { declined: {} };
declined.declined ||= {};

const args = process.argv.slice(2);
for (const flag of ["--decline", "--undecline"]) {
  const i = args.indexOf(flag);
  if (i < 0) continue;
  const name = args[i + 1];
  if (!name) { console.error(`steps.mjs: ${flag} needs a step name`); process.exit(2); }
  if (flag === "--decline") declined.declined[name] = new Date().toISOString();
  else delete declined.declined[name];
  mkdirSync(HOME, { recursive: true });
  writeFileSync(DECLINED_PATH, JSON.stringify(declined, null, 2) + "\n");
}

const kit = [process.env.NEOCORTEX_KIT, state.kit, join(HOME, "kit"), join(homedir(), "neocortex-kit")].find(isKit) || null;

/** A step counts as done in any of the shapes a state file might use. */
function isDone(name) {
  const s = state.steps;
  if (Array.isArray(state.done) && state.done.includes(name)) return true;
  if (Array.isArray(s)) return s.some((x) => x && (x.step === name || x.name === name) && (x.state === "done" || x.done === true));
  const v = (s && s[name]) ?? state[name];
  if (v === "done" || v === true) return true;
  return !!v && typeof v === "object" && (v.state === "done" || v.status === "done" || v.done === true);
}

const files = kit && existsSync(join(kit, "setup", "steps")) ? readdirSync(join(kit, "setup", "steps")).sort() : [];
const steps = files
  .map((f) => f.match(/^(\d+)-(.+)\.sh$/))
  .filter(Boolean)
  .map((m) => ({ number: Number(m[1]), step: m[2], file: join(kit, "setup", "steps", m[0]) }));

const status = (s) => (isDone(s.step) ? "done" : declined.declined[s.step] ? "declined" : "todo");

const base = steps.filter((s) => s.number < FIRST_EXTRA).map((s) => ({ step: s.step, number: s.number, status: status(s) }));
const extras = steps.filter((s) => s.number >= FIRST_EXTRA);
const used = new Set();
const plan = PIECES.map((p) => {
  const s = extras.find((x) => !used.has(x.step) && p.match.test(x.step));
  if (!s) return { piece: p.piece, label: p.label, step: null, status: "not-built" };
  used.add(s.step);
  const row = { piece: p.piece, label: p.label, step: s.step, number: s.number, status: status(s) };
  if (p.question) row.question = true; // a yes or no the person answers (SKILL.md step 3d), not an install
  return row;
});
// Any extra the list above does not know yet still runs, after the known ones, in number order.
for (const s of extras) if (!used.has(s.step)) plan.push({ piece: s.step, label: s.step, step: s.step, number: s.number, status: status(s) });

const count = (st) => plan.filter((p) => p.status === st).length;
console.log(JSON.stringify({
  kit,
  setup: kit ? join(kit, "setup", "setup.sh") : null,
  stateFile: existsSync(STATE_PATH) ? STATE_PATH : null,
  base,
  plan,
  summary: { done: count("done"), todo: count("todo"), declined: count("declined"), notBuilt: count("not-built") },
}, null, 2));
