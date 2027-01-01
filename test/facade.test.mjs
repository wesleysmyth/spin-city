// The outside of a storey, seen from near. It is written down once, for the processor and for the graphics card.
import { test } from "node:test";
import assert from "node:assert/strict";
import { facade, beam, gable, facadeWith, beamWith, gableWith } from "../src/facade.js";
const chance = (x, y, s) => {
    const v = Math.sin(x * 12.9898 + y * 78.233 + s * 37.719) * 43758.5453;
    return v - Math.floor(v);
  },
  asked = [],
  wall = facadeWith(chance, (n, u) => {
    asked.push([n % 10, u]);
    return 1;
  });
const at = (x, y, { wide = 1.7, id = 7, shaft = 3, column = 2, storey = 14, lit = 1, size = 0.001 } = {}) => {
  const o = {};
  wall(o, x, y, wide, id, shaft, column, storey, lit, size);
  return o;
};

test("only a lit window throws light on its wall", () => {
  // or a dark one could be taken for a contribution
  let light = 0;
  for (let id = 1; id < 60; id++)
    for (let i = 0; i < 400; i++) {
      const x = (((i % 20) + 0.5) / 20) * 1.7,
        y = (Math.floor(i / 20) + 0.5) / 20;
      assert.equal(at(x, y, { id, lit: 0 }).spill, 0);
      light += at(x, y, { id }).spill;
    }
  assert.ok(light > 100);
});
test("the plate above a window says on which floor it is and which one it is there", () => {
  asked.length = 0;
  for (let i = 0; i < 400; i++) at(0.5 * 1.7 + (i - 200) * 0.0005, 0.948, { storey: 14, column: 2 });
  const read = [];
  for (const [n, u] of asked)
    if (!read.length || u < read.at(-1).u) read.push({ n, u });
    else read.at(-1).u = u;
  assert.equal(read.map(({ n }) => n).join(""), "1402");
});
test("no place on a wall or a beam gives a wrong number, from near and from afar, on narrow and on wide storeys", () => {
  const strip = beamWith(chance);
  for (const wide of [0.3, 0.9, 1.7, 4])
    for (const size of [0.0002, 0.004, 0.02, 0.5])
      for (let id = 1; id < 12; id++)
        for (let i = 0; i < 900; i++) {
          const x = ((i % 30) + 0.5) / 30,
            y = (Math.floor(i / 30) + 0.5) / 30,
            o = at(x * wide, y, { wide, size, id, shaft: id });
          for (const v of [...Object.values(o), strip(x * 0.1 * wide, y * 9 - 4, 0.1 * wide, 0.08, id, size)])
            assert.ok(v >= 0 && v < 2, `${wide} ${size} ${id} ${x} ${y}: ${v}`);
        }
});
test("what is smaller than a pixel isn't drawn, so nothing flickers while the eye flies by", () => {
  // beams next to each other look alike from afar
  const strip = beamWith(chance),
    spread = (size) => {
      const v = Array.from({ length: 400 }, (_, i) => strip(0.05, i * 0.0037, 0.1, 0.08, 5, size));
      return Math.max(...v) - Math.min(...v);
    };
  assert.ok(spread(0.0005) > 0.1);
  assert.ok(spread(0.02) < 0.002, String(spread(0.02)));
});
test("the text for the graphics card is one: no word in it that only JavaScript knows, and whole numbers only where it wants them", () => {
  for (const text of [facade, beam, gable]) {
    const code = text.replace(/\/\/.*$/gm, "").replace(/\b(storey|i % 2) [+*] \d+/g, "$1"); // floors are whole numbers
    assert.doesNotMatch(code, /\b(let|const|Math|function)\b|=>|===/);
    assert.equal(code.split("{").length, code.split("}").length);
    assert.doesNotMatch(code, /(?<![\w.])\d+ [-+*] (?=[a-z(])|[-+*] \d+(?![\w.])/);
  }
});

// the walls without windows
const blank = gableWith(chance, (n) => (n % 10) / 10),
  end = (x, y, { wide = 1.2, id = 7, size = 0.001, now = 0 } = {}) => {
    const o = {};
    blank(o, x, y, wide, id, size, now);
    return o;
  },
  of = (from, to) =>
    Array.from({ length: 200 }, (_, i) => i).find((id) => chance(id, 1, 71) >= from && chance(id, 1, 71) < to);
test("no place on a wall without windows gives a wrong number, above and below the last floor as well", () => {
  for (const wide of [0.1, 0.5, 0.8, 1.2, 2, 6])
    for (const size of [0.0002, 0.004, 0.02, 0.5])
      for (let id = 0; id < 12; id++)
        for (let i = 0; i < 400; i++) {
          const o = end((((i % 20) + 0.5) / 20) * wide, i / 133 - 0.5, { wide, size, id, now: 7 });
          for (const v of Object.values(o)) assert.ok(v >= 0 && v < 3, `${wide} ${size} ${id} ${i}: ${v}`);
        }
});
test("the stairs lead from every door to the next one, without a gap", () => {
  const id = of(0, 0.6),
    wide = 1.2,
    span = wide * 0.86,
    land = span / 4,
    start = (wide - span) / 2;
  for (let storey = 2; storey < 6; storey++) {
    const from = (w) => (storey % 2 ? start + span - w : start + w);
    // a lamp burns over each door, and the steel under the feet goes on up to the door above it
    assert.ok(end(from(land / 2), storey + 0.765, { id }).amber > 2, `no lamp on floor ${storey}`);
    for (let i = 0; i <= 40; i++) {
      const t = i / 40,
        y = storey + 0.035 + t,
        w = land + t * (span - 2 * land);
      const steel = [-0.006, 0, 0.006].map((d) => end(from(w), y + d, { id })),
        beside = end(from(w), y + 0.06, { id });
      assert.ok(Math.max(...steel.map((o) => o.base)) > 0.06, `a hole in the stairs of floor ${storey} at ${t}`);
      assert.notDeepEqual(steel[1], beside);
    }
  }
});
test("a fan turns, and nothing else on the walls moves", () => {
  const moved = (id) => {
    let n = 0;
    for (let i = 0; i < 2000; i++) {
      const at = [((i % 40) / 40) * 1.2, 2 + Math.floor(i / 40) / 25];
      if (end(...at, { id, now: 0 }).base !== end(...at, { id, now: 0.4 }).base) n++;
    }
    return n;
  };
  assert.ok(moved(of(0.6, 0.8)) > 50);
  assert.equal(moved(of(0, 0.6)), 0);
  assert.equal(moved(of(0.8, 1)), 0);
});
