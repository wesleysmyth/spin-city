// The picture is only as true as its rays. These compare the quick way through the tree with the slow way past every single prism.
import { test } from "node:test";
import assert from "node:assert/strict";
import { sceneOf, dice, KIND } from "../src/scene.js";
import { columnsOf, raysThrough } from "../src/rays.js";
import { bake } from "../src/clouds.js";
import { cameraOf, cameraFrom, tracer, sheets } from "../src/trace.js";
import { year } from "./years.mjs";

// where a ray enters a prism, worked out again in the simplest way: it is inside while it is on the right side of every wall
function slow(b, o, d) {
  const px = o[0] - b.x,
    py = o[1] - b.y,
    l = [(py * b.ca - px * b.sa) / b.hx, (px * b.ca + py * b.sa) / b.hy, (o[2] - b.z) / b.hz],
    u = [(d[1] * b.ca - d[0] * b.sa) / b.hx, (d[0] * b.ca + d[1] * b.sa) / b.hy, d[2] / b.hz],
    lean = b.taper / 2;
  let from = -Infinity,
    to = Infinity;
  const wall = (at, slope) => {
    if (Math.abs(slope) < 1e-14) {
      if (at > 0) to = -Infinity;
    } else if (slope < 0) from = Math.max(from, -at / slope);
    else to = Math.min(to, -at / slope);
  }; // inside where at + slope * t <= 0
  wall(l[2] - 1, u[2]);
  wall(-l[2] - 1, -u[2]);
  if (b.sides)
    for (let i = 0; i < b.sides; i++) {
      const a = (i / b.sides) * 2 * Math.PI,
        out = b.sides === 8 && i & 1 ? b.cut : 1;
      wall(
        Math.cos(a) * l[0] + Math.sin(a) * l[1] - out * (1 - lean - lean * l[2]),
        Math.cos(a) * u[0] + Math.sin(a) * u[1] + out * lean * u[2],
      );
    }
  else {
    const s = 1 - lean - lean * l[2],
      k = -lean * u[2],
      A = u[0] ** 2 + u[1] ** 2 - k * k,
      B = l[0] * u[0] + l[1] * u[1] - s * k,
      C = l[0] ** 2 + l[1] ** 2 - s * s,
      D = B * B - A * C;
    if (D < 0) return Infinity;
    if (A > 1e-14) {
      from = Math.max(from, (-B - Math.sqrt(D)) / A);
      to = Math.min(to, (-B + Math.sqrt(D)) / A);
    } else return null;
  } // null: too odd to say
  return from <= to && from > 1e-3 ? from : Infinity;
}
test("a ray meets the same prism at the same distance as if it had been tried against all of them", () => {
  const { boxes } = sceneOf({ login: "someone", days: year((i) => (i * 31) % 60) }),
    { meet, hit } = raysThrough(columnsOf(boxes)),
    camera = cameraOf(160, 90),
    roll = dice("rays"),
    kinds = new Map();
  for (let n = 0; n < 260; n++) {
    const o = camera.eye,
      p = [(roll() - 0.5) * 190, (roll() - 0.5) * 190, roll() * 45],
      l = Math.hypot(...p.map((v, i) => v - o[i])),
      d = p.map((v, i) => (v - o[i]) / l),
      all = boxes.map((b) => slow(b, o, d));
    if (all.includes(null)) continue;
    const best = all.reduce((a, b) => Math.min(a, b), Infinity);
    if (!meet(...o, ...d, 1e9, false)) assert.equal(best, Infinity);
    else {
      assert.ok(Math.abs(hit.t - best) < 1e-5, `${hit.t} instead of ${best}`);
      const k = boxes[hit.who].kind;
      kinds.set(k, (kinds.get(k) ?? 0) + 1);
    }
  }
  assert.ok(kinds.get(KIND.tower) > 60, "hardly any ray met a tower");
});
test("the camera and its rays agree: a point drawn at a pixel lies on the ray through that pixel", () => {
  // otherwise traffic and lamps would float beside the towers
  const c = cameraOf(1600, 900),
    p = [40, -30, 25],
    [x, y, far] = c.see(p),
    u = (x - c.cx) / c.k,
    v = -(y - c.cy) / c.k,
    d = c.right.map((_, i) => c.right[i] * u + c.over[i] * v - c.back[i]),
    l = Math.hypot(...d);
  d.forEach((w, i) => assert.ok(Math.abs(c.eye[i] + (w / l) * far - p[i]) < 1e-6));
});
test("a row gives the same numbers whoever works on it: the picture doesn't depend on the number of threads", () => {
  const { boxes, ...plan } = sceneOf({ login: "someone", days: year((i) => i % 20) }),
    noise = bake(),
    camera = cameraOf(48, 27);
  plan.columns = columnsOf(boxes);
  const draw = (rows) => {
      const sheet = sheets(48, 27),
        { row } = tracer(plan, camera, noise);
      for (const y of rows) row(y, 1, sheet);
      return sheet;
    },
    rows = Array.from({ length: 27 }, (_, y) => y),
    a = draw(rows),
    b = draw(rows.toReversed());
  for (const key of ["sharp", "soft", "gloss", "base", "depth"]) {
    assert.deepEqual(a[key], b[key], key);
    assert.ok(a[key].every(Number.isFinite), `a number got lost in ${key}`);
  }
});
test("whoever turns their back on the beam of light doesn't see it", () => {
  const scene = sceneOf({ login: "nobody", days: year(() => 0) }),
    wide = 32,
    high = 18,
    middle = (way) => {
      // ten steps beside the beam, high above the roofs, looking straight at it (1) or straight away from it (-1)
      const camera = cameraFrom({
          wide,
          high,
          k: 20,
          cx: wide / 2,
          cy: high / 2,
          eye: [10, 0, 120],
          back: [way, 0, 0],
          right: [0, way, 0],
          over: [0, 0, 1],
        }),
        sheet = sheets(wide, high),
        { row } = tracer({ ...scene, columns: columnsOf(scene.boxes) }, camera, bake());
      for (let y = 0; y < high; y++) row(y, 1, sheet);
      // the beam is an upright stripe: how much brighter the middle of a row is than the row to both sides, in the middle one of all rows
      const blue = (x, y) => sheet.sharp[(y * wide + x) * 3 + 2];
      return Array.from({ length: high }, (_, y) => (blue(15, y) + blue(16, y) - blue(6, y) - blue(25, y)) / 2).sort(
        (p, q) => p - q,
      )[high >> 1];
    };
  const seen = middle(1),
    behind = middle(-1);
  assert.ok(seen > 0.3 && Math.abs(behind) < seen / 10, `${seen} in front, ${behind} behind`);
});
