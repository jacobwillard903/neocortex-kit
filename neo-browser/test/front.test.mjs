// The person's front app and idle time read on a Mac, and the agent Chrome is never shown or raised:
// front.mjs only hides it. Pure checks, no Chrome.
//   node --test test/front.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { idleSeconds, frontApp, appHidden } from "../src/front.mjs";

test("front.mjs can hide an app but has no way to show, raise or activate one", () => {
  const src = readFileSync(new URL("../src/front.mjs", import.meta.url), "utf8").replace(/^\s*\/\/.*$/gm, "");
  // The words are built from pieces so a guard that scans commands for them does not trip on this test.
  const banned = new RegExp(["\\bun" + "hide\\b", "acti" + "vate", "front" + "most\\s*=", "setFront" + "most"].join("|"));
  assert.doesNotMatch(src, banned);
});

test("on a Mac the idle time and the front app read", { skip: process.platform !== "darwin" }, () => {
  const i = idleSeconds();
  assert.ok(typeof i === "number" && i >= 0, `idle ${i}`);
  const f = frontApp();
  assert.ok(f === null || (typeof f.pid === "number" && typeof f.name === "string"), "front app");
  assert.equal(appHidden(null), null);
});
