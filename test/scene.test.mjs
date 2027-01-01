// The promise of the picture: whoever counts the lit windows gets the number that GitHub shows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { sceneOf, grouped, KIND } from "../src/scene.js";
import { SIGNS } from "../src/details.js";
import { year, lit } from "./years.mjs";
const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

test("every lit window is one contribution, in an empty year, a quiet one, and one with forty thousand", () => {
  for (const count of [
    () => 0,
    (i) => (i === 7 ? 1 : 0),
    (i) => i % 4,
    (i) => (i * 7919) % 223,
    (i) => (i === 300 ? 3000 : 1),
  ]) {
    const days = year(count);
    assert.equal(
      lit(sceneOf({ login: "someone", days })),
      days.reduce((a, d) => a + d.count, 0),
    );
  }
});
test("a year without a single contribution is a forest as high as that of a year with one", () => {
  // somebody new types their name, and bare rock would be a poor welcome
  const leaves = (days) =>
      sceneOf({ login: "someone", days })
        .boxes.filter((b) => b.kind === KIND.leaf)
        .map((b) => b.hz),
    middle = (l) => l.sort((a, b) => a - b)[l.length >> 1],
    none = leaves(year(() => 0)),
    one = leaves(year((i) => +(i === 7)));
  assert.ok(none.length > 9000);
  assert.ok(middle(none) > middle(one) * 0.9, `${middle(none)} and ${middle(one)}`);
});
test("each day has its own tower with its own windows, and a day without contributions has none", () => {
  const days = year((i) => (i * 13) % 40),
    scene = sceneOf({ login: "someone", days }),
    found = new Map();
  for (const b of scene.boxes)
    if (b.kind === KIND.tower)
      found.set(
        b.day,
        (found.get(b.day) ?? 0) + lit(scene, b.first, b.first + b.rows * b.cols.reduce((a, c) => a + c, 0)),
      );
  days.forEach((d, i) => assert.equal(found.get(i) ?? 0, d.count, d.date));
});
test("only towers have windows, so nothing else in the city can be counted by mistake", () => {
  const scene = sceneOf({ login: "someone", days: year((i) => i % 30) }),
    slots = scene.boxes
      .filter((b) => b.kind === KIND.tower)
      .reduce((n, b) => n + b.rows * b.cols.reduce((a, c) => a + c, 0), 0);
  assert.equal(slots, scene.windows.length);
  assert.ok(scene.boxes.filter((b) => b.kind !== KIND.tower).every((b) => b.cols.length === 0));
});
test("no lamp on a tower could be taken for a lit window", () => {
  // or the promise that every one of them is a contribution sounds wrong to whoever looks
  for (const b of sceneOf({ login: "x", days: year((i) => (i * 7919) % 223) }).boxes)
    if (b.kind === KIND.light && b.day >= 0)
      for (const wide of [2 * b.hx, 2 * b.hy])
        assert.ok(
          !(wide > 0.3 && wide < 1.5 && 2 * b.hz > 0.4 && 2 * b.hz < 1.4),
          `${wide.toFixed(2)} x ${(2 * b.hz).toFixed(2)}`,
        );
});
test("no two towers stand in each other", () => {
  // all on a grid of rings and weeks, so it is enough to look at neighbours in the same ring
  const seen = sceneOf({ login: "someone", days: year((i) => 1 + (i % 50)) })
    .boxes.filter((b) => b.kind === KIND.tower)
    .map((b) => ({
      r: Math.hypot(b.x, b.y),
      a: Math.atan2(b.y, b.x),
      half: b.hx * Math.max(1, 1 - b.taper),
      day: b.day,
    }));
  for (const p of seen)
    for (const q of seen)
      if (p.day < q.day && Math.abs(p.r - q.r) < 2) {
        const gap = Math.abs(((p.a - q.a + 3 * Math.PI) % (2 * Math.PI)) - Math.PI) * Math.min(p.r, q.r);
        assert.ok(gap > p.half + q.half, `${p.day} and ${q.day}`);
      }
});
test("what one finds from near is true as well: signs show the right date, and a park is a day off", () => {
  const days = year((i) => (i % 5 === 2 ? 0 : 20 + (i % 60))),
    scene = sceneOf({ login: "someone", days }),
    all = scene.boxes.filter((b) => b.kind === KIND.sign),
    signs = all.filter((b) => !b.level),
    parks = scene.boxes.filter((b) => b.kind === KIND.lawn);
  assert.ok(signs.length > 50);
  for (const s of signs) {
    const [, m, d] = days[s.day].date.split("-");
    assert.equal(
      Array.from(scene.marks.subarray(s.first, s.first + s.rows), (c) => SIGNS[c]).join(""),
      `${MONTHS[m - 1]} ${+d}`,
    );
  }
  // the terraces carry the names of their weekdays: the letters there, read from left to right, and the towers on top of them
  const walls = new Map();
  for (const b of all)
    if (b.level && b.z > 0) {
      const z = Math.floor(b.z / 3);
      if (!walls.has(z)) walls.set(z, []);
      walls.get(z).push([(Math.atan2(b.y, b.x) + 2 * Math.PI) % (2 * Math.PI), SIGNS[scene.marks[b.first]]]);
    }
  assert.equal(walls.size, 7);
  const seen = new Set();
  for (const [level, letters] of [...walls].sort((a, b) => a[0] - b[0])) {
    const day = 6 - level,
      name = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"][day],
      text = letters
        .sort((a, b) => a[0] - b[0])
        .map((l) => l[1])
        .join("");
    assert.ok(
      (text + text).startsWith(name, (text + text).indexOf(name)) &&
        (text + text).includes(name + name.slice(0, 3)) &&
        text.length === 6 * name.length,
      text,
    );
    for (const b of scene.boxes)
      if (b.kind === KIND.tower && !seen.has(b.day) && b.z - b.hz < 3 * level + 3.01 && b.z - b.hz > 3 * level + 2.99) {
        seen.add(b.day);
        assert.equal(new Date(days[b.day].date).getUTCDay(), day);
      }
  }
  assert.ok(seen.size > 200);
  assert.deepEqual(
    parks.map((p) => p.day).sort((a, b) => a - b),
    days.flatMap((d, i) => (d.count || i === 364 ? [] : [i])),
  );
});
test("every prism has a size and a place", () => {
  for (const count of [() => 0, (i) => i % 9, (i) => (i * 7919) % 223])
    for (const b of sceneOf({ login: "x", days: year(count) }).boxes)
      assert.ok(
        [b.x, b.y, b.z, b.ca, b.sa, b.power, ...b.hue].every(Number.isFinite) && b.hx > 0 && b.hy > 0 && b.hz > 0,
        JSON.stringify(b),
      );
});
test("the same year gives the same city, and another name another one", () => {
  const draw = (login) => JSON.stringify(sceneOf({ login, days: year((i) => i % 9) }).boxes);
  assert.equal(draw("someone"), draw("someone"));
  assert.notEqual(draw("someone"), draw("another"));
});
test("thousands are grouped", () =>
  assert.deepEqual([0, 999, 1000, 1234567].map(grouped), ["0", "999", "1,000", "1,234,567"]));
