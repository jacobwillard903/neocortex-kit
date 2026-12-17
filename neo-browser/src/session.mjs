// One agent session's view of the agent Chrome: its own tabs in the one window. Every hat works in the
// one agent Chrome's one profile (each as its own accounts); other sessions share that Chrome but never
// see or touch these tabs. An agent keeps one tab and it closes when the agent is done.
import { join } from "node:path";
import { chromium } from "patchright-core";
import { loadConfig } from "./config.mjs";
import { resolveHat } from "./walls.mjs";
import { ensureAgentChrome, openTab } from "./chrome.mjs";
import { signIn, probe, isLoginPage, isPasskeyStep, PASSKEY_REASON } from "./login.mjs";
import { record, forget, keepForPerson } from "./tidy.mjs";
import { guardWebAuthn, unguardWebAuthn, webAuthnGuarded, declineSigninOffers } from "./quiet.mjs";
import { googleUrlFor } from "./google.mjs";
import { frontApp } from "./front.mjs";
import { connectCdp } from "./cdp.mjs";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const hostOf = (u) => { try { return new URL(u).hostname; } catch { return ""; } };

const SNAPSHOT_MAX = 30000;
const TEXT_MAX = 30000;

/** Strip anything a failed action could echo back (field values, call logs). */
export function cleanError(e) {
  let m = String((e && e.message) || e || "error").split("\nCall log:")[0].split("\n")[0];
  m = m.replace(/\bvalue[=:]\s*("[^"]*"|'[^']*'|\S+)/gi, "value=(hidden)");
  return m.slice(0, 300);
}

// Whatever is typed in a password-like box, in every frame, so the page outline
// and the page words can be scrubbed of it however the page lays the box out.
async function secretValues(page) {
  const found = new Set();
  for (const f of page.frames()) {
    try {
      const v = await f.evaluate(() => [...document.querySelectorAll("input")]
        .filter((el) => el.type === "password" || /pass|otp|one-time|secret|cvv|cvc|\bpin\b/i.test([el.name, el.id, el.autocomplete, el.placeholder, el.getAttribute("aria-label")].join(" ")))
        .map((el) => el.value).filter((x) => x && x.length >= 3));
      for (const x of v) found.add(x);
    } catch {}
  }
  return [...found].sort((a, b) => b.length - a.length);
}
const scrub = (s, secrets) => secrets.reduce((acc, x) => acc.split(x).join("(hidden)"), s);

export class Session {
  constructor() {
    this.hat = null;
    this.port = null;
    this.browser = null;
    this.tabs = new Map(); // id -> { page, targetId }
    this.current = null;
    this.next = 1;
    this.autoTried = new Map(); // tab id -> { url, at }
    this.folder = null;
  }

  async connect(req = {}) {
    const cfg = loadConfig();
    const { hat, folder, wallHat } = resolveHat(cfg, { hat: req.hat, folder: req.folder, locked: this.hat });
    this.cfg = cfg;
    this.hat = hat;
    this.folder = folder;
    // The vault checks the walls by working folder too: when the hat came from the
    // files this session edited, ask it from inside that hat's folder.
    const wall = cfg.walls.find((w) => w.hat === hat);
    this.vaultCwd = wallHat === hat || !wall ? folder : join(cfg.home, wall.path);
  }

  /**
   * The driver's connection to the agent Chrome, starting Chrome when it is not running (hidden, no
   * window). Follows a Chrome that quit (idle) and started again.
   */
  async attach() {
    const { port, pid } = await ensureAgentChrome(this.cfg);
    if (this.browser && this.browser.isConnected() && this.port === port && this.pid === pid) return;
    const browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`, { timeout: 15000 });
    // The agent Chrome quit (idle, or a person's neo-browser stop): forget it; the next call starts it
    // again. Only for this Chrome: a late event must not drop a newer one.
    browser.on("disconnected", () => {
      if (this.browser !== browser) return;
      this.browser = null; this.tabs.clear(); this.current = null;
    });
    this.browser = browser;
    this.port = port;
    this.pid = pid;
  }

  context() {
    return this.browser.contexts()[0];
  }

  async targetOf(page) {
    if (page.__neoTarget) return page.__neoTarget;
    const s = await page.context().newCDPSession(page);
    try { page.__neoTarget = (await s.send("Target.getTargetInfo")).targetInfo.targetId; } finally { s.detach().catch(() => {}); }
    return page.__neoTarget;
  }

  async pageForTarget(targetId) {
    for (let i = 0; i < 80; i++) {
      for (const p of this.context().pages()) {
        try { if ((await this.targetOf(p)) === targetId) return p; } catch {}
      }
      await sleep(100);
    }
    throw new Error("Chrome opened the tab but it never showed up");
  }

  async adopt(page) {
    // Before the tab loads anything: a passkey request answers to a made-up key, never the Mac's
    // passkey sheet, which would bring Chrome to the front (quiet.mjs).
    await guardWebAuthn(page);
    const id = `t${this.next++}`;
    this.tabs.set(id, { page });
    page.on("close", () => { forget(page.__neoTarget); this.tabs.delete(id); if (this.current === id) this.current = [...this.tabs.keys()].pop() || null; });
    this.current = id;
    // Recorded as this session's tab before anything else can sweep the hat (tidy.mjs).
    record(await this.targetOf(page).catch(() => null), this.hat, this.port);
    return id;
  }

  /** The session is done: close its tabs, except the ones handed to a person (keep). */
  async closeAll() {
    for (const { page } of [...this.tabs.values()]) if (!page.__neoKept) await page.close().catch(() => {});
  }

  /**
   * A person needs this tab (a sign-in, a captcha, a code typed by hand): it stays open after this
   * session ends, no sweep closes it, and its hat's Chrome stays open while it is open. This
   * session may still use it.
   */
  keep(id) {
    const { id: key, page } = this.tab(id);
    page.__neoKept = true;
    keepForPerson(page.__neoTarget, this.hat, this.port);
    // Nothing is shown or raised (the person, 2026-12-04): the person opens it from the agent Chrome's Dock
    // icon, where it is a tab in the one window.
    this.watchKept();
    return key;
  }

  /** Is the person looking at this tab right now (the agent Chrome in front, this tab shown and focused)? */
  async personAt(page) {
    const f = frontApp();
    if (!f || !this.pid || f.pid !== this.pid) return false;
    return Promise.race([page.evaluate(() => document.hasFocus()).catch(() => false), sleep(800).then(() => false)]);
  }

  /**
   * A kept tab is for a person, whose own passkey must work in it: its passkey guard lifts once they
   * are at that tab (personAt). Never before: a guard lifted while they type in another app would let
   * the page open the Mac's passkey sheet over it. Checked every 2 seconds while kept tabs are guarded.
   * After this session ends Chrome drops the guard by itself (it lives on this session's connection).
   */
  watchKept() {
    if (this.keptWatch) return;
    this.keptWatch = setInterval(async () => {
      if (this.keptBusy) return;
      this.keptBusy = true;
      try {
        const kept = [...this.tabs.values()].map((t) => t.page).filter((p) => p.__neoKept && !p.isClosed());
        if (!kept.length) { clearInterval(this.keptWatch); this.keptWatch = null; return; }
        for (const p of kept) if (webAuthnGuarded(p) && (await this.personAt(p))) await unguardWebAuthn(p);
      } finally { this.keptBusy = false; }
    }, 2000);
    this.keptWatch.unref();
  }

  /**
   * Before an agent acts on a tab: its passkey guard is on, unless the tab is kept and the person is at
   * it right now (then the page is theirs too, and their own passkey must work).
   */
  async ensureGuard(page) {
    if (webAuthnGuarded(page)) return;
    if (page.__neoKept && (await this.personAt(page))) return;
    await guardWebAuthn(page);
  }

  /**
   * After a Google sign-in Chrome offers to sign the profile in to Chrome (a dialog of its own). No one
   * wants that in an agent profile: answer it "no" by script, never with the mouse or keys (quiet.mjs).
   * Watches this tab's profile for up to waitMs. Returns what it answered.
   */
  async declineOffers(page, waitMs = 6000) {
    let ctx = null;
    try {
      const s = await page.context().newCDPSession(page);
      try { ctx = (await s.send("Target.getTargetInfo")).targetInfo.browserContextId; } finally { s.detach().catch(() => {}); }
    } catch {}
    if (!ctx) return [];
    const done = [];
    const cdp = await connectCdp(this.port).catch(() => null);
    if (!cdp) return [];
    try {
      const end = Date.now() + waitMs;
      do {
        done.push(...(await declineSigninOffers(cdp, { ctx }).catch(() => [])));
        if (done.length) break;
        await sleep(1000);
      } while (Date.now() < end);
    } finally { cdp.close(); }
    return done;
  }

  /**
   * A new background tab in the agent Chrome's one window (chrome.mjs openTab): never a window of its
   * own, never the front. The agent Chrome runs with the awake flag, so a tab that is not the shown
   * one keeps working, and its screenshots work while the app is hidden (measured 2026-12-07).
   */
  async newTab() {
    if (!this.cfg) await this.connect({});
    const made = await openTab(this.cfg);
    await this.attach();
    const page = await this.pageForTarget(made.targetId);
    page.__neoTarget = made.targetId;
    return this.adopt(page);
  }

  tab(id) {
    const key = id || this.current;
    const t = key && this.tabs.get(key);
    if (!t || t.page.isClosed()) throw new Error(id ? `no tab ${id} in this session` : "this session has no open tab; call browser_open first");
    this.current = key;
    record(t.page.__neoTarget, this.hat, this.port, { person: !!t.page.__neoKept }); // used now, so the idle sweep leaves it
    return { id: key, page: t.page };
  }

  async goto(page, url) {
    // A page restored from Chrome's back-forward cache fires no load event: wait for the commit only
    // (the load wait below covers the rest), or back and forward hang for 30 seconds.
    if (url === "back") await page.goBack({ timeout: 15000, waitUntil: "commit" }).catch(() => {});
    else if (url === "forward") await page.goForward({ timeout: 15000, waitUntil: "commit" }).catch(() => {});
    else if (url === "reload") await page.reload({ timeout: 30000, waitUntil: "domcontentloaded" });
    else {
      // A Google page opens as this hat's own Google account (google.mjs); another hat's is refused.
      const u = googleUrlFor(this.cfg, this.hat, /^[a-z]+:/i.test(url) ? url : `https://${url}`).url;
      await page.goto(u, { waitUntil: "domcontentloaded", timeout: 45000 });
    }
    await Promise.race([page.waitForLoadState("load").catch(() => {}), sleep(4000)]);
  }

  /** After any step that can change the page: sign in by itself when it lands on a login page. */
  async afterStep(id, page) {
    // Let a click or Enter start its page change before looking.
    await sleep(800);
    await Promise.race([page.waitForLoadState("domcontentloaded").catch(() => {}), sleep(4000)]);
    await sleep(700);
    const p = await probe(page);
    // A passkey step: the tool never takes it, and says why the page waits.
    if (isPasskeyStep(p)) return { filled: false, needs: "person", reason: PASSKEY_REASON };
    if (!isLoginPage(p)) return null;
    const last = this.autoTried.get(id);
    const key = (u) => { try { const x = new URL(u); return x.origin + x.pathname; } catch { return u; } };
    if (last && key(last.url) === key(p.url) && Date.now() - last.at < 60000) return { filled: false, reason: "sign-in page again; already tried here a moment ago, so not trying again. Call browser_login to retry" };
    this.autoTried.set(id, { url: p.url, at: Date.now() });
    return this.login(page, {});
  }

  async login(page, { otp = false, force = false } = {}) {
    await this.ensureGuard(page);
    const before = page.url();
    const r = await signIn({ cfg: this.cfg, hat: this.hat, port: this.port, page, cwd: this.vaultCwd || this.folder || process.cwd(), otp, force, codeWaitMs: 45000 });
    // A Google sign-in that went through: Chrome may offer "sign in to Chrome?" next. Answer it no.
    if (r && r.filled && [before, page.url()].some((u) => /(^|\.)google\.com$/i.test(hostOf(u)))) {
      const offers = await this.declineOffers(page).catch(() => []);
      if (offers.length) r.chromeOffers = offers.map((o) => `Chrome's own sign-in offer answered: ${o.how}`);
    }
    return r;
  }

  async status(id, page, extra = {}) {
    const title = await page.title().catch(() => "");
    return { tab: id, hat: this.hat, url: page.url(), title, ...extra };
  }

  /** The page as an outline with [ref=...] handles. Password values never appear. */
  async snapshot(page) {
    const secrets = await secretValues(page);
    let s = await page.ariaSnapshot({ mode: "ai", timeout: 15000 });
    const lines = s.split("\n");
    for (let i = 0; i < lines.length; i++) {
      const head = lines[i].match(/^(\s*)- textbox\b(.*)$/);
      if (!head) continue;
      // The value sits on the same line ("- textbox "x" [ref=a]: value") or, when the
      // box has a placeholder, on a deeper "- text: value" line under it.
      const same = lines[i].match(/^(\s*- textbox\b(?:\s+"(?:[^"\\]|\\.)*")?(?:\s+\[[^\]]*\])*): (.+)$/);
      const kids = [];
      for (let j = i + 1; j < lines.length && lines[j].search(/\S/) > head[1].length; j++) if (/^\s*- text: /.test(lines[j])) kids.push(j);
      if (!same && !kids.length) continue;
      const ref = lines[i].match(/\[ref=([a-z0-9]+)\]/)?.[1];
      let secret = /pass|pin\b|secret|code|otp|cvv|cvc/i.test(head[2]);
      if (!secret && ref) {
        try { secret = await page.getByRef(ref).evaluate((el) => el instanceof HTMLInputElement && el.type === "password", null, { timeout: 2000 }); } catch { secret = true; }
      }
      if (!secret) continue;
      if (same) lines[i] = `${same[1]}: (filled, hidden)`;
      for (const j of kids) lines[j] = lines[j].replace(/- text: .*$/, "- text: (filled, hidden)");
    }
    s = scrub(lines.join("\n"), secrets);
    if (s.length > SNAPSHOT_MAX) s = s.slice(0, SNAPSHOT_MAX) + `\n... (cut at ${SNAPSHOT_MAX} characters; use browser_text for the words on the page)`;
    return s;
  }

  async text(page) {
    const secrets = await secretValues(page);
    let t = await page.evaluate(() => (document.body ? document.body.innerText : ""));
    t = scrub(t, secrets).replace(/\n{3,}/g, "\n\n");
    return t.length > TEXT_MAX ? t.slice(0, TEXT_MAX) + `\n... (cut at ${TEXT_MAX} characters)` : t;
  }

  async isPassword(loc) {
    try { return await loc.evaluate((el) => el instanceof HTMLInputElement && el.type === "password", null, { timeout: 3000 }); } catch { return false; }
  }
}
