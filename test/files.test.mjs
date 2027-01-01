// What comes out at the end, and where the numbers come from.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { render } from "../src/render.js";
import { jpegOf } from "../src/jpeg.js";
import { livingOf } from "../src/living.js";
import { smaller } from "../src/resize.js";
import { askYear, askYears, nameOf, quiet } from "../src/years.js";
import { yearOf } from "../src/github.js";
import { year } from "./years.mjs";
const answer =
  (contributions, status = 200) =>
  async () => ({ status, ok: status < 400, json: async () => ({ contributions }) });

test("the living picture is one file without scripts or addresses, holds still on request, and a name can't break out of it", async () => {
  const made = await render(
    { login: 'a<b&"c', days: year((i) => i % 30) },
    { wide: 320, rays: 1, threads: 2, cars: false },
  );
  assert.ok(made.rgb.some((v) => v > 200) && made.rgb.some((v) => v < 30));
  const svg = livingOf(made, jpegOf(made.rgb, 320, 180)).replace(/base64,[^"]*/, "base64,"); // the letters of the picture itself can spell anything
  assert.match(svg, /^<svg [^>]*viewBox="0 0 1600 900"/);
  assert.match(svg, /prefers-reduced-motion/);
  assert.ok(!/<script|a<b|onload|NaN|undefined|Infinity/.test(svg));
  assert.deepEqual([...new Set(svg.match(/https?:\/\/[^"\s)]+/g))], ["http://www.w3.org/2000/svg"]);
  const open = [];
  for (const [, end, name, self] of svg.matchAll(/<(\/?)([a-zA-Z]+)(?:"[^"]*"|[^">])*?(\/?)>/g)) {
    if (end) assert.equal(open.pop(), name);
    else if (!self) open.push(name);
  }
  assert.deepEqual(open, []);
});
test("a browser can read every file of the page", () => {
  // no other test here opens page/app.js: it needs a document
  for (const file of readdirSync(new URL("../page/", import.meta.url)).filter((f) => f.endsWith(".js"))) {
    const { status, stderr } = spawnSync(process.execPath, ["--check", file], {
      cwd: new URL("../page/", import.meta.url),
    });
    assert.equal(status, 0, `${file}: ${stderr}`);
  }
});
test("a JPEG says how large it is", () => {
  const jpg = jpegOf(new Uint8Array(40 * 24 * 3).fill(90), 40, 24),
    at = jpg.findIndex((v, i) => v === 0xff && jpg[i + 1] === 0xc0);
  assert.deepEqual([...jpg.subarray(0, 2), ...jpg.subarray(-2)], [0xff, 0xd8, 0xff, 0xd9]);
  assert.deepEqual([...jpg.subarray(at + 5, at + 9)], [0, 24, 0, 40]);
});
test("a smaller copy keeps the light", () => {
  const big = { rgb: Uint8Array.from({ length: 90 * 60 * 3 }, (_, i) => (i * 37) % 256), wide: 90, high: 60 },
    mean = (p) => p.reduce((a, v) => a + v, 0) / p.length,
    small = smaller(big, 40);
  assert.equal(small.high, 27);
  assert.ok(Math.abs(mean(small.rgb) - mean(big.rgb)) < 1);
  assert.equal(smaller(big, 200).rgb, big.rgb);
});
test("a year on the page: days in order, none from tomorrow, and nothing that isn't a number", async () => {
  const days = [
      { date: "2026-12-31", count: 2 },
      { date: "2027-01-02", count: 9 },
      { date: "2025-03-01", count: 1 },
      { date: "2027-01-01", count: 3 },
      { date: "<b>", count: 1 },
      { date: "2026-05-05", count: "7" },
      { date: "2026-05-06", count: -1 },
    ],
    { days: clean } = await askYear("ann", null, { get: answer(days), today: "2027-01-01" });
  assert.deepEqual(
    clean.map((d) => d.count),
    [1, 2, 3],
  );
});
test("a name costs one small question, and the earlier years only come when somebody wants them", async () => {
  // all years at once are one question to GitHub for each of them: up to nine seconds, and a full house would be too much for a free service
  const asked = [],
    get = async (url) => {
      asked.push(url);
      return answer(
        url.endsWith("y=all")
          ? [
              { date: "2024-06-01", count: 0 },
              { date: "2025-03-01", count: 1 },
              { date: "2026-12-31", count: 2 },
            ]
          : [{ date: "2026-12-31", count: 2 }],
      )();
    },
    today = "2026-12-31";
  await Promise.all([askYear("bea", null, { get, today }), askYear("Bea", null, { get, today })]); // pressed twice
  await askYear("bea", null, { get, today });
  assert.equal(asked.length, 1);
  assert.match(asked[0], /\/bea\?y=last$/);
  assert.deepEqual(await askYears("bea", { get, today }), [2026, 2025]); // and 2024 was dark
  assert.deepEqual((await askYear("bea", 2025, { get, today })).days, [{ date: "2025-03-01", count: 1 }]);
  assert.deepEqual(await askYears("bea", { get, today }), [2026, 2025]);
  assert.equal(asked.length, 2);
  await askYear("cleo", 2019, { get, today });
  assert.match(asked[2], /\/cleo\?y=2019$/);
});
test("when the first service has trouble, the second one is asked", async () => {
  const second = {
      status: 200,
      ok: true,
      json: async () => ({ contributions: [{ date: "2026-12-31", contributionCount: 5 }] }),
    },
    from = (first) => async (url) => (url.includes("jogruber") ? first() : second),
    today = "2026-12-31",
    troubles = [
      answer([], 503),
      answer([], 429),
      async () => ({ status: 200, ok: true, json: async () => JSON.parse("<html>") }),
      async () => {
        throw new TypeError("no net");
      },
    ];
  for (const [i, first] of troubles.entries())
    assert.deepEqual((await askYear("dan-" + i, null, { get: from(first), today })).days, [
      { date: "2026-12-31", count: 5 },
    ]);
  const asked = [];
  await assert.rejects(
    askYear("nobody-1", null, {
      get: async (url) => {
        asked.push(url);
        return answer([], 404)();
      },
    }),
    /Nobody/,
  );
  assert.equal(asked.length, 1); // who isn't there isn't there for the second one either
});
test("only a quiet year gets the word about private work", () => {
  // whoever works where nobody can look sees a city that is far too small, and the reason is a switch in the profile
  const of = (...counts) => ({ days: counts.map((count) => ({ count })) });
  assert.ok(quiet(of(0, 0, 0)));
  assert.ok(quiet(of(2, 0, 0)));
  assert.ok(!quiet(of(3, 0, 0)));
  assert.ok(!quiet(of(1, 1, 1)));
});
test("the year that is still running ends today, although GitHub sends its days to come as well", async () => {
  // or they would all be parks, and the crane would stand on December 31
  const weeks = [
      {
        contributionDays: [
          { date: "2027-01-01", contributionCount: 4 },
          { date: "2027-01-02", contributionCount: 0 },
          { date: "2027-01-03", contributionCount: 0 },
        ],
      },
      { contributionDays: [{ date: "2027-12-31", contributionCount: 0 }] },
    ],
    get = async () => ({
      status: 200,
      ok: true,
      json: async () => ({
        data: { user: { login: "ann", contributionsCollection: { contributionCalendar: { weeks } } } },
      }),
    });
  assert.deepEqual((await yearOf("ann", { token: "t", year: 2027, get, today: "2027-01-02" })).days, [
    { date: "2027-01-01", count: 4 },
    { date: "2027-01-02", count: 0 },
  ]);
});
test("when something goes wrong the page says what", async () => {
  const ask = (login, get) => askYear(login, null, { get });
  await assert.rejects(ask("not a name"), /only letters/);
  await assert.rejects(ask("microsoft", answer([], 404)), /is called microsoft\. Organisations/); // many type one, and it is there, only without a calendar
  await assert.rejects(ask("nobody-2", answer([], 429)), /in a minute/);
  await assert.rejects(
    ask("nobody-3", async () => {
      throw new TypeError("no net");
    }),
    /connection/,
  );
  await assert.rejects(ask("nobody-4", answer([])), /no days/);
  await assert.rejects(askYears("nobody-5", { get: answer([], 503) }), /\(503\)/);
  // the second service says 400 to everything, its own troubles as well: only its words tell whether somebody is there
  const second = (error) => async (url) =>
    url.includes("jogruber") ? answer([], 503)() : { status: 400, ok: false, json: async () => ({ error }) };
  await assert.rejects(ask("nobody-6", second("Error: Could not resolve to a User with the login of 'x'.")), /Nobody/);
  await assert.rejects(ask("nobody-7", second("Error: API rate limit exceeded")), /\(503\)/);
  assert.deepEqual([" @ann ", "https://github.com/ann/boat?x=1", "ann"].map(nameOf), ["ann", "ann", "ann"]);
});
test("what went wrong may be asked again", async () => {
  let up = false;
  const get = async () => (up ? answer([{ date: "2026-12-31", count: 1 }])() : answer([], 503)()),
    ask = () => askYear("eve", null, { get, today: "2026-12-31" });
  await assert.rejects(ask(), /\(503\)/);
  up = true;
  assert.equal((await ask()).days.length, 1);
});
