// End-to-end test on a throwaway vault: its own server, folder, port and
// Keychain names, so the real vault is never touched.
//   node --experimental-websocket test/e2e.mjs   (plain node on Node 22 and newer)
// Checks: setup, import from an export file (and the file is erased), the walls,
// the output guard, and fill + 2FA into a real Chrome tab on a local login page.
import { spawn, spawnSync, execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync, mkdirSync, existsSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import http from "node:http";
import crypto from "node:crypto";
import { totp } from "../lib/totp.mjs";

const KIT = join(dirname(fileURLToPath(import.meta.url)), "..");
const BIN = join(KIT, "bin", "neovault");
const VW = process.env.NEOVAULT_TEST_SERVER || join(process.env.HOME, ".neocortex", "neovault", "bin", "vaultwarden");
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const T = mkdtempSync(join(tmpdir(), "neovault-e2e-"));
const PORT = 8299, CDP = 9399;
const PREFIX = "NEOVAULT_E2E_";
const env = { ...process.env, NEOVAULT_HOME: T, NEOVAULT_KEYCHAIN_PREFIX: PREFIX, NEOVAULT_NO_BROWSERS: "1" };
const kids = [];
let failed = 0;
const ok = (cond, what) => { console.log(`${cond ? "ok  " : "FAIL"} ${what}`); if (!cond) failed++; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function nv(args, cwd, extra = {}) {
  const r = spawnSync(BIN, args, { cwd, env: { ...env, ...extra }, encoding: "utf8" });
  if (process.env.NEOVAULT_DEBUG && r.stderr) console.log(`   [${args[0]}] ${r.stderr.trim()}`);
  return r;
}

function cleanup() {
  for (const k of kids) try { k.kill("SIGTERM"); } catch {}
  for (const n of ["OWNER", "ADMIN_TOKEN", "AGENT_ME", "AGENT_WORK", "SESSION_KEY"]) spawnSync("security", ["delete-generic-password", "-s", `ccenv.${PREFIX}${n}`], { stdio: "ignore" });
  rmSync(T, { recursive: true, force: true });
}

// A small login site: email + password, then a 2FA code, then "Welcome".
const USER = "robot@work.test";
const PASS = crypto.randomBytes(12).toString("base64url");
const KEY = `k-${crypto.randomBytes(6).toString("hex")}`;
const OTP_SECRET = [...crypto.randomBytes(10)].map((b) => "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"[b % 32]).join("");
let site;
async function startSite() {
  const page = (body) => `<!doctype html><html><body>${body}</body></html>`;
  site = http.createServer((req, res) => {
    const u = new URL(req.url, "http://x");
    if (req.method === "POST") {
      let b = "";
      req.on("data", (c) => (b += c));
      req.on("end", () => {
        const f = new URLSearchParams(b);
        if (u.pathname === "/login" && f.get("email") === USER && f.get("password") === PASS) { res.writeHead(302, { Location: "/otp" }); return res.end(); }
        if (u.pathname === "/otp" && f.get("code") === totp(OTP_SECRET)) { res.writeHead(302, { Location: "/welcome" }); return res.end(); }
        res.writeHead(200, { "Content-Type": "text/html" }); res.end(page("<h1>Wrong</h1>"));
      });
      return;
    }
    res.writeHead(200, { "Content-Type": "text/html" });
    if (u.pathname === "/login") return res.end(page(`<form method="post" action="/login"><input name="email" type="email" autocomplete="username"><input name="password" type="password"><button>Sign in</button></form>`));
    if (u.pathname === "/otp") return res.end(page(`<form method="post" action="/otp"><input name="code" autocomplete="one-time-code" inputmode="numeric"><button>Verify</button></form>`));
    if (u.pathname === "/welcome") return res.end(page("<h1>Welcome</h1>"));
    if (u.pathname === "/other") return res.end(page(`<p>someone.else@work.test</p><form method="post" action="/login"><input name="password" type="password"><button>Next</button></form>`));
    res.end(page("home"));
  });
  await new Promise((r) => site.listen(0, "127.0.0.1", r));
  return site.address().port;
}

async function cdpEval(targetId, expr) {
  const list = await (await fetch(`http://127.0.0.1:${CDP}/json/list`)).json();
  const ws = new WebSocket(list.find((t) => t.id === targetId).webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  const r = await new Promise((res) => { ws.onmessage = (e) => res(JSON.parse(e.data)); ws.send(JSON.stringify({ id: 1, method: "Runtime.evaluate", params: { expression: expr, returnByValue: true } })); });
  ws.close();
  return r.result?.result?.value;
}

async function main() {
  // 1. A throwaway server.
  mkdirSync(join(T, "bin"), { recursive: true });
  mkdirSync(join(T, "data"));
  execFileSync("cp", [VW, join(T, "bin", "vaultwarden")]);
  writeFileSync(join(T, "vaultwarden.env"), `ROCKET_ADDRESS=127.0.0.1\nROCKET_PORT=${PORT}\nDATA_FOLDER=${T}/data\nWEB_VAULT_ENABLED=false\nSIGNUPS_ALLOWED=false\nINVITATIONS_ALLOWED=true\nORG_CREATION_USERS=owner@neovault.local\nLOG_LEVEL=error\n`);
  const tok = crypto.randomBytes(24).toString("base64url");
  spawnSync("security", ["add-generic-password", "-U", "-a", "ccenv", "-s", `ccenv.${PREFIX}ADMIN_TOKEN`, "-w"], { input: `${tok}\n${tok}\n` });
  const server = spawn("/bin/bash", [join(KIT, "scripts", "serve.sh")], { env, stdio: "ignore" });
  kids.push(server);
  for (let i = 0; i < 40; i++) { try { if ((await fetch(`http://127.0.0.1:${PORT}/alive`)).ok) break; } catch {} await sleep(250); }

  // 2. Hats, a fake estate, and setup.
  const root = join(T, "root");
  mkdirSync(join(root, "work", "deep"), { recursive: true });
  mkdirSync(join(root, "notes"), { recursive: true });
  const sitePort = await startSite();
  writeFileSync(join(T, "hats.json"), JSON.stringify({
    version: 1, owner: { name: "Owner", vaultEmail: "owner@neovault.local", emails: [] }, default: "me",
    hats: [
      { id: "me", name: "Me", folders: [], accounts: [], emailDomains: [], domains: [] },
      { id: "work", name: "Work", folders: ["work/"], accounts: [], emailDomains: ["work.test"], domains: [] },
    ],
  }));
  let r = nv(["init", "--hats", join(T, "hats.json"), "--root", root], root);
  ok(r.status === 0 && JSON.parse(r.stdout).ready, "init makes the owner, two folders, two robots");
  r = nv(["init"], root);
  ok(r.status === 0, "init is safe to run twice");

  // 3. Import an export file through the confirm page's API.
  const exportFile = join(T, "Passwords.csv");
  writeFileSync(exportFile, `Title,URL,Username,Password,Notes,OTPAuth\nWork site,http://127.0.0.1:${sitePort}/login,${USER},${PASS},,otpauth://totp/x?secret=${OTP_SECRET}\nPersonal,https://example.com/,me@example.com,personal-pass,,\nPersonal dup,https://example.com/login,me@example.com,personal-pass,,\nAPI key,https://api.example.org,token,${KEY},,\n`);
  const imp = spawn(BIN, ["import", "--file", exportFile], { cwd: root, env });
  kids.push(imp);
  const first = await new Promise((res) => imp.stdout.once("data", (d) => res(JSON.parse(String(d).split("\n")[0]))));
  const page = new URL(first.page);
  const planned = await (await fetch(`${page.origin}/api/plan?t=${page.searchParams.get("t")}`, { method: "POST", body: "{}" })).json();
  ok(planned.plan.byHat.work === 1 && planned.plan.byHat.me === 2 && planned.plan.merged === 1, "sorted by login email, duplicate merged (work 1, me 2)");
  const html = await (await fetch(first.page)).text();
  ok(!html.includes(PASS) && !JSON.stringify(planned).includes(PASS), "the confirm page never carries a password");
  const done = await (await fetch(`${page.origin}/api/import?t=${page.searchParams.get("t")}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json();
  ok(done.ok && done.added === 3 && done.shredded === 1, `import: ${done.message || done.error}`);
  ok(!existsSync(exportFile), "the export file was erased");
  const bad = await fetch(`${page.origin}/api/plan?t=wrong`, { method: "POST", body: "{}" }).catch(() => null);
  ok(!bad || bad.status === 403 || !bad.ok, "the page refuses a wrong token");

  // 4. Walls.
  const work = join(root, "work", "deep");
  r = nv(["has", "--hat", "work", "--origin", `http://127.0.0.1:${sitePort}`], work);
  ok(r.status === 0 && JSON.parse(r.stdout).has === true, "has: the work folder finds the work login");
  r = nv(["has", "--hat", "me", "--origin", "https://example.com"], work);
  ok(r.status === 3 && JSON.parse(r.stdout).refused === true, "has: the work folder is refused the me hat");
  r = nv(["has", "--hat", "work", "--origin", "https://example.com"], join(root, "notes"));
  ok(r.status === 3, "has: another folder is refused the work hat");
  r = nv(["has", "--origin", "https://example.com"], join(root, "notes"));
  ok(JSON.parse(r.stdout).has === true, "has: the hat defaults to the folder's own");

  // 5. The output guard.
  r = spawnSync("/bin/bash", ["-c", `"${BIN}" get "API key"`], { cwd: root, env, encoding: "utf8" });
  ok(r.status === 5 && !r.stdout.includes(KEY), "get: a bare call prints nothing secret");
  r = spawnSync("/bin/bash", ["-c", `v="$("${BIN}" get "API key")"; [ "$v" = ${KEY} ] && echo match`], { cwd: root, env, encoding: "utf8" });
  ok(r.stdout.trim() === "match", "get: inside $( ) hands the secret to the command" + (r.stdout.trim() === "match" ? "" : ` (${r.stderr.trim()})`));
  r = spawnSync("/bin/bash", ["-c", `"${BIN}" run --env K="API key" -- /bin/sh -c '[ "$K" = ${KEY} ] && echo match'`], { cwd: root, env, encoding: "utf8" });
  ok(r.stdout.trim() === "match", "run: puts the secret in the command's environment");
  r = nv(["list"], root);
  ok(r.status === 0 && !r.stdout.includes(KEY) && !r.stdout.includes("personal-pass"), "list: names only, no secrets");

  // 5b. Change the owner password; the vault still opens and imports still work.
  const NEWPW = `new-${crypto.randomBytes(9).toString("hex")}`;
  r = nv(["owner-password", "--change"], root, { NEOVAULT_TEST_ANSWER: NEWPW });
  ok(r.status === 0 && JSON.parse(r.stdout).changed === true, "owner-password --change sets a new master password");
  const kc = spawnSync("security", ["find-generic-password", "-s", `ccenv.${PREFIX}OWNER`, "-w"], { encoding: "utf8" }).stdout.trim();
  ok(kc === NEWPW, "the Keychain holds the new master password");
  r = nv(["sweep"], root);
  ok(r.status === 0, "the owner can still open the vault after the change");

  // 6. Fill a real Chrome tab, then the 2FA code.
  const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${CDP}`, `--user-data-dir=${join(T, "chrome")}`, "--no-first-run", "--use-mock-keychain", "about:blank"], { stdio: "ignore" });
  kids.push(chrome);
  for (let i = 0; i < 40; i++) { try { if ((await fetch(`http://127.0.0.1:${CDP}/json/version`)).ok) break; } catch {} await sleep(250); }
  const tab = await (await fetch(`http://127.0.0.1:${CDP}/json/new?http://127.0.0.1:${sitePort}/login`, { method: "PUT" })).json();
  await sleep(800);
  r = nv(["fill", "--hat", "work", "--cdp", `http://127.0.0.1:${CDP}`, "--target", tab.id, "--submit"], work);
  const filled = JSON.parse(r.stdout);
  ok(r.status === 0 && filled.filled && filled.fields.join() === "username,password", `fill: ${r.stdout.trim()}`);
  ok(!r.stdout.includes(PASS) && !r.stderr.includes(PASS), "fill: the password is not in its output");
  await sleep(800);
  ok((await cdpEval(tab.id, "location.pathname")) === "/otp", "fill --submit signed in and reached the 2FA page");
  r = nv(["fill", "--hat", "work", "--cdp", `http://127.0.0.1:${CDP}`, "--target", tab.id, "--otp", "--submit"], work);
  ok(JSON.parse(r.stdout).fields.join() === "otp", `fill --otp: ${r.stdout.trim()}`);
  await sleep(800);
  ok((await cdpEval(tab.id, "document.body.innerText")) === "Welcome", "the 2FA code was right: Welcome");
  const other = await (await fetch(`http://127.0.0.1:${CDP}/json/new?http://127.0.0.1:${sitePort}/other`, { method: "PUT" })).json();
  await sleep(800);
  r = nv(["fill", "--hat", "work", "--cdp", `http://127.0.0.1:${CDP}`, "--target", other.id], work);
  ok(r.status === 1 && JSON.parse(r.stdout).filled === false && (await cdpEval(other.id, "document.querySelector('input').value.length")) === 0, "fill: a password page for another account is left empty, never guessed");
  r = nv(["fill", "--hat", "me", "--cdp", `http://127.0.0.1:${CDP}`, "--target", tab.id], work);
  ok(r.status === 3, "fill: the work folder is refused the me hat");
  const log = spawnSync("grep", ["-rl", PASS, T], { encoding: "utf8" }).stdout.trim();
  ok(!log.split("\n").some((f) => /\.log$|\.json$|\.env$/.test(f)), "the password is in no log, config or settings file");
}

main().catch((e) => { console.log("FAIL", e.message); failed++; }).finally(() => {
  site?.close();
  cleanup();
  console.log(failed ? `${failed} failed` : "all passed");
  process.exit(failed ? 1 : 0);
});
