// neovault: the agent door to the password vault.
// Run `neovault help` for the commands. No command prints a secret unless a
// person asks with --reveal at a terminal, or the output is handed straight
// to another program (see lib/guard.mjs).
import { readFileSync, existsSync, writeFileSync, rmSync } from "node:fs";
import { spawn, spawnSync } from "node:child_process";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import * as V from "./lib/vault.mjs";
import * as C from "./lib/crypto.mjs";
import * as cfgLib from "./lib/config.mjs";
import { loginsForOrigin, hostOf } from "./lib/sites.mjs";
import { stdoutVerdict } from "./lib/guard.mjs";
import { totp } from "./lib/totp.mjs";

const KIT = dirname(fileURLToPath(import.meta.url));
const HELP = `neovault: your passwords, in a vault on this Mac

  neovault has  --hat <hat> --origin <https://site>          is there a login for this site? {"has":true|false}
  neovault fill --hat <hat> --cdp <http://127.0.0.1:PORT> --target <tabId> [--otp] [--username <u>] [--submit]
                                                              types the login into that browser tab itself
  neovault list [--hat <hat>]                                 names, sites and usernames (no passwords)
  neovault get  [--hat <hat>] <name or site> [--field password|username|otp|notes|<field name>] [--reveal]
                                                              hands one secret to a program: use it inside $( )
                                                              a card also has --field number|exp|code|cardholder|brand
  neovault add-card --section <person> --name <name> --exp MM/YY [--cardholder <c>] [--brand <b>] [--zip <z>] [--notes <n>]
                                                              saves a card; the number, code and PIN come from
                                                              NEOVAULT_CARD_NUMBER, NEOVAULT_CARD_CODE, NEOVAULT_CARD_PIN
  neovault run  [--hat <hat>] --env NAME=<name or site>[:field] ... -- <command>
                                                              runs a command with secrets in its environment
  neovault import [--file <export.csv> [--as <section>]] [--dry-run]
                                                              opens the import page (browsers, Apple, Google, others)
  neovault init --hats <hats.json> --root <folder>            makes the hats' folders and robot accounts (safe to rerun)
  neovault status                                             is it running, which hats exist
  neovault hat                                                which hat this folder may use
  neovault owner-password --change                            sets a new master password you type in a Mac window
  neovault owner-password --window                            shows your vault sign-in in a Mac window, for the phone app
                          --reveal                            the same, in a terminal a person typed in
  neovault backup                                             locks a copy of the vault into iCloud Drive
  neovault sweep                                              moves logins the Bitwarden apps saved into each person's section

--hat defaults to the hat of the folder you are in. A folder may use only its own hat.`;

function parse(argv) {
  const flags = {}, pos = [], envs = [];
  let rest = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--") { rest = argv.slice(i + 1); break; }
    if (a.startsWith("--")) {
      const [k, inline] = a.slice(2).split("=", 2);
      const isBool = ["otp", "submit", "reveal", "window", "change", "dry-run", "json", "help"].includes(k);
      const v = inline !== undefined ? inline : isBool ? true : argv[++i];
      if (k === "env") envs.push(v);
      else if (k === "file") (flags.file ||= []).push(v);
      else flags[k] = v;
    } else pos.push(a);
  }
  return { flags, pos, envs, rest };
}

const out = (o) => process.stdout.write(JSON.stringify(o) + "\n");
const die = (msg, code = 1) => { process.stderr.write(`neovault: ${msg}\n`); process.exit(code); };

function context() {
  const cfg = cfgLib.loadConfig();
  const hats = cfgLib.loadHats(cfg);
  return { cfg, hats };
}

// Which hat, and is this folder allowed to use it?
function resolveHat(cfg, hats, asked) {
  const hat = asked || cfgLib.hatForFolder(hats, cfg.root);
  const why = cfgLib.checkWall(cfg, hats, hat);
  return { hat, refused: why };
}

async function agentSession(cfg, hat) {
  const email = cfg.agents?.[hat];
  const pw = cfgLib.keychainGet(cfgLib.agentSecretName(hat));
  if (!email || !pw) throw new Error(`the "${hat}" hat has no robot account yet; run neovault init`);
  const s = await V.Session.open(cfg.url, email, pw, sessionCache(cfgLib.agentSecretName(hat)));
  await s.sync();
  return s;
}

