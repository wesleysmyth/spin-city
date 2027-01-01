// The promise of the picture: whoever counts the lit windows gets the number that GitHub shows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { sceneOf, grouped, KIND } from "../src/scene.js";
import { SIGNS } from "../src/details.js";
import { year, lit } from "./years.mjs";
const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

test("every lit window is one contribution, in an empty year, a quiet one, and one with forty thousand", () => {
  for (const count of [() => 0, (i) => (i === 7 ? 1 : 0), (i) => i % 4, (i) => (i * 7919) % 223, (i) => (i === 300 ? 3000 : 1)]) { const days = year(count); assert.equal(lit(sceneOf({ login: "someone", days })), days.reduce((a, d) => a + d.count, 0)); }
});
test("each day has its own tower with its own windows, and a day without contributions has none", () => {
  const days = year((i) => (i * 13) % 40), scene = sceneOf({ login: "someone", days }), found = new Map();
  for (const b of scene.boxes) if (b.kind === KIND.tower) found.set(b.day, (found.get(b.day) ?? 0) + lit(scene, b.first, b.first + b.rows * b.cols.reduce((a, c) => a + c, 0)));
  days.forEach((d, i) => assert.equal(found.get(i) ?? 0, d.count, d.date));
});
test("only towers have windows, so nothing else in the city can be counted by mistake", () => {
  const scene = sceneOf({ login: "someone", days: year((i) => i % 30) }), slots = scene.boxes.filter((b) => b.kind === KIND.tower).reduce((n, b) => n + b.rows * b.cols.reduce((a, c) => a + c, 0), 0);
  assert.equal(slots, scene.windows.length); assert.ok(scene.boxes.filter((b) => b.kind !== KIND.tower).every((b) => b.cols.length === 0));
});
test("no two towers stand in each other", () => { // all on a grid of rings and weeks, so it is enough to look at neighbours in the same ring
  const seen = sceneOf({ login: "someone", days: year((i) => 1 + (i % 50)) }).boxes.filter((b) => b.kind === KIND.tower).map((b) => ({ r: Math.hypot(b.x, b.y), a: Math.atan2(b.y, b.x), half: b.hx * Math.max(1, 1 - b.taper), day: b.day }));
  for (const p of seen) for (const q of seen) if (p.day < q.day && Math.abs(p.r - q.r) < 2) { const gap = Math.abs(((p.a - q.a + 3 * Math.PI) % (2 * Math.PI)) - Math.PI) * Math.min(p.r, q.r); assert.ok(gap > p.half + q.half, `${p.day} and ${q.day}`); }
});
test("what one finds from near is true as well: signs show the right date, and a park is a day off", () => {
  const days = year((i) => (i % 5 === 2 ? 0 : 20 + (i % 60))), scene = sceneOf({ login: "someone", days }), signs = scene.boxes.filter((b) => b.kind === KIND.sign), parks = scene.boxes.filter((b) => b.kind === KIND.lawn); assert.ok(signs.length > 50);
  for (const s of signs) { const [, m, d] = days[s.day].date.split("-"); assert.equal(Array.from(scene.marks.subarray(s.first, s.first + s.rows), (c) => SIGNS[c]).join(""), `${MONTHS[m - 1]} ${+d}`); }
  assert.deepEqual(parks.map((p) => p.day).sort((a, b) => a - b), days.flatMap((d, i) => (d.count || i === 364 ? [] : [i])));
});
test("every prism has a size and a place", () => { for (const count of [() => 0, (i) => i % 9, (i) => (i * 7919) % 223]) for (const b of sceneOf({ login: "x", days: year(count) }).boxes) assert.ok([b.x, b.y, b.z, b.ca, b.sa, b.power, ...b.hue].every(Number.isFinite) && b.hx > 0 && b.hy > 0 && b.hz > 0, JSON.stringify(b)); });
test("the same year gives the same city, and another name another one", () => { const draw = (login) => JSON.stringify(sceneOf({ login, days: year((i) => i % 9) }).boxes); assert.equal(draw("someone"), draw("someone")); assert.notEqual(draw("someone"), draw("another")); });
test("thousands are grouped", () => assert.deepEqual([0, 999, 1000, 1234567].map(grouped), ["0", "999", "1,000", "1,234,567"]));
