// Human input without a browser: path shape, timing bounds, exact typed text.
//   node --test test/human.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { pointIn, plan, moveTime, clickBox, clickAt, typeKeys, keyGaps, scrollBy, visiblePart, LIMITS, PASTE_OVER } from "../src/human.mjs";

// A stand-in tab that records what reaches it, with the time.
function fakePage() {
  const ev = [];
  const t0 = Date.now();
  const at = () => Date.now() - t0;
  return {
    ev,
    viewportSize: () => ({ width: 1280, height: 800 }),
    mouse: {
      move: async (x, y) => ev.push({ k: "move", x, y, t: at() }),
      down: async (o) => ev.push({ k: "down", ...o, t: at() }),
      up: async (o) => ev.push({ k: "up", ...o, t: at() }),
      wheel: async (dx, dy) => ev.push({ k: "wheel", dx, dy, t: at() }),
    },
    keyboard: {
      type: async (s) => ev.push({ k: "type", s, t: at() }),
      press: async (key) => ev.push({ k: "press", key, t: at() }),
      insertText: async (s) => ev.push({ k: "insert", s, t: at() }),
    },
  };
}

// Distance from a point to the straight line a-b.
const offLine = (p, a, b) => Math.abs((b.y - a.y) * p.x - (b.x - a.x) * p.y + b.x * a.y - b.y * a.x) / Math.hypot(b.x - a.x, b.y - a.y);

test("a point inside the box: inside, near the middle, never the dead centre", () => {
  const box = { x: 100, y: 200, width: 120, height: 32 };
  const seen = new Set();
  for (let i = 0; i < 2000; i++) {
    const p = pointIn(box);
    assert.ok(p.x >= box.x + box.width * 0.15 - 1e-9 && p.x <= box.x + box.width * 0.85 + 1e-9, `x ${p.x}`);
    assert.ok(p.y >= box.y + box.height * 0.15 - 1e-9 && p.y <= box.y + box.height * 0.85 + 1e-9, `y ${p.y}`);
    assert.ok(!(Math.abs(p.x - 160) < 1 && Math.abs(p.y - 216) < 1), "dead centre");
    seen.add(`${Math.round(p.x)},${Math.round(p.y)}`);
  }
  assert.ok(seen.size > 200, "points spread out");
});

test("the path starts near the mouse, ends exactly on the target, and bends", () => {
  const from = { x: 50, y: 700 }, to = { x: 900, y: 120 };
  let bent = 0;
  for (let i = 0; i < 50; i++) {
    const steps = plan(from, to, 30);
    assert.ok(steps.length >= 4 && steps.length <= 80, `steps ${steps.length}`);
    const end = steps[steps.length - 1];
    assert.equal(end.x, to.x);
    assert.equal(end.y, to.y);
    assert.ok(Math.hypot(steps[0].x - from.x, steps[0].y - from.y) < 260, "first step is a short way out");
    const far = Math.max(...steps.map((s) => offLine(s, from, to)));
    if (far > 3) bent++;
    for (const s of steps) assert.ok(s.x > -200 && s.x < 1500 && s.y > -200 && s.y < 1000, "stays near the screen");
  }
  assert.ok(bent >= 45, `curved paths ${bent}/50`);
});

test("speed rises and falls (slow start, slow end)", () => {
  const steps = plan({ x: 0, y: 0 }, { x: 300, y: 0 }, 40);
  const d = steps.map((s, i) => (i ? Math.hypot(s.x - steps[i - 1].x, s.y - steps[i - 1].y) : 0)).slice(1);
  const mid = Math.max(...d.slice(Math.floor(d.length / 3), Math.ceil((2 * d.length) / 3)));
  assert.ok(d[0] < mid && d[d.length - 1] < mid, "first and last steps are the slowest part");
});

test("move time follows Fitts's law and stays in bounds", () => {
  for (let i = 0; i < 200; i++) {
    const near = moveTime(50, 100), far = moveTime(1400, 10);
    assert.ok(near >= 60 && near <= LIMITS.moveMax && far >= 60 && far <= LIMITS.moveMax);
  }
  const avg = (d, w) => Array.from({ length: 400 }, () => moveTime(d, w)).reduce((a, b) => a + b) / 400;
  assert.ok(avg(800, 12) > avg(80, 120) + 150, "far and small takes longer than near and big");
});