const sessionCache = (name) => cfgLib.sessionCache(name);

// Every login a hat may read: the sections in its vault list.
const hatOrgs = (cfg, hats, hat) => cfgLib.sectionsOf(hats, hat).map((sec) => cfg.orgs[sec]).filter(Boolean);
const hatLogins = (s, cfg, hats, hat) => hatOrgs(cfg, hats, hat).flatMap((o) => s.logins(o));

async function ownerSession(cfg) {
  const pw = cfgLib.keychainGet(cfgLib.OWNER_SECRET);
  if (!pw) throw new Error("the owner passphrase is not in the Keychain");
  const s = await V.Session.open(cfg.url, cfg.owner.email, pw, sessionCache(cfgLib.OWNER_SECRET));
  await s.sync();
  return s;
}

function findItem(logins, query) {
  const q = String(query || "").toLowerCase();
  if (!q) return [];
  const exact = logins.filter((l) => l.name.toLowerCase() === q || l.id === query);
  if (exact.length) return exact;
  if (/[./]/.test(q)) {
    const bySite = loginsForOrigin(logins, q.includes("://") ? q : `https://${q}`);
    if (bySite.length) return bySite;
  }
  return logins.filter((l) => l.name.toLowerCase().includes(q));
}

function readField(s, item, field) {
  if (field === "otp") {
    const t = s.secret(item, "totp");
    return t ? totp(t) : null;
  }
  return s.secret(item, field);
}

// ---- commands ----

async function cmdHas({ flags }) {
  const { cfg, hats } = context();
  const { hat, refused } = resolveHat(cfg, hats, flags.hat);
  if (refused) { out({ has: false, refused: true, reason: refused }); process.exit(3); }
  if (!flags.origin) die("--origin is needed");
  const s = await agentSession(cfg, hat);
  out({ has: loginsForOrigin(hatLogins(s, cfg, hats, hat), flags.origin).length > 0 });
}

async function cmdFill({ flags }) {
  const { cfg, hats } = context();
  const { hat, refused } = resolveHat(cfg, hats, flags.hat);
  if (refused) { out({ filled: false, fields: [], refused: true, reason: refused }); process.exit(3); }
  if (!flags.cdp || !flags.target) { out({ filled: false, fields: [], reason: "--cdp and --target are needed" }); process.exit(2); }
  const { fill } = await import("./lib/fill.mjs");
  try {
    const s = await agentSession(cfg, hat);
    const r = await fill({ session: s, orgIds: hatOrgs(cfg, hats, hat), cdp: flags.cdp, target: flags.target, otp: !!flags.otp, username: flags.username, submit: !!flags.submit });
    out(r);
    process.exit(r.filled ? 0 : 1);
  } catch (e) {
    out({ filled: false, fields: [], reason: e.message });
    process.exit(2);
  }
}

async function cmdList({ flags }) {
  const { cfg, hats } = context();
  const { hat, refused } = resolveHat(cfg, hats, flags.hat);
  if (refused) die(refused, 3);
  const s = await agentSession(cfg, hat);
  for (const l of hatLogins(s, cfg, hats, hat)) {
    out({ name: l.name, sites: l.uris.map(hostOf), username: l.username, has: [l.hasPassword && "password", l.hasTotp && "otp", l.hasNotes && "notes", ...(l.hasCard ? ["number", "exp", "code"] : []), ...l.fieldNames].filter(Boolean) });
  }
}

