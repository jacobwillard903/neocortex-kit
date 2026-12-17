// Human-like input for the tab: a curved mouse path to a random point inside the target, a short
// press, uneven typing and uneven wheel scrolling.
// Every event goes into the tab over Chrome's remote control (page.mouse, page.keyboard,
// page.mouse.wheel). Never the computer's own cursor or keyboard, and never Chrome to the front.
import ghost from "ghost-cursor";

const { path: ghostPath } = ghost;
const sleep = (ms) => new Promise((r) => setTimeout(r, Math.max(0, ms)));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const rand = (lo, hi) => lo + Math.random() * (hi - lo);
// Roughly bell-shaped in -1..1.
const bell = () => (Math.random() + Math.random() + Math.random() - 1.5) / 1.5;

// Where the in-page mouse was left, per tab.
const last = new WeakMap();

/** The limits a click keeps to (ms). A full click stays well under one second. */
export const LIMITS = { moveMax: 620, settle: [20, 60], hold: [50, 120], frame: 16 };

/** A random point inside a box: near the middle, never the dead centre, never the edge. */
export function pointIn(box) {
  const pick = (start, size) => {
    if (size < 4) return start + size / 2;
    let f = clamp(0.5 + bell() * 0.3, 0.15, 0.85);
    if (Math.abs(f - 0.5) * size < 1) f = 0.5 + (Math.random() < 0.5 ? -1 : 1) * Math.min(0.3, 2 / size);
    return start + f * size;
  };
  return { x: pick(box.x, box.width), y: pick(box.y, box.height) };
}

/** Fitts's law: time to reach a target of width w at distance d (ms), with a little noise. */
export function moveTime(d, w) {
  const t = 70 + 85 * Math.log2(d / Math.max(w, 4) + 1);
  return clamp(t * rand(0.85, 1.15), 60, LIMITS.moveMax);
}

// Arc-length table so the points can be re-spaced in time.
function arcTable(pts) {
  const acc = [0];
  for (let i = 1; i < pts.length; i++) acc.push(acc[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
  return acc;
}
function atLength(pts, acc, s) {
  let i = 1;
  while (i < acc.length - 1 && acc[i] < s) i++;
  const span = acc[i] - acc[i - 1] || 1;
  const k = clamp((s - acc[i - 1]) / span, 0, 1);
  return { x: pts[i - 1].x + (pts[i].x - pts[i - 1].x) * k, y: pts[i - 1].y + (pts[i].y - pts[i - 1].y) * k };
}
// Minimum-jerk speed: slow start, fast middle, slow end.
const ease = (t) => t * t * t * (10 - 15 * t + 6 * t * t);

/**
 * The mouse steps from one point to another: a Bezier curve (ghost-cursor's path), re-spaced in
 * time so the speed rises and falls, one step per screen frame. Long moves overshoot a little and
 * come back. Returns [{ x, y, wait }] where wait is the pause before that step (ms).
 */
export function plan(from, to, size = 30) {
  const d = Math.hypot(to.x - from.x, to.y - from.y);
  if (d < 2) return [{ x: to.x, y: to.y, wait: 0 }];
  const total = moveTime(d, size);
  const legs = [];
  if (d > 420 && Math.random() < 0.7) {
    // Past the target along the line, a little to the side, then a short correction.
    const ux = (to.x - from.x) / d, uy = (to.y - from.y) / d, over = rand(6, 16), side = rand(-6, 6);
    const o = { x: to.x + ux * over - uy * side, y: to.y + uy * over + ux * side };
    legs.push({ a: from, b: o, ms: total * 0.82, w: size * 2 });
    legs.push({ a: o, b: to, ms: total * 0.18, w: size });
  } else legs.push({ a: from, b: to, ms: total, w: size });
  const out = [];
  for (const leg of legs) {
    const raw = ghostPath(leg.a, { x: leg.b.x, y: leg.b.y, width: leg.w, height: leg.w }, { spreadOverride: clamp(Math.hypot(leg.b.x - leg.a.x, leg.b.y - leg.a.y) * 0.12, 2, 60) });
    const pts = [leg.a, ...raw.map((p) => ({ x: p.x, y: p.y })), leg.b];
    const acc = arcTable(pts);
    const n = clamp(Math.round(leg.ms / LIMITS.frame), 4, 40);
    for (let i = 1; i <= n; i++) {
      const p = i === n ? leg.b : atLength(pts, acc, acc[acc.length - 1] * ease(i / n));
      out.push({ x: p.x, y: p.y, wait: (leg.ms / n) * rand(0.75, 1.25) });
    }
  }
  return out;
}

async function viewport(page) {
  const v = page.viewportSize();
  if (v) return v;
  try { return await page.evaluate(() => ({ width: innerWidth, height: innerHeight })); } catch { return { width: 1280, height: 800 }; }
}

/** Where the in-page mouse is now. A tab never moved yet starts at a random spot in its lower half. */
export async function mouseAt(page) {
  if (last.has(page)) return last.get(page);
  const v = await viewport(page);
  const p = { x: rand(0.25, 0.75) * v.width, y: rand(0.45, 0.85) * v.height };
  last.set(page, p);
  return p;
}

/**
 * Move the in-page mouse along a curved path to a point, on the plan's schedule. Each step's own
 * time counts toward its wait, and a step that is already late is skipped (never the last one): a
 * mouse move into a headless Chrome 158 takes about 50 ms, which made a planned 0.4 s move take
 * over a second (measured 2026-12-03).
 */
export async function moveTo(page, to, size = 30) {
  const from = await mouseAt(page);
  const steps = plan(from, to, size);
  const start = Date.now();
  let due = 0;
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i];
    due += s.wait;
    const ahead = due - (Date.now() - start);
    if (ahead < -s.wait && i < steps.length - 1) continue; // behind by more than a step: skip this point
    if (ahead > 0) await sleep(ahead);
    await page.mouse.move(s.x, s.y);
    last.set(page, { x: s.x, y: s.y });
  }
}

