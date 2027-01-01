// The books in the rooms. They are written down once, for the processor and for the graphics card, and somebody who comes near wants to read them.
import { test } from "node:test";
import assert from "node:assert/strict";
import { shelf, shelvesWith, lettersOf, title, TITLES, ROW, BOARD } from "../src/shelf.js";
import { SIGNS } from "../src/details.js";
import { sceneOf } from "../src/scene.js";
const chance = (x, y, s) => {
    const v = Math.sin(x * 12.9898 + y * 78.233 + s * 37.719) * 43758.5453;
    return v - Math.floor(v);
  },
  WIDE = 1.8,
  BAYS = 3,
  ROWS = 5;
const caseWith = (glyph) => {
    const put = shelvesWith(chance, glyph, title);
    return (x, y, { id = 7, size = 0.0002, sx = 0, sy = 0, bare = false } = {}) => {
      const o = {};
      put(o, x, y, WIDE, BAYS, ROWS, bare, sx, sy, id, size);
      return o;
    };
  },
  plain = caseWith(() => 0);

test("every title can be written with the letters of the signs, and none of them stands there twice", () => {
  assert.equal(new Set(TITLES).size, TITLES.length);
  TITLES.forEach((t, n) => {
    assert.equal(title(n, 0), t.length);
    assert.equal(Array.from({ length: t.length }, (_, k) => SIGNS[title(n, k + 1)]).join(""), t);
  });
});
test("who goes down the back of a book with a finger reads its title, from the first letter to the last", () => {
  let asked = [];
  const at = caseWith((c, u) => {
      asked.push([c, u]);
      return 1;
    }),
    read = new Set();
  for (let id = 1; id < 6; id++)
    for (let x = 0.02; x < WIDE; x += 0.004) {
      // many fingers, all on the lowest shelf
      const letters = [];
      for (let y = ROW - 0.001; y > BOARD; y -= 0.0002) {
        asked = [];
        at(x, y, { id });
        const [c, u] = asked[0] ?? [];
        if (c === undefined) continue;
        if (!letters.length || u < letters.at(-1).u) letters.push({ c, u });
        else letters.at(-1).u = u;
      }
      read.add(letters.map(({ c }) => SIGNS[c]).join(""));
    }
  const found = [...read].filter((t) => TITLES.includes(t));
  assert.ok(found.length > 40, `${found.length} titles: ${found}`);
});
test("no place on a shelf gives a wrong number, from whatever side one looks", () => {
  for (const bare of [false, true])
    for (const [sx, sy] of [
      [0, 0],
      [4, 0],
      [-3, 2],
      [0.2, -5],
      [900, -900],
    ])
      for (let id = 1; id < 30; id++)
        for (let i = 0; i < 400; i++) {
          const y = chance(i, id, 2) * (ROWS * ROW + 0.03),
            { red, green, blue } = plain(chance(i, id, 1) * WIDE, y, {
              id,
              sx,
              sy,
              bare,
              size: 0.0001 + chance(i, id, 3) * 0.02,
            });
          assert.ok(
            red < 2 && (red >= 0 || bare || y > ROWS * ROW + BOARD) && green >= 0 && green < 2 && blue >= 0 && blue < 2,
            `${id}: ${red} ${green} ${blue}`,
          );
        }
});
test("a bookcase has a back, and a board on a wall has none", () => {
  // through a gap between two books one would see right through it
  const wall = (bare) => {
    let n = 0;
    for (let i = 0; i < 4000; i++)
      if (plain(((i % 100) / 100) * WIDE, ((Math.floor(i / 100) + 0.5) / 40) * ROWS * ROW, { bare }).red < 0) n++;
    return n;
  };
  assert.equal(wall(false), 0);
  assert.ok(wall(true) > 400);
});
test("who looks down on a book sees paper", () => {
  const paper = (sy) => {
    let n = 0;
    for (let i = 0; i < 20000; i++) {
      const { red, green, blue } = plain(((i % 400) / 400) * WIDE, ((Math.floor(i / 400) + 0.5) / 50) * ROWS * ROW, {
        sy,
      });
      if (Math.abs(green / red - 0.92) < 0.01 && Math.abs(blue / red - 0.7) < 0.02) n++;
    }
    return n;
  };
  assert.ok(paper(-1) > paper(0) + 300, `${paper(-1)} ${paper(0)}`);
  assert.ok(paper(1) <= paper(0)); // some labels have the colour of paper, too
});
test("letters are only drawn where there are pixels enough for them, so nothing flickers from afar", () => {
  const ink = (size) => {
    let n = 0;
    const at = caseWith(() => 1);
    for (let i = 0; i < 6000; i++) {
      const x = ((i % 300) / 300) * WIDE,
        y = ((Math.floor(i / 300) + 0.5) / 20) * ROWS * ROW;
      if (Math.abs(at(x, y, { size }).green - plain(x, y, { size }).green) > 0.004) n++;
    }
    return n;
  };
  assert.ok(ink(0.0003) > 300);
  assert.equal(ink(0.02), 0);
});
test("letters on the plate have soft edges, and there is nothing beside them", () => {
  const { glyph, digit } = lettersOf(sceneOf({ login: "a", days: [{ date: "2026-01-01", count: 1 }] }).atlas),
    values = new Set();
  for (let i = 0; i < 2000; i++) values.add(Math.round(glyph(1, (i % 50) / 50, Math.floor(i / 50) / 40) * 20));
  assert.ok(values.size > 8);
  assert.equal(glyph(1, 1.2, 0.5), 0);
  assert.equal(glyph(1, 0.5, -0.1), 0);
  assert.equal(digit(23, 0.5, 0.4), glyph(SIGNS.indexOf("3"), 0.5, 0.4));
});
test("the text for the graphics card is one: no word in it that only JavaScript knows", () => {
  const code = shelf.replace(/\/\/.*$/gm, "");
  assert.doesNotMatch(code, /\b(let|const|Math|function)\b|=>|===|undefined|NaN/);
  assert.equal(code.split("{").length, code.split("}").length);
});