test("a full click is well under one second, with a press hold", async () => {
  let worst = 0;
  for (let i = 0; i < 12; i++) {
    const page = fakePage();
    const t = Date.now();
    const p = await clickBox(page, { x: 1100, y: 40, width: 16, height: 16 }); // a small far target
    worst = Math.max(worst, Date.now() - t);
    const moves = page.ev.filter((e) => e.k === "move");
    const down = page.ev.find((e) => e.k === "down"), up = page.ev.find((e) => e.k === "up");
    assert.ok(moves.length >= 4, "several mouse moves before the press");
    assert.deepEqual({ x: moves.at(-1).x, y: moves.at(-1).y }, p, "pressed where the mouse ended");
    assert.ok(up.t - down.t >= LIMITS.hold[0] - 5, `hold ${up.t - down.t}`);
    assert.ok(p.x >= 1100 && p.x <= 1116 && p.y >= 40 && p.y <= 56, "inside the target");
  }
  assert.ok(worst < 950, `slowest click ${worst} ms`);
});

test("a double click sends two presses, the second with clickCount 2", async () => {
  const page = fakePage();
  await clickBox(page, { x: 10, y: 10, width: 40, height: 20 }, { double: true });
  assert.deepEqual(page.ev.filter((e) => e.k === "down").map((e) => e.clickCount), [1, 2]);
});

test("a click by position (the sign-in button) lands inside the button's box", async () => {
  const page = fakePage();
  const p = await clickAt(page, { x: 400, y: 300, width: 90, height: 36 });
  assert.ok(p.x > 355 && p.x < 445 && p.y > 282 && p.y < 318);
  assert.ok(!(p.x === 400 && p.y === 300));
});

test("typing sends exactly the text, one key at a time, with uneven gaps", async () => {
  const text = "Hello, world! 123 émoji-free\ttab";
  const page = fakePage();
  await typeKeys(page, text);
  const keys = page.ev.filter((e) => e.k === "type");
  assert.equal(keys.map((e) => e.s).join(""), text);
  assert.equal(keys.length, [...text].length);
  const gaps = keys.slice(1).map((e, i) => e.t - keys[i].t);
  assert.ok(new Set(gaps.map((g) => Math.round(g / 5))).size > 4, "gaps are uneven");
});

test("a new line in the text is an Enter key", async () => {
  const page = fakePage();
  await typeKeys(page, "a\nb");
  assert.deepEqual(page.ev.map((e) => e.k + ":" + (e.s || e.key)), ["type:a", "press:Enter", "type:b"]);
});

test("key gaps: bounded, a short field types in a few seconds at most", () => {
  for (let i = 0; i < 100; i++) {
    const g = keyGaps("search for invoices");
    for (const x of g) assert.ok(x >= 12 && x <= 700);
    assert.ok(g.reduce((a, b) => a + b) < 6000);
  }
  const long = keyGaps("x".repeat(700));
  assert.ok(long.reduce((a, b) => a + b) < 30000, "long text stays under half a minute");
});

test("very long text is pasted in one go, exact", async () => {
  const page = fakePage();
  const text = "y".repeat(PASTE_OVER + 5);
  await typeKeys(page, text);
  assert.equal(page.ev.length, 1);
  assert.equal(page.ev[0].s, text);
});

test("scrolling: uneven wheel steps that add up to the distance", async () => {
  const page = fakePage();
  await scrollBy(page, 900);
  const steps = page.ev.filter((e) => e.k === "wheel").map((e) => e.dy);
  assert.ok(steps.length >= 6);
  assert.ok(Math.abs(steps.reduce((a, b) => a + b) - 900) <= 4);
  assert.ok(new Set(steps.map(Math.round)).size > 2, "steps differ");
});

test("only the part of a box inside the view is aimed at", () => {
  assert.deepEqual(visiblePart({ x: -10, y: 700, width: 100, height: 300 }, { width: 1280, height: 800 }), { x: 0, y: 700, width: 90, height: 100 });
  assert.equal(visiblePart({ x: 0, y: 900, width: 10, height: 10 }, { width: 1280, height: 800 }), null);
});