/** Move to a point inside the box, a short pause, press, hold, release. Returns the point clicked. */
export async function clickBox(page, box, { button = "left", double = false } = {}) {
  const to = pointIn(box);
  await moveTo(page, to, Math.min(box.width, box.height));
  await sleep(rand(...LIMITS.settle));
  for (let n = 1; n <= (double ? 2 : 1); n++) {
    if (n === 2) await sleep(rand(70, 130));
    await page.mouse.down({ button, clickCount: n });
    await sleep(rand(...LIMITS.hold));
    await page.mouse.up({ button, clickCount: n });
  }
  return to;
}

/** A click at a point found by position (the sign-in hook), as if aiming at a small button there. */
export async function clickAt(page, at, size = { width: 60, height: 24 }) {
  const w = at.width || size.width, h = at.height || size.height;
  return clickBox(page, { x: at.x - w / 2, y: at.y - h / 2, width: w, height: h });
}

/** Wheel the page by about dy pixels in uneven steps with uneven gaps. */
export async function scrollBy(page, dy, { maxSteps = 30 } = {}) {
  let left = dy;
  for (let i = 0; i < maxSteps && Math.abs(left) > 4; i++) {
    const step = Math.sign(left) * Math.min(Math.abs(left), rand(60, 150));
    await page.mouse.wheel(rand(-2, 2), step);
    left -= step;
    await sleep(rand(25, 90) + (Math.random() < 0.1 ? rand(80, 200) : 0));
  }
}

// The part of a box inside the tab's view (null when none of it is).
export function visiblePart(b, v) {
  const x = Math.max(b.x, 0), y = Math.max(b.y, 0);
  const w = Math.min(b.x + b.width, v.width) - x, h = Math.min(b.y + b.height, v.height) - y;
  return w > 0 && h > 0 ? { x, y, width: w, height: h } : null;
}
// Enough of it shows to aim at.
const inView = (b, v) => { const p = visiblePart(b, v); return !!p && p.width >= Math.min(b.width, 10) && p.height >= Math.min(b.height, 10); };

// Is the element itself what a click at this spot hits (fx, fy are the fraction across its box)?
const HIT = (el, f) => {
  const r = el.getBoundingClientRect();
  const x = r.left + f.fx * r.width, y = r.top + f.fy * r.height;
  const root = el.getRootNode();
  const hit = (root && root.elementFromPoint ? root : document).elementFromPoint(x, y);
  return !!hit && (hit === el || el.contains(hit) || (el.labels && [...el.labels].some((l) => l.contains(hit))));
};

/**
 * Bring a locator's element into view with the wheel (uneven steps), falling back to Chrome's own
 * scroll when the wheel does not reach it (an inner scroll box under another part of the page).
 * Returns its box in the tab's coordinates.
 */
export async function reveal(page, loc, timeout = 10000) {
  await loc.waitFor({ state: "visible", timeout });
  let b = await loc.boundingBox({ timeout });
  if (!b) throw new Error("the element has no size on the page");
  const v = await viewport(page);
  for (let tries = 0; tries < 3 && !inView(b, v); tries++) {
    const dy = b.y < 0 ? b.y - v.height * rand(0.2, 0.35) : b.y + b.height - v.height + v.height * rand(0.2, 0.35);
    if (Math.abs(dy) > 4000) break;
    const before = b.y;
    await scrollBy(page, dy);
    await sleep(rand(80, 160));
    b = (await loc.boundingBox({ timeout })) || b;
    if (Math.abs(b.y - before) < 2) break; // the wheel moved nothing here
  }
  if (!inView(b, v)) {
    await loc.scrollIntoViewIfNeeded({ timeout });
    b = (await loc.boundingBox({ timeout })) || b;
  }
  // Wait for it to stop moving (an opening menu, a sliding panel).
  for (let i = 0; i < 6; i++) {
    await sleep(40);
    const c = await loc.boundingBox({ timeout });
    if (c && Math.abs(c.x - b.x) < 1 && Math.abs(c.y - b.y) < 1 && Math.abs(c.width - b.width) < 1) return c;
    if (c) b = c;
  }
  return b;
}