// Save a payment card into one person's section. The number, code and PIN come
// from the environment so they never sit in the command line or the shell history.
async function cmdAddCard({ flags }) {
  const { cfg } = context();
  const orgId = cfg.orgs[flags.section];
  if (!orgId) die(`no section called "${flags.section}"`);
  const number = (process.env.NEOVAULT_CARD_NUMBER || "").replace(/\D/g, "");
  const [mm, yy] = String(flags.exp || "").split("/");
  if (!flags.name || !number || !mm || !yy) die("--name, --exp MM/YY and NEOVAULT_CARD_NUMBER are needed");
  const s = await ownerSession(cfg);
  if (s.logins(orgId).some((l) => l.name.toLowerCase() === String(flags.name).toLowerCase())) die(`"${flags.name}" is already in the "${flags.section}" section`);
  const col = s.collections().find((c) => c.orgId === orgId);
  if (!col) die(`the "${flags.section}" section has no folder to put it in`);
  const fields = [];
  if (process.env.NEOVAULT_CARD_PIN) fields.push({ name: "pin", value: process.env.NEOVAULT_CARD_PIN, hidden: true });
  if (flags.zip) fields.push({ name: "zip", value: String(flags.zip) });
  const r = await s.addCard(orgId, col.id, {
    name: flags.name, notes: flags.notes, cardholder: flags.cardholder, brand: flags.brand, number,
    expMonth: String(Number(mm)), expYear: yy.length === 2 ? `20${yy}` : yy, code: process.env.NEOVAULT_CARD_CODE, fields,
  });
  out({ added: flags.name, id: r?.id || r?.Id, section: flags.section, last4: number.slice(-4) });
}

async function cmdGet({ flags, pos }) {
  const { cfg, hats } = context();
  const { hat, refused } = resolveHat(cfg, hats, flags.hat);
  if (refused) die(refused, 3);
  const field = flags.field || "password";
  const s = await agentSession(cfg, hat);
  const found = findItem(hatLogins(s, cfg, hats, hat), pos.join(" "));
  if (!found.length) die(`nothing called "${pos.join(" ")}" in the "${hat}" hat`, 4);
  const item = found[0];
  const verdict = stdoutVerdict({ reveal: !!flags.reveal });
  if (!verdict.ok) {
    process.stderr.write(`neovault: found "${item.name}" (${item.username}); not printed: ${verdict.why}\n`);
    process.exit(5);
  }
  const v = readField(s, item, field);
  if (v == null || v === "") die(`"${item.name}" has no ${field}`, 4);
  process.stdout.write(process.stdout.isTTY ? v + "\n" : v);
}

async function cmdRun({ flags, envs, rest }) {
  const { cfg, hats } = context();
  const { hat, refused } = resolveHat(cfg, hats, flags.hat);
  if (refused) die(refused, 3);
  if (!rest.length) die("put the command after --");
  const s = await agentSession(cfg, hat);
  const logins = hatLogins(s, cfg, hats, hat);
  const env = { ...process.env };
  for (const spec of envs) {
    const m = spec.match(/^([A-Za-z_][A-Za-z0-9_]*)=(.+?)(?::(password|username|otp|notes|[^:]+))?$/);
    if (!m) die(`--env ${spec}: write it as NAME=<name or site>[:field]`);
    const [, name, query, field = "password"] = m;
    const item = findItem(logins, query)[0];
    if (!item) die(`nothing called "${query}" in the "${hat}" hat`, 4);
    const v = readField(s, item, field);
    if (v == null) die(`"${item.name}" has no ${field}`, 4);
    env[name] = v;
  }
  const child = spawn(rest[0], rest.slice(1), { stdio: "inherit", env });
  child.on("exit", (code, sig) => process.exit(sig ? 1 : code ?? 1));
}

async function cmdHat() {
  const { cfg, hats } = context();
  out({ hat: cfgLib.hatForFolder(hats, cfg.root), folder: process.cwd() });
}

async function cmdStatus() {
  let cfg = null;
  try { cfg = cfgLib.loadConfig(); } catch (e) { out({ ready: false, reason: e.message }); process.exit(1); }
  const alive = await V.alive(cfg.url);
  const hats = cfgLib.loadHats(cfg);
  const pins = JSON.parse(readFileSync(join(KIT, "pins.json"), "utf8"));
  const bin = join(cfgLib.HOME, "bin", "vaultwarden");
  const version = existsSync(bin) ? (spawnSync(bin, ["--version"], { encoding: "utf8" }).stdout || "").split("\n")[0].trim().split(" ").pop() : null;
  out({
    ready: alive && hats.sections.every((x) => cfg.orgs?.[x.id]) && hats.hats.every((h) => cfg.agents?.[h.id]),
    server: alive ? "running" : "stopped", url: cfg.url, version, pinned: pins.vaultwarden.version,
    sections: hats.sections.map((x) => ({ id: x.id, folder: !!cfg.orgs?.[x.id] })),
    hats: hats.hats.map((h) => ({ id: h.id, reads: h.vault, robot: !!cfg.agents?.[h.id] })),
  });
}

