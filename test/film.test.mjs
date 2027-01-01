// A film of several rounds has no cut either: on the screen at the end of a round is the picture with which the next one begins.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { filmOf } from "../src/film.js";
import { year } from "./years.mjs";

test("every round of a film ends with the first picture of the next one, and the last round with the very first", async () => {
  const folder = mkdtempSync(join(tmpdir(), "spin-city-")),
    there = new Map(),
    film = { wide: 160, more: 0, threads: 2, rounds: 2, frames: 2000, parts: 2000 },
    city = { login: "someone", days: year((i) => (i * 37) % 90) },
    keep = (frame, rgb) => there.set(frame, Uint8Array.from(rgb));
  try {
    // of each round only the first picture and the last
    await Promise.all([0, 1999].map((part) => filmOf(city, folder, { ...film, part, keep })));
  } finally {
    rmSync(folder, { recursive: true });
  }
  assert.deepEqual([...there.keys()].sort(), [0, 1999, 2000, 3999]);
  const apart = (a, b) => there.get(a).reduce((sum, v, i) => sum + Math.abs(v - there.get(b)[i]), 0) / (160 * 90 * 3);
  const sides = apart(0, 2000);
  assert.ok(sides > 15, `the two rounds begin on different sides, but only ${sides.toFixed(1)} is different`);
  for (const [last, next] of [
    [1999, 2000],
    [3999, 0],
  ]) {
    const seam = apart(last, next);
    assert.ok(
      seam < sides / 3,
      `${last} to ${next}: ${seam.toFixed(1)} is different, and ${sides.toFixed(1)} between two sides`,
    );
  }
});