/**
 * Click a locator like a person: into view, a curved move to a random point inside it that the
 * element itself receives, press, hold, release. When no point of it can be hit (covered by
 * something else), the locator's own click runs, which waits and reports the cover as an error.
 */
export async function clickLocator(page, loc, { double = false, timeout = 10000 } = {}) {
  const box = await reveal(page, loc, timeout);
  const aim = visiblePart(box, await viewport(page)) || box;
  for (let i = 0; i < 4; i++) {
    const to = pointIn(aim);
    const f = { fx: (to.x - box.x) / box.width, fy: (to.y - box.y) / box.height };
    let ok = false;
    try { ok = await loc.evaluate(HIT, f, { timeout: 2000 }); } catch {}
    if (!ok) continue;
    const at = { x: box.x + f.fx * box.width, y: box.y + f.fy * box.height };
    await moveTo(page, at, Math.min(aim.width, aim.height));
    await sleep(rand(...LIMITS.settle));
    for (let n = 1; n <= (double ? 2 : 1); n++) {
      if (n === 2) await sleep(rand(70, 130));
      await page.mouse.down({ clickCount: n });
      await sleep(rand(...LIMITS.hold));
      await page.mouse.up({ clickCount: n });
    }
    return { at, human: true };
  }
  if (double) await loc.dblclick({ timeout }); else await loc.click({ timeout });
  return { human: false };
}

/** The gap before each key (ms): uneven, quicker for long text, now and then a short pause. */
export function keyGaps(text) {
  const n = [...text].length;
  const mean = clamp(9000 / Math.max(n, 1), 22, 85);
  const pauseChance = n > 120 ? 0.015 : 0.05;
  return [...text].map((ch, i) => {
    let g = mean * Math.exp(bell() * 0.45);
    if (i && /[\s.,;:!?]/.test([...text][i - 1]) && Math.random() < 0.35) g += rand(40, 140);
    if (i && Math.random() < pauseChance) g += rand(180, 420);
    return clamp(g, 12, 700);
  });
}

/** Longer than this is pasted in one go, the way a person pastes a long text. */
export const PASTE_OVER = 800;

/** Type text one key at a time into whatever has focus in the tab. Exactly the text, no typos. */
export async function typeKeys(page, text) {
  const s = String(text);
  if ([...s].length > PASTE_OVER) { await page.keyboard.insertText(s); return; }
  const gaps = keyGaps(s);
  let i = 0;
  for (const ch of s) {
    // The gap runs key-down to key-down, so the key's hold is part of it.
    const gap = gaps[i++], hold = Math.min(rand(25, 70), gap * 0.6);
    await sleep(gap - hold);
    if (ch === "\n") await page.keyboard.press("Enter", { delay: hold });
    else await page.keyboard.type(ch, { delay: hold });
  }
}

/** A key press with a person's short hold. */
export async function pressKey(page, key) {
  await page.keyboard.press(key, { delay: rand(35, 95) });
}

/**
 * Type into a field like a person: click it, clear what is there, type one key at a time. The
 * field must end with exactly the text: if the page changed it on the way (a key handler, an
 * autocomplete), the field is set to the exact text as a last step.
 */
export async function typeInto(page, loc, text, { timeout = 10000 } = {}) {
  const s = String(text);
  await clickLocator(page, loc, { timeout });
  const kind = await loc.evaluate((el) => (el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement ? "value" : el.isContentEditable ? "editable" : "other"), null, { timeout: 3000 }).catch(() => "other");
  const read = () => loc.evaluate((el) => ("value" in el && typeof el.value === "string" ? el.value : el.innerText), null, { timeout: 3000 }).catch(() => null);
  const now = await read();
  if (now) {
    await sleep(rand(60, 140));
    await pressKey(page, "ControlOrMeta+A");
    await sleep(rand(40, 110));
    await pressKey(page, "Backspace");
  }
  await typeKeys(page, s);
  if (kind === "value" && (await read()) !== s) {
    await loc.fill(s, { timeout });
    return { exact: (await read()) === s, fixed: true };
  }
  return { exact: kind === "value" ? true : null, fixed: false };
}