// The person needs their passphrase once, for the phone app. It shows in a Mac
// window (never in a transcript) or, with --reveal, in a terminal they typed in.
// Ask a person for a new passphrase in a Mac window (typing hidden), twice.
function askHidden(prompt) {
  if (process.env.NEOVAULT_TEST_ANSWER) return process.env.NEOVAULT_TEST_ANSWER; // tests only
  const script = 'text returned of (display dialog (system attribute "NV_PROMPT") default answer "" with hidden answer with title "NeoVault" buttons {"Cancel", "OK"} default button "OK")';
  const r = spawnSync("osascript", ["-e", "activate", "-e", script], { env: { ...process.env, NV_PROMPT: prompt }, encoding: "utf8" });
  return r.status === 0 ? r.stdout.replace(/\n$/, "") : null;
}

// Change the owner passphrase: the vault re-locks the owner's key with the new
// one, the Keychain copy is updated, and a fresh backup is made with it.
async function changeOwnerPassword(cfg) {
  const oldPw = cfgLib.keychainGet(cfgLib.OWNER_SECRET);
  const a = askHidden("Type your new NeoVault master password (12 characters or more).");
  if (a == null) die("cancelled", 6);
  if (a.length < 12) die("too short: use 12 characters or more", 6);
  if (askHidden("Type it once more.") !== a) die("the two did not match; nothing changed", 6);
  const s = await V.Session.login(cfg.url, cfg.owner.email, oldPw);
  const pre = await (await fetch(cfg.url + "/identity/accounts/prelogin", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: cfg.owner.email }) })).json();
  const it = pre.kdfIterations ?? pre.KdfIterations;
  const oldKey = C.makeMasterKey(oldPw, cfg.owner.email, it);
  const newKey = C.makeMasterKey(a, cfg.owner.email, it);
  await s.api("POST", "/api/accounts/password", { json: {
    masterPasswordHash: C.masterPasswordHash(oldKey, oldPw),
    newMasterPasswordHash: C.masterPasswordHash(newKey, a),
    key: C.encrypt(s.userKey, C.stretch(newKey)),
  } });
  await V.Session.login(cfg.url, cfg.owner.email, a);
  cfgLib.keychainSet(cfgLib.OWNER_SECRET, a, "NeoVault owner passphrase (also unlocks the backups)");
  rmSync(join(cfgLib.HOME, "sessions", `${cfgLib.OWNER_SECRET}.enc`), { force: true });
  const b = spawnSync("/bin/bash", [join(cfgLib.HOME, "bin", "backup.sh")], { encoding: "utf8" });
  out({ changed: true, backup: b.status === 0 });
}

async function cmdOwnerPassword({ flags }) {
  const pw = cfgLib.keychainGet(cfgLib.OWNER_SECRET);
  if (!pw) die("no owner passphrase in the Keychain yet");
  const cfg = cfgLib.loadConfig();
  if (flags.change) return changeOwnerPassword(cfg);
  const server = cfg.phoneUrl || cfg.url;
  if (flags.window) {
    const script = 'display dialog "Your NeoVault sign-in, for the Bitwarden app on your phone or in Chrome. Write the passphrase on paper and keep it safe: it also unlocks your backups." & return & return & "Server: " & (system attribute "NV_SERVER") & return & "Email: " & (system attribute "NV_EMAIL") & return & "Passphrase: " & (system attribute "NV_PASS") with title "NeoVault" buttons {"Done"} default button "Done"';
    const r = spawnSync("osascript", ["-e", "activate", "-e", script], { env: { ...process.env, NV_SERVER: server, NV_EMAIL: cfg.owner.email, NV_PASS: pw }, stdio: "ignore" });
    out({ shown: r.status === 0 });
    return;
  }
  if (!flags.reveal || !process.stdout.isTTY || !process.stdin.isTTY) die("this shows your vault passphrase: use --window (a Mac window), or run it yourself in a terminal with --reveal", 5);
  process.stdout.write(`email:      ${cfg.owner.email}\npassphrase: ${pw}\nserver:     ${server}\n`);
}

