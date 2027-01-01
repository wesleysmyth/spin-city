// A year of contributions as a city of the future: what stands where. Plain numbers, no pictures yet.
//
// A round platform with seven terraces, one for each weekday, floats above the clouds. The year runs once around it,
// clockwise, and today is in front. Every contribution is one lit window, without exception: nothing else may look like one.
import { strokes, widthOf, inkOf } from "./letters.js";
import { detailsOf, SIGNS } from "./details.js";

const { cos, sin, tan, PI, SQRT2, max, min, round, floor, hypot } = Math;
export const TAU = 2 * PI,
  WEEKS = 54,
  STEP = TAU / WEEKS / 7;
export const IN = 30,
  RING = 8,
  OUT = IN + 7 * RING,
  EDGE = 100,
  RISE = 3,
  CORE = 8 * RISE,
  CLOUDS = -40,
  HIGHEST = 96,
  QUIET = 400;
export const KIND = {
  tower: 0,
  metal: 1,
  light: 2,
  terrace: 3,
  plateau: 4,
  road: 5,
  hull: 6,
  pad: 7,
  leaf: 8,
  lawn: 9,
  water: 10,
  folk: 11,
  sign: 12,
};

export const grouped = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ",");

// dice that always fall the same way for the same seed: the same year gives the same city
export const dice = (seed) => {
  let a = 2166136261;
  for (const c of seed) a = Math.imul(a ^ c.charCodeAt(0), 16777619);
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

// the colour of a day tells when it was: the year goes from sea green over blue and violet to the gold of today
export const HUES = [
  [0.01, 0.8, 0.62],
  [0.02, 0.5, 1],
  [0.13, 0.2, 1],
  [0.5, 0.1, 1],
  [1, 0.09, 0.42],
  [1, 0.27, 0.07],
  [1, 0.52, 0.1],
];
export function hueOf(t) {
  const x = min(0.9999, max(0, t)) * (HUES.length - 1),
    i = floor(x),
    f = x - i;
  return HUES[i].map((v, c) => v * (1 - f) + HUES[i + 1][c] * f);
}

// the place in the year at an angle around the city: 1 is today, 0 the first day; outside of both lies the gap where the light falls
export const yearAround = (last) => (a) => {
  let t = (a + PI / 2 - 4 * STEP) / TAU;
  t -= floor(t);
  return 1 - (t * TAU) / (last * STEP || 1);
};
// the same colours as light on far clouds: where the year ends and begins they run into each other
export function glowAt(a) {
  let x = (a + PI / 2 + 3 * STEP) / TAU;
  x -= round(x); // turns from the gap: today's side is positive
  const w = min(1, max(0, 0.5 + x / 0.26)),
    k = w * w * (3 - 2 * w),
    now = hueOf(1 - max(0, x)),
    then = hueOf(max(0, -x));
  return now.map((v, c) => v * k + then[c] * (1 - k));
}

// the lanes in the air: how far out, how high, how much they lean and where to
export const LANES = [
  { r: 112, z: 10, lean: 4, to: 0.6, many: 30 },
  { r: 121, z: 19, lean: 9, to: 2.4, many: 26 },
  { r: 134, z: 34, lean: 15, to: 4.1, many: 22 },
  { r: 70, z: 71, lean: 7, to: 5.2, many: 14 },
];
export const GATE = -PI / 2 - 3 * STEP,
  flow = (r, side) => [cos(GATE) * r - sin(GATE) * side, sin(GATE) * r + cos(GATE) * side]; // the way of the stream
export const laneAt = ({ r, z, lean, to }, a, way, lift = 0) => [
  cos(a) * (r + way * 0.9),
  sin(a) * (r + way * 0.9),
  z + lean * sin(a - to) + way * 0.25 + lift,
];

const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const written = (date) => `${MONTHS[+date.slice(5, 7) - 1]} ${+date.slice(8)}, ${date.slice(0, 4)}`;
const weekday = (date) => new Date(date + "T00:00:00Z").getUTCDay();

// ---- shapes ----
// Everything is an upright prism: `sides` 4, 6 or 8, or 0 for a round one. hx and hy are half its width along the ring and
// outwards at the foot, hz half its height, and the top is smaller by `taper` (or larger, if that is negative).
// With eight sides, `cut` says how much of the corners is missing: 1 is an even octagon, towards 1.41 a box with bevelled edges.
export function facesOf({ sides, cut, hx, hy }) {
  // for each face: where it looks, how far out it is, half its width; for the unit prism
  if (!sides) return [];
  return Array.from({ length: sides }, (_, i) => {
    const a = (i / sides) * TAU,
      corner = sides === 8 && i % 2 === 1,
      out = corner ? cut : 1;
    const half = sides === 8 ? (corner ? SQRT2 - cut : cut * SQRT2 - 1) : tan(PI / sides);
    return { nx: cos(a), ny: sin(a), out, half, wide: 2 * half * hypot(sin(a) * hx, cos(a) * hy) };
  });
}
const around = ({ hx, hy }) => PI * (3 * (hx + hy) - ((3 * hx + hy) * (hx + 3 * hy)) ** 0.5); // an ellipse, after Ramanujan

// how the windows are cut: width and height in parts of the usual size, always the same area, so no kind of house shows more light
const CUTS = [
  [1, 1.3],
  [1.5, 0.87],
  [0.74, 1.76],
];

// letters bent around the platform: a strip of pixels, `dense` of them for one unit of length
function strip(radius, tall, dense) {
  const wide = round(TAU * radius * dense),
    high = round(tall * dense),
    pixels = new Uint8Array(wide * high);
  const put = (text, middle, foot, size, thick = 0.15) => {
    const w = widthOf(text, size);
    for (const q of strokes(text, size, size * thick)) {
      const { x0, x1, y0, y1, cover } = inkOf(
        q.map(([x, y]) => [(middle * radius + x - w / 2) * dense, (foot + y) * dense]),
      );
      for (let y = max(0, y0); y <= min(high - 1, y1); y++)
        for (let x = x0; x <= x1; x++) {
          const at = y * wide + (((x % wide) + wide) % wide);
          pixels[at] = max(pixels[at], round(cover(x, y) * 255));
        }
    }
  };
  return { radius, tall, dense, wide, high, pixels, put };
}

const inked = ({ put, ...pixels }) => pixels; // finished: nothing but numbers, which can go to another thread

// the letters for the signs, side by side
const CELL = { wide: 48, high: 60 };
function atlasOf() {
  const wide = CELL.wide * SIGNS.length,
    pixels = new Uint8Array(wide * CELL.high);
  Array.from(SIGNS).forEach((c, i) => {
    if (c === " ") return;
    const w = widthOf(c, 42);
    for (const q of strokes(c, 42, 6)) {
      const { x0, x1, y0, y1, cover } = inkOf(q.map(([x, y]) => [x + i * CELL.wide + (CELL.wide - w) / 2, y + 9]));
      for (let y = max(0, y0); y <= min(CELL.high - 1, y1); y++)
        for (let x = max(i * CELL.wide, x0); x <= min((i + 1) * CELL.wide - 1, x1); x++)
          pixels[y * wide + x] = max(pixels[y * wide + x], round(cover(x, y) * 255));
    }
  });
  return { ...CELL, all: wide, pixels };
}

// ---- the towers: seven ways to build one. `part` adds a piece with windows, `trim` one without; h is the height to reach ----
const STYLES = {
  block({ part, trim, h, wx, wy, roll }) {
    part({ hx: wx, hy: wy, high: h, sides: 8, cut: 1.27 });
    trim({ low: h, hx: wx * 0.8, hy: wy * 0.8, high: 0.18 });
    for (let k = 0; k < 2; k++)
      trim({
        along: (roll() - 0.5) * wx,
        out: (roll() - 0.5) * wy,
        low: h,
        hx: 0.3 + roll() * 0.5,
        hy: 0.3 + roll() * 0.6,
        high: 0.5 + roll() * 0.8,
      });
  },
  drum({ part, trim, h, wx, wy }) {
    const r = min(wx, wy) * 0.98;
    part({ hx: r, hy: r, high: h, sides: 0 });
    trim({ low: h, hx: r * 1.07, hy: r * 1.07, high: 0.2, sides: 0, kind: KIND.light, power: 1.3 });
    trim({ low: h + 0.2, hx: r * 0.86, hy: r * 0.86, high: r * 0.5, sides: 0, taper: 0.62 });
  },
  steps({ part, trim, h, wx, wy }) {
    const parts = [
      [1, 0, 0.52],
      [0.8, 0.52, 0.8],
      [0.57, 0.8, 1],
    ];
    for (const [s, from, to] of parts) {
      part({ low: h * from, hx: wx * s, hy: wy * s, high: h * (to - from), sides: 8, cut: 1.24 });
      if (from)
        trim({
          low: h * from - 0.1,
          hx: wx * s * 1.16,
          hy: wy * s * 1.16,
          high: 0.2,
          sides: 8,
          cut: 1.24,
          kind: KIND.light,
          power: 1.2,
        });
    }
    for (const s of [-1, 1])
      trim({ along: s * wx * 1.02, hx: 0.09, hy: 0.28, high: h * 0.53, kind: KIND.light, power: 1.7 });
  },
  needle({ part, trim, h, wx, wy }) {
    part({ hx: wx, hy: wy, high: h * 0.86, sides: 8, cut: 1.02, taper: 0.5 });
    part({ low: h * 0.86, hx: wx * 0.44, hy: wy * 0.44, high: h * 0.14, sides: 8, cut: 1.02, taper: 0.55 });
    trim({
      low: h * 0.85,
      hx: wx * 0.62,
      hy: wy * 0.62,
      high: 0.22,
      sides: 8,
      cut: 1.02,
      kind: KIND.light,
      power: 1.8,
    });
  },
  twist({ part, trim, h, wx, wy, roll }) {
    const n = max(6, min(20, round(h / 1.9))),
      r = min(wx, wy) * 0.8,
      turn = (roll() < 0.5 ? -1 : 1) * (1.1 + roll() * 0.7);
    for (let k = 0; k < n; k++)
      part({ low: (h * k) / n, hx: r * 1.12, hy: r * 0.96, high: h / n - 0.1, sides: 4, spin: (turn * k) / n });
    trim({ hx: r * 0.5, hy: r * 0.5, high: h, sides: 0 });
    trim({ low: h, hx: r * 0.8, hy: r * 0.8, high: 0.2, sides: 4, spin: turn, kind: KIND.light, power: 1.6 });
  },
  twins({ part, trim, h, wx, wy }) {
    part({ along: -wx * 0.57, hx: wx * 0.41, hy: wy * 0.9, high: h, sides: 8, cut: 1.2, taper: 0.12 });
    part({ along: wx * 0.57, hx: wx * 0.41, hy: wy * 0.9, high: h * 0.84, sides: 8, cut: 1.2, taper: 0.12 });
    for (const at of [0.34, 0.66]) trim({ low: h * at, hx: wx * 0.24, hy: wy * 0.22, high: 0.55 });
  },
  pagoda({ part, trim, h, wx, wy }) {
    const n = max(3, min(7, round(h / 4.5))),
      r = min(wx, wy);
    for (let k = 0; k < n; k++) {
      const s = 1 - (0.5 * k) / n;
      part({ low: (h * k) / n + 0.35, hx: r * s, hy: r * s, high: h / n - 0.35, sides: 0, taper: 0.1 });
      trim({
        low: (h * k) / n,
        hx: r * s * 1.14,
        hy: r * s * 1.14,
        high: 0.2,
        sides: 0,
        kind: KIND.light,
        power: k ? 1.3 : 0.5,
      });
    }
  },
};
const styleOf = (h, roll) => {
  if (h < 6.5) return roll < 0.72 ? "block" : "drum";
  if (h < 13) return ["block", "drum", "twins", "steps", "pagoda"][floor(roll * 5)];
  return ["steps", "needle", "twist", "twins", "pagoda", "needle", "twist"][floor(roll * 7)];
};

// dense: how many pixels the letters on the road and the rim get for one unit of length
export function sceneOf({ login, days }, { dense = 20, details = true } = {}) {
  const last = days.length - 1,
    total = days.reduce((a, d) => a + d.count, 0),
    most = max(1, ...days.map((d) => d.count));
  const angle = (i) => -PI / 2 + 4 * STEP + (last - i) * STEP;
  let low = 1;
  const highest = min(58, 8 + 5 * most ** 0.62),
    height = ({ count }) => (count ? 2.9 + (highest - 2.9) * low * (count / most) ** 0.72 : 0);
  // windows as large as the year allows: about a third of them is lit, and at a distance nobody should have to guess
  const walls = days.reduce(
    (a, d) =>
      a + (d.count ? 2 * height(d) * (2 * (IN + RING * (weekday(d.date) + 0.5)) * 3.5 * STEP * 0.78 + 5.6) * 0.74 : 0),
    0,
  );
  let size = total ? min(2.1, max(0.33, ((walls * 0.34) / total / 1.3) ** 0.5)) : 2.1,
    tallest = 0; // the trees are measured by it, too

  const boxes = [],
    masts = [],
    houses = [],
    marks = [],
    box = (b) => {
      const made = {
        kind: KIND.metal,
        sides: 4,
        cut: 1.2,
        taper: 0,
        hue: [0.5, 0.5, 0.5],
        power: 0,
        day: -1,
        cols: [],
        rows: 0,
        first: 0,
        seed: boxes.length,
        ...b,
      };
      boxes.push(made);
      return made;
    };

  const tower = (day, i) => {
    const { date, count } = day;
    if (!count) return;
    const k = weekday(date),
      a = angle(i),
      roll = dice(login + date),
      hue = hueOf(i / max(1, last));
    const r = IN + RING * (k + 0.5) - 0.15,
      z = (7 - k) * RISE,
      wx = r * 3.5 * STEP * 0.8,
      wy = 2.9;
    const style = styleOf(height(day), roll()),
      [cw, ch] = CUTS[floor(roll() * CUTS.length)],
      start = boxes.length;
    let own = [],
      h = height(day);
    const put = ({ along = 0, out = 0, low = 0, high, spin = 0, ...more }) => {
      const x = cos(a) * (r + out) - sin(a) * along,
        y = sin(a) * (r + out) + cos(a) * along;
      return box({
        x,
        y,
        z: z + low + high / 2,
        hz: high / 2,
        ca: cos(a + spin),
        sa: sin(a + spin),
        hue,
        day: i,
        ...more,
      });
    };
    const part = (p) => {
      // with windows on every face that is wide enough for one
      const b = put({ sides: 4, ...p, kind: KIND.tower }),
        widths = b.sides ? facesOf(b).map((f) => f.wide) : [around(b)];
      b.cols = widths.map((w) => floor((w * 0.94) / (size * cw) + 1e-6));
      if (!b.cols.some(Boolean)) b.cols = b.cols.map((_, j) => (b.sides === 8 && j % 2 ? 0 : 1));
      b.rows = max(1, floor((p.high * 0.96) / (size * ch)));
      b.slots = b.rows * b.cols.reduce((s, c) => s + c, 0);
      own.push(b);
    };
    const slots = () => own.reduce((s, b) => s + b.slots, 0);
    for (; ; h *= 1.1) {
      // high enough for all its windows
      boxes.length = start;
      own = [];
      STYLES[style]({ part, trim: put, h, wx, wy, roll });
      if (slots() >= count) break;
    }
    tallest = max(tallest, z + h);
    houses.push({ i, a, r, z, h, wx, wy, hue, style, parts: own });
    if (h > 14) {
      const long = h * (0.14 + roll() * 0.16),
        along = style === "twins" ? -wx * 0.57 : 0;
      put({ along, low: h, hx: 0.34, hy: 0.34, high: long * 0.42, sides: 0, taper: 0.5 });
      put({ along, low: h, hx: 0.12, hy: 0.12, high: long, sides: 0, taper: 0.6 });
      masts.push([cos(a) * r - sin(a) * along, sin(a) * r + cos(a) * along, z + h + long, i]);
    }
    // the lit ones: as many as there were contributions, scattered over all the places there are
    const places = Uint32Array.from({ length: slots() }, (_, p) => p),
      on = new Uint8Array(places.length);
    // in a quiet year every light counts, so most of them are where one can see them from the front
    const front = (p) => {
      for (const b of own) {
        if (p >= b.slots) {
          p -= b.slots;
          continue;
        }
        const side = b.cols.findIndex((n) => (p -= n * b.rows) < 0),
          t = (TAU * side) / b.sides,
          x = cos(t) / b.hx,
          y = sin(t) / b.hy;
        return -(b.ca * x + b.sa * y) / hypot(x, y);
      }
    };
    for (let c = 0; c < count; c++) {
      const any = () => c + floor(roll() * (places.length - c));
      let j = any();
      for (let k = 0; k < 6 && total < QUIET; k++) {
        const i = any();
        if (front(places[i]) > front(places[j])) j = i;
      }
      const p = places[j];
      places[j] = places[c];
      on[p] = 1 + floor(roll() * 255);
    }
    let from = 0;
    for (const b of own) {
      b.part = on.subarray(from, from + b.slots);
      from += b.slots;
    }
  };
  const raise = () => {
    boxes.length = masts.length = houses.length = tallest = 0;
    days.forEach(tower);
  };
  raise();
  // one wild day can need more windows than its tower has room for: then all windows of the city become a little smaller
  while (tallest > HIGHEST && size > 0.2) {
    size *= 0.95;
    raise();
  }
  // and where that leaves too many dark ones, the other towers don't need to be so high
  for (let k = 0; k < 4 && total > 400; k++) {
    const lit = total / boxes.reduce((n, b) => n + (b.slots ?? 0), 0);
    if (lit > 0.43) break;
    low *= max(0.7, lit / 0.45);
    raise();
  }
  // one long list of windows, and each part of a tower knows where its own begin
  const windows = new Uint8Array(boxes.reduce((s, b) => s + (b.part?.length ?? 0), 0));
  let first = 0;
  for (const b of boxes)
    if (b.part) {
      windows.set(b.part, first);
      b.first = first;
      first += b.part.length;
      b.power = b.part.reduce((s, v) => s + (v > 0), 0) / b.part.length;
      delete b.part;
    }

  // ---- what carries them: seven terraces, the plateau, the ring road, and the machine below it ----
  const ground = (r, lo, hi, kind, more) =>
    box({ kind, sides: 0, x: 0, y: 0, z: (lo + hi) / 2, hx: r, hy: r, hz: (hi - lo) / 2, ca: 1, sa: 0, ...more });
  for (let k = 0; k < 7; k++) ground(OUT - RING * k, RISE * k, RISE * (k + 1), KIND.terrace, { level: k });
  ground(IN, RISE * 7, CORE, KIND.plateau);
  ground(EDGE, -5, 0, KIND.road);
  for (const [lower, upper, lo, hi, level] of [
    [95, 97, -6.2, -5, 0],
    [90, 99, -12.5, -6.2, 1],
    [66, 84, -20, -12.5, 2],
    [60, 62, -21.4, -20, 0],
    [34, 56, -31, -21.4, 3],
    [28, 29, -32.4, -31, 0],
    [7, 24, -50, -32.4, 4],
    [1, 5, -76, -50, 5],
  ])
    ground(lower, lo, hi, KIND.hull, { level, taper: 1 - upper / lower });
  const at = (a, r, more) => box({ x: cos(a) * r, y: sin(a) * r, ca: cos(a), sa: sin(a), ...more }),
    roll = dice(login + " hull"),
    ice = [0.2, 0.72, 1];
  for (let k = 0; k < 36; k++) {
    // ribs under the road, each with a lamp
    const a = ((k + 0.5) / 36) * TAU;
    at(a, 93.5, { z: -9.6, hx: 0.55, hy: 1.5, hz: 4.6, taper: -2.6 });
    at(a, 92.5, {
      kind: KIND.light,
      z: -14.4,
      hx: 0.3,
      hy: 0.3,
      hz: 0.25,
      hue: k % 3 ? ice : [1, 0.25, 0.1],
      power: 2.6,
    });
  }
  for (let k = 0; k < 150; k++) {
    // towers that hang down into the clouds, without windows, for they are not part of the year
    const s = roll(),
      a = roll() * TAU,
      r = 10 + 74 * s ** 0.7,
      top = r > 66 ? -12 : r > 56 ? -17 : r > 34 ? -24 : -34,
      long = (5 + roll() * 17) * (1.25 - 0.75 * (r / 84)),
      w = 0.9 + roll() * 2;
    at(a, r, {
      z: top - long / 2,
      hx: w * 0.5,
      hy: w * 0.5,
      hz: long / 2 + 3,
      taper: -1,
      sides: [4, 8, 0][floor(roll() * 3)],
    });
    if (roll() < 0.55)
      at(a, r, { kind: KIND.light, z: top - long - 3.3, hx: 0.16, hy: 0.16, hz: 0.5, sides: 0, hue: ice, power: 2.5 });
  }
  for (const k of [0.09, 0.3, 0.47, 0.66, 0.86]) {
    // landing pads
    const a = -PI / 2 + k * TAU,
      r = EDGE + 8.5,
      z = -2.2 - 2.5 * roll();
    at(a, r, { kind: KIND.pad, sides: 0, z, hx: 5.6, hy: 5.6, hz: 0.45 });
    at(a, r - 0.4, { sides: 0, z: z - 2.2, hx: 1, hy: 1, hz: 1.8, taper: -2.4 });
    at(a, EDGE + 1.5, { z: z - 0.1, hx: 1.3, hy: 3.6, hz: 0.3 });
    for (const s of [-1, 1])
      at(a + (s * 1.35) / r, EDGE + 1.5, {
        kind: KIND.light,
        z: z + 0.25,
        hx: 0.06,
        hy: 3.4,
        hz: 0.06,
        hue: ice,
        power: 1.6,
      });
  }
  for (let k = 0; k < 12; k++) {
    // pylons around the core hold the light
    const a = ((k + 0.5) / 12) * TAU,
      hue = [0.3, 0.85, 1];
    at(a, 23, { z: CORE + 1.1, hx: 1.5, hy: 2.6, hz: 1.1, sides: 8, cut: 1.2 });
    at(a, 21.6, { z: CORE + 7, hx: 1, hy: 1.9, hz: 5.2, sides: 8, cut: 1.2, taper: 0.6 });
    at(a, 19.9, { kind: KIND.light, z: CORE + 6, hx: 0.14, hy: 0.14, hz: 4.6, hue, power: 3 });
    at(a, 13, { z: CORE + 0.4, hx: 2.4, hy: 0.5, hz: 0.4 });
    at(a, 12.4, { kind: KIND.light, z: CORE + 0.35, hx: 1.8, hy: 0.1, hz: 0.18, hue, power: 2.4 });
  }

  if (details) detailsOf({ login, days, total, size, houses, angle, box, marks });

  const months = strip(EDGE, 4, dense),
    names = strip(EDGE, 5, dense),
    one = total === 1;
  days.forEach(({ date }, i) => {
    if (date.endsWith("-01") && i > 6 && last - i > 9)
      months.put(MONTHS[+date.slice(5, 7) - 1], angle(i + 15), 0.4, 3.2);
  });
  for (const turn of [0, TAU / 2]) {
    names.put(login.toUpperCase(), -PI / 2 + 0.34 + turn, 1.05, 2.9);
    names.put(`${grouped(total)} CONTRIBUTION${one ? "" : "S"}`, 0.2 + turn, 1.3, 2.3);
  }
  return {
    login,
    total,
    most,
    last,
    size,
    boxes,
    masts,
    windows,
    marks: Uint8Array.from(marks),
    atlas: atlasOf(),
    months: inked(months),
    names: inked(names),
    days: days.length,
    offset: days.length ? weekday(days[last].date) : 0,
    span: { first: written(days[0].date), end: written(days[last].date) },
  };
}
