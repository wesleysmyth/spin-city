// The rooms behind the windows. They are written down twice, for the processor and for the graphics card, and both have to show the same people.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { roomsWith } from "../src/room.js";
const chance = (x, y, s) => {
    const v = Math.sin(x * 12.9898 + y * 78.233 + s * 37.719) * 43758.5453;
    return v - Math.floor(v);
  },
  room = roomsWith(chance);
const look = (id, x, y, now = 0) => {
  const o = {};
  const who = room(id, x, y, (x - 0.5) * 0.5, (y - 0.5) * 0.5, 1, 1.25, 0.2, 0.6, 1, o, now);
  return { ...o, who };
};

test("somebody is in every room: most of them work, some look out of the window, and now and then it is a cat", () => {
  const who = [0, 0, 0];
  for (let id = 1; id <= 2000; id++) who[look(id, 0.5, 0.5).who]++;
  assert.ok(who[0] > 1500 && who[1] > 120 && who[2] > 50, who.join());
});
test("no place in a room gives a wrong number, from whatever side one looks", () => {
  for (let id = 1; id < 400; id++)
    for (const [dx, dy, dz] of [
      [0, 0, 1],
      [3, 0, 0.01],
      [-1, 2, 0],
      [0, -1, 1e-9],
    ]) {
      const o = {};
      room(id, chance(id, 1, 1), chance(id, 2, 1), dx, dy, dz, 0.5 + chance(id, 3, 1), 1, 0.5, 0.1, o, id);
      for (const v of [o.r, o.g, o.b]) assert.ok(v >= 0 && v < 9, `${id}: ${v}`);
    }
});
test("a ray never steps over anything: shorter steps see the same room", () => {
  // or people lose their backs
  const source = readFileSync(new URL("../src/room.js", import.meta.url), "utf8").replace(
      "./shelf.js",
      new URL("../src/shelf.js", import.meta.url),
    ),
    careful = source
      .replace("i < 64 && t < end", "i < 3000 && t < end")
      .replace("t += max(0.002, d * 0.9)", "t += max(0.0005, min(0.012, d * 0.5))");
  assert.notEqual(source, careful);
  return import("data:text/javascript," + encodeURIComponent(careful)).then(({ roomsWith }) => {
    const slow = roomsWith(chance);
    let off = 0,
      all = 0;
    for (let id = 1; id <= 40; id++)
      for (let i = 0; i < 150; i++) {
        const x = (i % 15) / 15 + 0.03,
          y = Math.floor(i / 15) / 10 + 0.05,
          a = {},
          b = {};
        room(id, x, y, (x - 0.5) * 0.5, (y - 0.5) * 0.5, 1, 1.25, 0.2, 0.6, 1, a, 0);
        slow(id, x, y, (x - 0.5) * 0.5, (y - 0.5) * 0.5, 1, 1.25, 0.2, 0.6, 1, b, 0);
        all++;
        if (Math.abs(a.g - b.g) > 0.12) off++;
      }
    assert.ok(off / all < 0.01, `${off} of ${all} places look different`);
  });
});
test("a room stays the same, and the people in it move", () => {
  const sheet = (id, now) =>
    Array.from({ length: 900 }, (_, i) => look(id, (i % 30) / 30, Math.floor(i / 30) / 30, now).g);
  assert.deepEqual(sheet(11, 1), sheet(11, 1));
  assert.notDeepEqual(sheet(11, 1), sheet(12, 1));
  assert.ok([11, 12, 13, 14].some((id) => sheet(id, 1).some((v, i) => v !== sheet(id, 1.2)[i])));
});
test("the graphics card draws with the same measures", () => {
  // whoever moves a chair in one file has to move it in the other one
  const numbers = (text) => new Set((text.match(/(?<![\w.])\d+\.\d+/g) ?? []).map(Number)),
    js = numbers(readFileSync(new URL("../src/room.js", import.meta.url), "utf8")),
    card = readFileSync(new URL("../page/room.js", import.meta.url), "utf8"),
    things = card.slice(card.indexOf("void head("), card.indexOf("vec3 cloth("));
  assert.ok(things.length > 3000);
  assert.deepEqual(
    [...numbers(things)].filter((n) => !js.has(n) && n % 1),
    [],
  );
});
test("nobody who looks out has a blind before their face", () => {
  let out = 0;
  for (let id = 0; id < 3000; id++) {
    const g = room.guest(id, 1.4);
    if (g.who === 1) {
      out++;
      assert.ok(g.cloth <= 0.9, `window ${id}`);
    }
  }
  assert.ok(out > 100);
});