// Logins the Bitwarden apps save ("Save this login?") land in the owner's own
// private area, which no robot can read. Move each into its person's section.
async function cmdSweep() {
  const { cfg, hats } = context();
  const s = await ownerSession(cfg);
  const cols = s.collections();
  let moved = 0;
  for (const c of s.data.ciphers || []) {
    if (c.organizationId || c.deletedDate || c.type !== 1) continue;
    const key = s.keyFor(c);
    const dec = (v) => (v ? C.decrypt(v, key) : "");
    const username = dec(c.login?.username);
    const section = hats.sections.find((x) => (x.accounts || []).map((a) => a.toLowerCase()).includes(username.toLowerCase()))?.id || hats.defaultSection;
    const orgId = cfg.orgs[section];
    const col = cols.find((x) => x.orgId === orgId);
    if (!orgId || !col) continue;
    const sealed = s.sealLogin(orgId, {
      name: dec(c.name), url: dec(c.login?.uris?.[0]?.uri), username,
      password: dec(c.login?.password), totp: dec(c.login?.totp), notes: dec(c.notes),
    });
    await s.api("PUT", `/api/ciphers/${c.id}/share`, { json: { cipher: { ...sealed, id: c.id }, collectionIds: [col.id] } });
    moved++;
  }
  out({ moved });
}

async function cmdBackup() {
  const r = spawnSync("/bin/bash", [join(cfgLib.HOME, "bin", "backup.sh")], { stdio: "inherit" });
  process.exit(r.status ?? 1);
}

async function cmdImport({ flags }) {
  const { cfg, hats } = context();
  const { serve, scanAll, view } = await import("./lib/import/server.mjs");
  if (flags["dry-run"]) {
    const v = view(scanAll(cfg, flags.file || [], flags.as), hats, {}, {});
    out({ sources: v.sources.map(({ label, person, count, hat, tickedByDefault }) => ({ label, person, count, hat, ticked: tickedByDefault })), byHat: v.plan.byHat, total: v.plan.total, merged: v.plan.merged, kept: v.plan.kept });
    return;
  }
  let done;
  const finished = new Promise((r) => (done = r));
  const { server, url } = await serve({ cfg, hats, files: flags.file || [], section: flags.as, port: Number(flags.port || 0), loginOwner: () => ownerSession(cfg), onDone: done });
  out({ page: url, note: "open this page, check the hats, press Import" });
  const timer = setTimeout(() => { process.stderr.write("neovault: the import page closed after 60 minutes without an import\n"); process.exit(6); }, 60 * 60 * 1000);
  const r = await finished;
  clearTimeout(timer);
  out({ imported: true, added: r.added, updated: r.updated, same: r.same, keptVault: r.keptVault, shredded: r.shredded });
  setTimeout(() => { server.close(); process.exit(0); }, 1500);
}

// Make the hats' folders, the robot accounts, and the owner account. Safe to rerun.
async function cmdInit({ flags }) {
  let cfg;
  try { cfg = cfgLib.loadConfig(); } catch { cfg = {}; }
  const env = readFileSync(join(cfgLib.HOME, "vaultwarden.env"), "utf8");
  const port = (env.match(/^ROCKET_PORT=(\d+)/m) || [])[1] || "8222";
  cfg.url = cfg.url || `http://127.0.0.1:${port}`;
  if (flags.hats) cfg.hats = flags.hats;
  if (flags.root) cfg.root = flags.root;
  if (flags["browser-folders"]) cfg.browserFolders = String(flags["browser-folders"]).split(",");
  if (!cfg.hats || !cfg.root) die("--hats and --root are needed the first time");
  cfg.orgs ||= {};
  cfg.agents ||= {};
  const hats = cfgLib.loadHats(cfg);
  cfg.owner = { ...(cfg.owner || {}), email: (hats.owner?.vaultEmail || cfg.owner?.email || "owner@neovault.local").toLowerCase(), name: hats.owner?.name || "Owner" };
  cfgLib.saveConfig(cfg);
  const envPath = join(cfgLib.HOME, "vaultwarden.env");
  if (!new RegExp(`^ORG_CREATION_USERS=${cfg.owner.email.replace(/[.]/g, "\\.")}$`, "m").test(env)) {
    writeFileSync(envPath, env.replace(/^ORG_CREATION_USERS=.*$/m, `ORG_CREATION_USERS=${cfg.owner.email}`), { mode: 0o600 });
    spawnSync("launchctl", ["kickstart", "-k", `gui/${process.getuid()}/com.neocortex.neovault`], { stdio: "ignore" });
    for (let i = 0; i < 30 && !(await V.alive(cfg.url)); i++) await new Promise((r) => setTimeout(r, 500));
  }
  if (!(await V.alive(cfg.url))) die(`the vault server is not answering at ${cfg.url}; run scripts/install.sh`);

  const step = (m) => process.stderr.write(`neovault: ${m}\n`);
  let ownerPw = cfgLib.keychainGet(cfgLib.OWNER_SECRET);
  if (!ownerPw) {
    const words = readFileSync("/usr/share/dict/words", "utf8").split("\n").filter((w) => /^[a-z]{4,7}$/.test(w));
    ownerPw = C.passphrase(words);
    cfgLib.keychainSet(cfgLib.OWNER_SECRET, ownerPw, "NeoVault owner passphrase (also unlocks the backups)");
    step("made the owner passphrase and saved it in the Keychain");
  }
  if (!cfg.ownerReady) {
    const admin = cfgLib.keychainGet(cfgLib.ADMIN_SECRET);
    if (!admin) die("no admin token in the Keychain; run scripts/install.sh");
    await V.adminInvite(cfg.url, admin, cfg.owner.email);
    try {
      await V.register(cfg.url, { email: cfg.owner.email, name: cfg.owner.name, password: ownerPw });
    } catch (e) { if (!/already exists/i.test(e.message)) throw e; }
    cfg.ownerReady = true;
    cfgLib.saveConfig(cfg);
    step(`owner account ${cfg.owner.email} is ready`);
  }
  const owner = await ownerSession(cfg);

  for (const x of hats.sections) {
    const known = owner.orgs().find((o) => o.id === cfg.orgs[x.id]);
    if (!known) {
      cfg.orgs[x.id] = await owner.createOrg(x.name, x.name);
      cfgLib.saveConfig(cfg);
      step(`made the "${x.name}" section`);
    }
  }
  await owner.sync();

  // One read-only robot per hat, a member of each section the hat reads.
  for (const h of hats.hats) {
    const email = `agent-${h.id}@neovault.local`;
    let pw = cfgLib.keychainGet(cfgLib.agentSecretName(h.id));
    if (!pw) { pw = C.robotPassword(); cfgLib.keychainSet(cfgLib.agentSecretName(h.id), pw, `NeoVault robot for the ${h.name} hat (read only)`); }
    for (const sec of h.vault) {
      const orgId = cfg.orgs[sec];
      const col = owner.collections().find((c) => c.orgId === orgId);
      let m = (await owner.members(orgId)).find((x) => x.email.toLowerCase() === email);
      if (m?.status === 2) continue;
      if (!m) await owner.inviteReadOnly(orgId, email, col.id);
      try {
        await V.register(cfg.url, { email, name: `Agent ${h.name}`, password: pw, iterations: 100000 });
      } catch (e) { if (!/already exists/i.test(e.message)) throw e; }
      m = (await owner.members(orgId)).find((x) => x.email.toLowerCase() === email);
      if (!m || m.status !== 1) die(`the "${h.id}" robot did not reach the accepted state in "${sec}" (status ${m?.status})`);
      await owner.confirm(orgId, m);
      step(`robot for "${h.name}" can read the "${sec}" section`);
    }
    cfg.agents[h.id] = email;
    cfgLib.saveConfig(cfg);
  }
  cfgLib.saveConfig(cfg);
  out({ ready: true, owner: cfg.owner.email, sections: hats.sections.map((x) => x.id), hats: hats.hats.map((h) => h.id) });
}

const COMMANDS = { sweep: cmdSweep, has: cmdHas, fill: cmdFill, list: cmdList, get: cmdGet, "add-card": cmdAddCard, run: cmdRun, hat: cmdHat, status: cmdStatus, "owner-password": cmdOwnerPassword, backup: cmdBackup, import: cmdImport, init: cmdInit };

const args = parse(process.argv.slice(2));
const name = args.pos.shift();
if (!name || name === "help" || args.flags.help || !COMMANDS[name]) {
  process.stdout.write(HELP + "\n");
  process.exit(name && !COMMANDS[name] && name !== "help" ? 1 : 0);
}
COMMANDS[name](args).catch((e) => die(e.message, 2));
