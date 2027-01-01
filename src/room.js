// A room behind a lit window, and in it the one who made this contribution. Nothing is stored: everything follows from the number of the window.
// The room is measured in heights of its window (about 2.4 m). x runs across, y upwards, z away from the glass. page/shaders.js has the same room for graphics cards.
import { shelvesWith, title, ROW } from "./shelf.js";
const { abs, min, max, hypot, floor, sqrt, sin, exp, PI } = Math;
export const DEEP = 1.3,
  SIDE = 0.14,
  TOP = 1.06,
  LAMP = [0.9, 0.62]; // the room is a little wider and higher than the glass
const WOOD = 1,
  DARK = 2,
  CLOTH = 3,
  SKIN = 4,
  HAIR = 5,
  SCREEN = 6,
  BULB = 7,
  LEAF = 8,
  CUP = 9,
  CAT = 10,
  JEANS = 11,
  PAPER = 12,
  PEN = 13,
  DUCK = 14,
  SHADE = 15,
  KEYS = 16;

const box = (x, y, z, a, b, c) => {
  const p = abs(x) - a,
    q = abs(y) - b,
    r = abs(z) - c,
    u = max(p, 0),
    v = max(q, 0),
    w = max(r, 0);
  return sqrt(u * u + v * v + w * w) + min(max(p, q, r), 0);
};
const limb = (x, y, z, ax, ay, az, bx, by, bz, r) => {
  const px = x - ax,
    py = y - ay,
    pz = z - az,
    dx = bx - ax,
    dy = by - ay,
    dz = bz - az,
    h = min(1, max(0, (px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz))),
    u = px - dx * h,
    v = py - dy * h,
    w = pz - dz * h;
  return sqrt(u * u + v * v + w * w) - r;
};
const egg = (x, y, z, a, b, c) => {
  const u = x / a,
    v = y / b,
    w = z / c;
  return (sqrt(u * u + v * v + w * w) - 1) * min(a, b, c);
};
const leaf = (x, y, z, a, b, c, drop) => {
  const u = x / a,
    v = (y + drop * x * x) / b,
    w = z / c,
    k = sqrt(u * u + v * v + w * w),
    g = sqrt((u / a) ** 2 + (v / b) ** 2 + (w / c) ** 2) + 1e-6;
  return (k * (k - 1)) / g;
}; // thin and bent, so the way to it is measured with more care

// What is on the screen of somebody who has got up: the city itself. picture: { rgb, wide, high } if it is there already, otherwise a quick sketch
export const HIGH = 0.103,
  WIDE = (HIGH * 16) / 9; // half the size of what is lit on a screen
function cityOn(chance, picture, x, y, o) {
  if (picture) {
    const { rgb, wide, high } = picture,
      u = min(wide - 1.001, max(0, x * wide - 0.5)),
      v = min(high - 1.001, max(0, y * high - 0.5)),
      i = floor(u),
      j = floor(v),
      a = u - i,
      b = v - j,
      p = (j * wide + i) * 3,
      q = p + wide * 3,
      at = (c) =>
        (((rgb[p + c] * (1 - a) + rgb[p + 3 + c] * a) * (1 - b) + (rgb[q + c] * (1 - a) + rgb[q + 3 + c] * a) * b) /
          255) **
          2.2 *
        0.6;
    o.r = at(0);
    o.g = at(1);
    o.b = at(2);
    return;
  }
  const up = 1 - y,
    hill = (x - 0.6) / 0.17,
    tall = 0.24 + 0.6 * exp(-hill * hill) * (0.4 + 0.6 * chance(floor(x * 70), 3, 4)),
    gold = x > 0.52;
  if (abs(x - 0.56) < 0.27 && up > 0.2 && up < tall) {
    const lit = chance(floor(x * 210), floor(y * 118), 5) > 0.45 ? 1 : 0.12;
    o.r = lit * (gold ? 1.1 : 0.15);
    o.g = lit * (gold ? 0.72 : 0.8);
    o.b = lit * (gold ? 0.3 : 0.75);
  } else if (hypot((x - 0.56) / 0.33, (up - 0.19) / 0.07) < 1) {
    o.r = 0.07;
    o.g = 0.1;
    o.b = 0.16;
  } else if (hypot((x - 0.76) * 1.78, up - 0.84) < 0.33) {
    o.r = 0.42;
    o.g = 0.3;
    o.b = 0.62;
  } else {
    o.r = 0.1 + 0.1 * (1 - up);
    o.g = 0.07 + 0.1 * (1 - up);
    o.b = 0.3 + 0.2 * (1 - up);
  }
}

// host: the window one flies into. Whoever lives there gets up and waves
// glyph: how much ink a letter has at a place, for the titles of the books
export function roomsWith(chance, picture, host = -1, glyph = () => 0) {
  const shelves = shelvesWith(chance, glyph, title),
    paint = {};
  let gone = 0,
    duck = false,
    reads = false,
    id = 0,
    like = 1,
    time = 0,
    who = 0,
    sx = 0,
    sz = 0,
    ct = 1,
    st = 0,
    plant = 0,
    px = 0,
    m = 0,
    best = 9,
    up = 0,
    waves = false,
    cat = false,
    cloth = 0.5; // cloth: under 0.3 there are curtains, over 0.9 a blind
  const h = (n) => chance(id, n, 77),
    near = (d, k) => {
      if (d < best) {
        best = d;
        m = k;
      }
    };
  // who = 0 sits at the desk, 1 stands at the window, 2 is a cat
  function enter(window, wide, now) {
    id = window;
    like = wide;
    time = now;
    const mine = id === host,
      k = mine ? 0.9 : h(5),
      t = h(6);
    who = k < 0.84 ? 0 : k < 0.95 ? 1 : 2;
    waves = mine || h(9) < 0.5;
    cat = who === 2 || (!mine && h(10) < 0.07);
    cloth = mine ? 0.5 : h(22);
    if (who === 1 && cloth > 0.9) cloth = 0.5; // nobody looks out through a blind
    const way = who || like < 0.85 || t < 0.36 ? 0 : t < 0.68 ? 1 : -1;
    ct = way ? 0 : 1;
    st = way; // which way the desk stands: to the back, to the right, to the left
    sx = like * (0.5 + (who ? (h(1) < 0.5 ? -0.16 : 0.16) : way ? 0 : (h(1) - 0.5) * 0.3)) - way * 0.24;
    sz = who ? 0.72 : way ? 0.52 + 0.16 * h(2) : 0.42;
    gone = who ? (h(1) < 0.5 ? -0.3 : 0.3) : 0;
    duck = h(23) < 0.4;
    reads = h(24) < 0.45;
    plant = h(7) < 0.5 ? 1 : 0;
    px = h(8) < 0.5 === way > 0 ? 0.02 : like - 0.02;
    up = sin(now * 7 + id);
  }
  function things(x, y, z) {
    best = 9;
    const u = (x - sx) * ct - (z - sz) * st,
      w = (x - sx) * st + (z - sz) * ct,
      s = abs(u),
      k = u < 0 ? -1 : 1;
    // the desk with a screen, a keyboard and a mug, and the chair
    const c = u - gone,
      desk = box(u, y - 0.32, w - 0.3, who ? 0.44 : 0.36, 0.34, 0.5),
      sits = who === 0 ? box(u, y - 0.33, w - 0.1, 0.16, 0.36, 0.24) : 9;
    if (desk >= 0.12)
      near(desk, DARK); // from afar only the way to all of it, or a ray would step right over it
    else {
      near(box(u, y - 0.3, w - 0.42, 0.34, 0.012, 0.17), WOOD);
      near(box(s - 0.32, y - 0.15, w - 0.42, 0.012, 0.15, 0.15), DARK);
      near(box(u, y - 0.495, w - 0.5, 0.188, 0.108, 0.008) - 0.004, SCREEN);
      near(box(u, y - 0.35, w - 0.51, 0.02, 0.05, 0.01), DARK);
      near(box(u, y - 0.316, w - 0.5, 0.07, 0.004, 0.045), DARK);
      near(box(u, y - 0.317, w - 0.335, 0.1, 0.005, 0.034), KEYS);
      near(max(hypot(u - 0.24, w - 0.36) - 0.019, abs(y - 0.335) - 0.024), CUP);
      near(egg(u - 0.15, y - 0.318, w - 0.335, 0.016, 0.01, 0.024), DARK);
      near(box(u + 0.2, y - 0.314, w - 0.35, 0.05, 0.002, 0.07), PAPER);
      near(max(hypot(u + 0.27, w - 0.47) - 0.016, abs(y - 0.335) - 0.022), DARK);
      near(limb(u, y, w, -0.272, 0.33, 0.47, -0.285, 0.395, 0.475, 0.0035), PEN);
      near(limb(u, y, w, -0.266, 0.33, 0.47, -0.255, 0.39, 0.46, 0.0035), PEN);
      if (duck) {
        near(egg(u - 0.1, y - 0.624, w - 0.5, 0.024, 0.017, 0.016), DUCK);
        near(egg(u - 0.086, y - 0.647, w - 0.5, 0.013, 0.013, 0.012), DUCK);
      } // it listens when a program doesn't work
      if (reads) {
        near(max(hypot(u - 0.3, w - 0.5) - 0.03, abs(y - 0.317) - 0.005), DARK);
        near(limb(u, y, w, 0.3, 0.32, 0.5, 0.31, 0.5, 0.52, 0.005), DARK);
        near(limb(u, y, w, 0.31, 0.5, 0.52, 0.27, 0.58, 0.42, 0.005), DARK);
        near(egg(u - 0.265, y - 0.575, w - 0.405, 0.03, 0.018, 0.03), SHADE);
      }
      near(box(c, y - 0.2, w, 0.085, 0.014, 0.085) - 0.01, DARK);
      near(box(c, y - 0.37, w + 0.105, 0.075, 0.1, 0.006) - 0.012, DARK);
      near(limb(c, y, w, 0, 0.03, 0, 0, 0.2, 0, 0.011), DARK);
      {
        const a = abs(c);
        near(limb(a, y, w, 0.108, 0.285, -0.04, 0.108, 0.285, 0.045, 0.009), DARK);
        near(limb(a, y, w, 0.108, 0.28, 0, 0.08, 0.2, 0, 0.006), DARK);
      }
      near(box(c, y - 0.02, w, 0.1, 0.006, 0.012) - 0.004, DARK);
      near(box(c, y - 0.02, w, 0.012, 0.006, 0.1) - 0.004, DARK); // who gets up pushes it aside
    }
    if (sits >= 0.1) near(sits, CLOTH);
    else {
      // somebody types
      const nod = 0.004 * up,
        hand = 0.342 + 0.006 * sin(time * 11 + id + k * 1.7);
      near(egg(u, y - 0.345, w + 0.01, 0.085, 0.145, 0.06), CLOTH);
      near(limb(s, y, w, 0.05, 0.445, 0, 0.075, 0.435, 0, 0.034), CLOTH);
      near(limb(u, y, w, 0, 0.46, 0.005, 0, 0.52, 0.015, 0.02), SKIN);
      near(limb(s, y, w, 0.098, 0.43, 0.005, 0.118, 0.325, 0.09, 0.024), CLOTH);
      near(limb(s, y, w, 0.118, 0.325, 0.09, 0.05, hand, 0.27, 0.018), h(12) < 0.5 ? SKIN : CLOTH);
      near(egg(s - 0.045, y - hand, w - 0.3, 0.02, 0.011, 0.03), SKIN);
      head(u, y - 0.575 - nod, w - 0.022);
      near(limb(s, y, w, 0.045, 0.235, 0.02, 0.055, 0.235, 0.2, 0.036), JEANS);
      near(limb(s, y, w, 0.055, 0.235, 0.2, 0.055, 0.04, 0.22, 0.027), JEANS);
      near(egg(s - 0.055, y - 0.018, w - 0.25, 0.024, 0.018, 0.05), CUP);
    }
    if (who === 1) {
      // somebody looks out, and some of them have seen you
      const X = x - like * (h(1) < 0.5 ? 0.66 : 0.34),
        Z = 0.2 - z,
        S = abs(X),
        a = waves ? 1 : 0,
        far = box(X, y - 0.4, Z, 0.2, 0.42, 0.1);
      if (far < 0.08) {
        const wide = 0.074 + 0.1 * max(0, y - 0.4),
          thick = 0.056 - 0.25 * max(0, y - 0.52),
          sleeve = h(12) < 0.5 ? SKIN : CLOTH;
        near(limb(S, y, Z, 0.041, 0.36, 0, 0.049, 0.2, 0.004, 0.036), JEANS);
        near(limb(S, y, Z, 0.049, 0.2, 0.004, 0.052, 0.055, 0, 0.029), JEANS);
        near(egg(X, y - 0.375, Z, 0.08, 0.05, 0.054), JEANS);
        near(egg(S - 0.054, y - 0.02, Z - 0.026, 0.027, 0.021, 0.055), CUP);
        near(box(S - 0.054, y - 0.005, Z - 0.026, 0.018, 0.003, 0.044) - 0.006, DARK);
        near(max((hypot(X / wide, Z / thick) - 1) * thick * 0.9, 0.378 - y, y - 0.606), CLOTH);
        near(limb(S, y, Z, 0.05, 0.595, 0, 0.078, 0.582, 0, 0.032), CLOTH);
        near(limb(S, y, Z, 0.014, 0.628, 0, 0.06, 0.604, 0, 0.018), CLOTH);
        near(limb(X, y, Z, 0, 0.6, 0, 0, 0.67, 0.005, 0.021), SKIN);
        head(X, y - 0.73, Z);
        near(limb(X, y, Z, -0.1, 0.58, 0, -0.125, 0.45, 0.012, 0.025), CLOTH);
        near(limb(X, y, Z, -0.125, 0.45, 0.012, -0.122, 0.345, 0.03, 0.018), sleeve);
        near(egg(X + 0.121, y - 0.314, Z - 0.036, 0.013, 0.028, 0.019), SKIN);
        near(limb(X, y, Z, -0.113, 0.335, 0.046, -0.108, 0.31, 0.054, 0.006), SKIN);
        if (waves) {
          const sway = 0.035 * sin(time * 6 + id);
          near(limb(X, y, Z, 0.1, 0.58, 0, 0.165, 0.5, 0.03, 0.025), CLOTH);
          near(limb(X, y, Z, 0.165, 0.5, 0.03, 0.175 + sway, 0.635, 0.05, 0.0185), sleeve);
          hand(X - 0.177 - sway * 1.3, y - 0.668, Z - 0.053);
        } else {
          near(limb(X, y, Z, 0.1, 0.58, 0, 0.13, 0.46, 0.02, 0.025), CLOTH);
          near(limb(X, y, Z, 0.13, 0.46, 0.02, 0.06, 0.5, 0.09, 0.0185), sleeve);
          near(egg(X - 0.05, y - 0.508, Z - 0.094, 0.018, 0.02, 0.014), SKIN);
          near(max(hypot(X - 0.035, Z - 0.1) - 0.02, abs(y - 0.515) - 0.026), CUP);
        }
      } else near(far, CLOTH);
    }
    if (cat) {
      // a cat on the sill
      const X = x - like * (0.25 + 0.5 * h(1)),
        Z = 0.1 - z,
        S = abs(X),
        far = box(X - 0.03, y - 0.13, Z, 0.13, 0.15, 0.08);
      if (far < 0.06) {
        near(egg(X, y - 0.085, Z + 0.012, 0.056, 0.09, 0.06), CAT);
        near(egg(S - 0.022, y - 0.045, Z - 0.035, 0.014, 0.05, 0.016), CAT);
        near(egg(X, y - 0.196, Z - 0.012, 0.046, 0.04, 0.04), CAT);
        near(limb(S, y, Z, 0.027, 0.222, -0.012, 0.034, 0.248, -0.012, 0.008), CAT);
        const q = 0.03 * sin(time * 1.6 + id);
        near(limb(X, y, Z, 0.04, 0.014, 0.03, 0.12, 0.016, 0.01, 0.012), CAT);
        near(limb(X, y, Z, 0.12, 0.016, 0.01, 0.145, 0.06 + q, 0, 0.011), CAT);
      } else near(far, CAT);
    }
    const green = plant ? hypot(x - px, z - 1.08) - 0.2 : 9;
    if (green >= 0.1) near(green, LEAF);
    else {
      const X = abs(x - px),
        Z = abs(z - 1.08),
        r = hypot(X, Z);
      near(max(r - 0.05 - 0.15 * y, abs(y - 0.07) - 0.07), CUP);
      near(limb(X, y, Z, 0, 0.14, 0, 0.03, 0.42, 0.02, 0.008), WOOD);
      near(limb(X, y, Z, 0.03, 0.42, 0.02, 0.012, 0.66, 0.01, 0.006), WOOD);
      near(leaf(X - 0.095, y - 0.44, Z - 0.022, 0.088, 0.007, 0.034, 3), LEAF);
      near(leaf(Z - 0.088, y - 0.5, X - 0.022, 0.078, 0.007, 0.032, 3.2), LEAF);
      near(leaf(X - 0.08, y - 0.575, Z - 0.022, 0.074, 0.007, 0.03, 3.5), LEAF);
      near(leaf(Z - 0.068, y - 0.64, X - 0.022, 0.06, 0.006, 0.026, 4), LEAF);
      near(leaf(y - 0.75, X - 0.012, Z - 0.012, 0.075, 0.006, 0.026, 2), LEAF);
    }
    near(egg(x - like / 2, y - LAMP[0], z - LAMP[1], 0.06, 0.042, 0.06), BULB);
    near(limb(x, y, z, like / 2, LAMP[0], LAMP[1], like / 2, 1.1, LAMP[1], 0.004), DARK);
    return best;
  }
  function hand(x, y, z) {
    // the palm towards the glass, the thumb towards the head
    const far = hypot(x, y - 0.014, z) - 0.06;
    if (far > 0.02) {
      near(far, SKIN);
      return;
    }
    near(egg(x, y, z, 0.0195, 0.023, 0.009), SKIN);
    near(limb(x, y, z, -0.0145, 0.012, 0, -0.025, 0.046, 0.002, 0.0048), SKIN);
    near(limb(x, y, z, -0.005, 0.014, 0, -0.0085, 0.055, 0.002, 0.005), SKIN);
    near(limb(x, y, z, 0.005, 0.014, 0, 0.0085, 0.053, 0.002, 0.005), SKIN);
    near(limb(x, y, z, 0.0145, 0.01, 0, 0.024, 0.042, 0.002, 0.0045), SKIN);
    near(limb(x, y, z, -0.012, -0.006, 0.002, -0.034, 0.016, 0.006, 0.0055), SKIN);
  }
  function head(u, y, w) {
    const far = hypot(u, y, w) - 0.118;
    if (far > 0.03) {
      near(far, SKIN);
      return;
    }
    near(egg(u, y, w, 0.046, 0.057, 0.052), SKIN);
    near(egg(u, y + 0.028, w - 0.01, 0.034, 0.035, 0.038), SKIN);
    near(egg(u, y + 0.007, w - 0.05, 0.0075, 0.011, 0.01), SKIN);
    near(egg(abs(u) - 0.046, y + 0.003, w, 0.007, 0.013, 0.009), SKIN);
    const long = h(13);
    near(max(egg(u, y - 0.012, w + 0.008, 0.053, 0.06, 0.058), (w - 0.022) * 0.8 - (y - 0.018) * 0.6), HAIR);
    if (long < 0.4) near(egg(u, y + 0.03, w + 0.035, 0.05, 0.075, 0.026), HAIR);
    else if (long < 0.55) near(egg(u, y - 0.068, w + 0.02, 0.024, 0.022, 0.024), HAIR);
    else if (long < 0.7)
      near(
        max(egg(u, y - 0.018, w + 0.008, 0.064, 0.066, 0.064), (w - 0.026) * 0.8 - (y - 0.022) * 0.6) +
          0.0022 * sin(u * 110) * sin(y * 110) * sin(w * 110),
        HAIR,
      );
    if (h(14) < 0.3) {
      near(box(abs(u) - 0.052, y, w, 0.007, 0.018, 0.016) - 0.005, DARK);
      near(max(abs(hypot(u, y) - 0.064) - 0.005, abs(w) - 0.007, -y), DARK);
    }
  }

  // x and y: where on the glass, from 0 to 1. d: the way one looks, in heights of the window. The light goes into o.r, o.g, o.b
  // oz: how far behind the glass the eye already is. size: how wide a pixel is at the glass, and spread: how much wider with each step
  // o.su and o.sv: where on the screen with the city the eye arrives, from 0 to 1
  function room(window, x, y, dx, dy, dz, wide, r, g, b, o, now = 0, oz = 0, size = 0.002, spread = 0) {
    let cr, cg, cb;
    enter(window, wide, now);
    const l = 1 / (hypot(dx, dy, dz) || 1),
      vx = dx * l,
      vy = dy * l,
      vz = max(1e-3, dz * l),
      ox = x * like,
      oy = y;
    const hair = (k) => {
      const q = h(17);
      cr = cr * (1 - k) + k * (q < 0.45 ? 0.05 : q < 0.7 ? 0.26 : q < 0.85 ? 0.75 : q < 0.93 ? 0.6 : 0.55);
      cg = cg * (1 - k) + k * (q < 0.45 ? 0.035 : q < 0.7 ? 0.14 : q < 0.85 ? 0.52 : q < 0.93 ? 0.2 : 0.55);
      cb = cb * (1 - k) + k * (q < 0.45 ? 0.03 : q < 0.7 ? 0.07 : q < 0.85 ? 0.24 : q < 0.93 ? 0.08 : 0.6);
    };
    const face = (x, y) => {
      // eyes that blink, brows, a mouth; some wear a beard or glasses
      const a = abs(x),
        ex = a - 0.018,
        ey = y - 0.004,
        lid = hypot(ex / 0.0088, ey / 0.0064),
        iris = hypot(ex, ey),
        q = h(29),
        laughs = waves && who === 1,
        shut = (now * 0.3 + id * 0.37) % 1 < 0.035,
        blush = hypot(a - 0.028, (y + 0.014) * 1.2) < 0.009;
      if (blush) {
        cg *= 0.88;
        cb *= 0.88;
      }
      const open = laughs && a < 0.0185 && y < -0.022 + x * x * 5 && y > -0.0365 + x * x * 42;
      if (h(28) < 0.2 && (y < -0.013 - 0.9 * max(0, 0.02 - a) || (a < 0.017 && abs(y + 0.0175) < 0.0032))) hair(0.8);
      if (open) {
        if (y > -0.0275 + x * x * 5) cr = cg = cb = 0.92;
        else {
          cr = 0.35;
          cg = 0.05;
          cb = 0.07;
        }
      } else if (!laughs && a < 0.016 && abs(y + 0.027 - x * x * 9) < 0.0021) {
        cr = 0.45;
        cg = 0.12;
        cb = 0.12;
      }
      if (shut) {
        if (abs(ey + 0.002 - ex * ex * 30) < 0.0012 && abs(ex) < 0.0088) cr = cg = cb = 0.05;
      } else if (lid < 1) {
        cr = cg = cb = 0.92;
        if (iris < 0.0023) cr = cg = cb = 0.015;
        else if (iris < 0.0047) {
          cr = q < 0.6 ? 0.2 : 0.12;
          cg = q < 0.6 ? 0.1 : q < 0.8 ? 0.35 : 0.3;
          cb = q < 0.6 ? 0.04 : q < 0.8 ? 0.6 : 0.14;
        }
        if (hypot(x - (x < 0 ? -0.018 : 0.018) - 0.0016, ey - 0.0019) < 0.0011) cr = cg = cb = 1.6;
      } else if (lid < 1.28 && ey > 0) cr = cg = cb = 0.05;
      if (abs(y - 0.0172 + ex * ex * 20) < 0.0017 && abs(ex) < 0.0115) hair(0.9);
      if (
        h(27) < 0.28 &&
        (abs(iris - 0.0128) < 0.0013 ||
          (a < 0.0055 && abs(ey - 0.002) < 0.0011) ||
          (a > 0.03 && abs(ey - 0.002) < 0.0012))
      )
        cr = cg = cb = 0.04;
    };
    const books = (x, y, wide, bays, rows, bare) => {
      shelves(paint, x, y, wide, bays, rows, bare, vx / vz, vy / vz, id, size + spread * t);
      if (paint.red >= 0) {
        cr = paint.red;
        cg = paint.green;
        cb = paint.blue;
      } else {
        cr *= 0.72;
        cg *= 0.72;
        cb *= 0.72;
      }
    };
    const tx = (vx > 0 ? like + SIDE - ox : -SIDE - ox) / (vx || 1e-9),
      ty = (vy > 0 ? TOP - oy : -oy) / (vy || 1e-9),
      tz = (DEEP - oz) / vz,
      end = min(tx, ty, tz);
    let t = 0.004,
      hit = false;
    for (let i = 0; i < 64 && t < end; i++) {
      const d = things(ox + vx * t, oy + vy * t, oz + vz * t);
      if (d < 0.0016) {
        hit = true;
        break;
      }
      t += max(0.002, d * 0.9);
    }
    if (!hit) t = end;
    const X = ox + vx * t,
      Y = oy + vy * t,
      Z = oz + vz * t,
      warm = h(3),
      wr = r * 0.55 + 0.45 * (warm < 0.5 ? 1 : 0.62),
      wg = g * 0.55 + 0.45 * (warm < 0.5 ? 0.8 : 0.74),
      wb = b * 0.55 + 0.45 * (warm < 0.5 ? 0.6 : 0.95);
    cr = cg = cb = 0;
    let nx = 0,
      ny = 0,
      nz = 0,
      glow = 0;
    if (hit) {
      const kind = m,
        e = 0.003,
        c = things(X, Y, Z);
      nx = things(X + e, Y, Z) - c;
      ny = things(X, Y + e, Z) - c;
      nz = things(X, Y, Z + e) - c;
      const q = 1 / (hypot(nx, ny, nz) || 1);
      nx *= q;
      ny *= q;
      nz *= q;
      const u = (X - sx) * ct - (Z - sz) * st,
        w = (X - sx) * st + (Z - sz) * ct,
        tone = h(15),
        pick = h(16);
      if (kind === WOOD) {
        const v = w + 0.012 * sin(u * 9 + id) + 0.006 * sin(u * 23),
          s =
            0.86 +
            0.1 * sin(v * 260 + 2.5 * sin(v * 47)) +
            0.12 *
              (chance(floor(u * 14), floor(w * 700), 74) - 0.5) *
              min(1, max(0, 0.0015 / (size + spread * t) - 0.4));
        cr = 0.44 * s;
        cg = 0.25 * s;
        cb = 0.12 * s;
      } else if (kind === DARK) {
        cr = 0.07;
        cg = 0.075;
        cb = 0.1;
        const c = abs(u - gone);
        if (abs(w + 0.105) < 0.03 && abs(Y - 0.37) < 0.115) {
          const s =
            c > 0.079 || abs(Y - 0.37) > 0.102
              ? 1.5
              : 0.95 -
                0.55 *
                  min(1, max(0, 0.003 / (size + spread * t) - 0.4)) *
                  (hypot(((c * 150) % 1) - 0.5, ((Y * 150 + (floor(c * 150) & 1) * 0.5) % 1) - 0.5) < 0.3 ? 1 : -0.3);
          cr *= s;
          cg *= s;
          cb *= s;
        }
      } // the back of the chair is woven
      else if (kind === CLOTH) {
        const q = pick * 6;
        cr = q < 1 ? 0.75 : q < 2 ? 0.12 : q < 3 ? 0.9 : q < 4 ? 0.2 : q < 5 ? 0.55 : 0.85;
        cg = q < 1 ? 0.16 : q < 2 ? 0.35 : q < 3 ? 0.62 : q < 4 ? 0.55 : q < 5 ? 0.3 : 0.85;
        cb = q < 1 ? 0.2 : q < 2 ? 0.7 : q < 3 ? 0.16 : q < 4 ? 0.42 : q < 5 ? 0.75 : 0.88;
        if (tone < 0.3 && (Y * 40) % 1 < 0.45) {
          cr *= 0.45;
          cg *= 0.45;
          cb *= 0.5;
        }
        const fold = 0.93 + 0.07 * sin(Y * 75 + 2 * sin(X * 55));
        cr *= fold;
        cg *= fold;
        cb *= fold;
        if (who === 1) {
          const fx = X - like * (h(1) < 0.5 ? 0.66 : 0.34),
            fy = Y - 0.53,
            ink =
              tone < 0.3 || Z > 0.19
                ? false
                : tone < 0.6
                  ? hypot(fx, fy) < 0.016 || abs(hypot(fx * 0.9 + fy * 0.4, fy * 2.2 - fx * 0.7) - 0.03) < 0.0024
                  : tone < 0.8 &&
                    abs(fy) < 0.019 &&
                    (abs(abs(fx) - 0.034 + abs(fy)) < 0.0035 || abs(fx - fy * 0.45) < 0.003);
          if (ink) {
            cr = 0.2 + 0.75 * (cr < 0.6);
            cg = 0.2 + 0.7 * (cr > 0.6);
            cb = cr > 0.6 ? 0.8 : 0.25;
          }
          if (Y < 0.384 || (hypot(fx, Z - 0.2) < 0.036 && Y > 0.618)) {
            cr *= 0.6;
            cg *= 0.6;
            cb *= 0.6;
          }
        }
      } // a print, the hem and the collar
      else if (kind === SKIN) {
        cr = 0.92 - 0.6 * tone;
        cg = 0.66 - 0.46 * tone;
        cb = 0.52 - 0.4 * tone;
        const fx = who === 1 ? X - like * (h(1) < 0.5 ? 0.66 : 0.34) : u,
          fy = Y - (who === 1 ? 0.73 : 0.575),
          fz = who === 1 ? 0.2 - Z : w - 0.022;
        if (fz > 0.012 && fy > -0.066 && fy < 0.05) face(fx, fy);
      } else if (kind === HAIR) {
        hair(1);
        const s = 0.88 + 0.12 * sin(X * 420 + Z * 260 + 3 * sin(Y * 45));
        cr *= s;
        cg *= s;
        cb *= s;
      } else if (kind === LEAF) {
        const X1 = abs(X - px),
          Z1 = abs(Z - 1.08),
          along = Y > 0.66 ? Y - 0.66 : X1 > Z1 ? X1 : Z1,
          off = Y > 0.66 ? min(X1, Z1) : X1 > Z1 ? abs(Z1 - 0.022) : abs(X1 - 0.022),
          rib = off < 0.0016,
          vein = abs(((along - off * 0.8) * 62) % 1) < 0.1,
          s = rib ? 2 : vein ? 1.45 : 0.9 + 0.2 * chance(floor(along * 62), X > px ? 1 : 2, id);
        cr = 0.05 * s + (rib ? 0.1 : 0);
        cg = 0.25 * s;
        cb = 0.09 * s;
      } else if (kind === JEANS) {
        cr = 0.1 + 0.12 * pick;
        cg = 0.13 + 0.1 * pick;
        cb = 0.26;
      } else if (kind === CAT) {
        const q = h(18),
          s = sin(Y * 90 + X * 20) > 0.3 ? 0.55 : 1;
        cr = q < 0.35 ? 0.04 : q < 0.7 ? 0.85 * s : 0.8;
        cg = q < 0.35 ? 0.04 : q < 0.7 ? 0.45 * s : 0.78;
        cb = q < 0.35 ? 0.05 : q < 0.7 ? 0.16 * s : 0.74;
        const fx = X - like * (0.25 + 0.5 * h(1)),
          fy = Y - 0.2;
        if (0.1 - Z > 0.04 && hypot(abs(fx) - 0.017, fy) < 0.0075) {
          cr = 0.5;
          cg = 1.6;
          cb = 0.4;
          glow = 0.5;
        }
      } else if (kind === BULB) {
        cr = 1;
        cg = 0.86;
        cb = 0.64;
        glow = 3.2;
      } else if (kind === SHADE) {
        cr = 1;
        cg = 0.78;
        cb = 0.45;
        glow = 1.3;
      } else if (kind === DUCK) {
        cr = 1;
        cg = 0.74;
        cb = 0.08;
        if (u > 0.0965 && Y > 0.64) {
          cg = 0.32;
          cb = 0.03;
        }
        if (hypot(u - 0.089, Y - 0.651) < 0.0028) cr = cg = cb = 0.02;
      } else if (kind === PEN) {
        cr = u < -0.27 ? 0.9 : 0.1;
        cg = 0.25;
        cb = u < -0.27 ? 0.15 : 0.85;
      } else if (kind === PAPER) {
        const s =
          (w * 75) % 1 < 0.22 && abs(u + 0.2) < 0.038 && chance(floor(u * 130), floor(w * 75), id) > 0.3 ? 0.35 : 0.9;
        cr = s;
        cg = s;
        cb = min(0.9, s * 1.25);
      } else if (kind === KEYS) {
        const s = ((u + 0.1) * 75) % 1 < 0.84 && ((w - 0.3) * 72) % 1 < 0.84 ? 0.75 : 0.16;
        cr = s;
        cg = s * 0.98;
        cb = s * (pick < 0.5 ? 0.9 : 1.05);
      } else if (kind === 0) {
        cr = cg = cb = 0.5;
      } else if (kind === CUP) {
        cr = 0.8;
        cg = 0.8;
        cb = 0.84;
        if (pick < 0.5) {
          cr = 0.85;
          cg = 0.3;
          cb = 0.25;
        }
        if (Y > 0.313 && Y < 0.36 && hypot(u - 0.24, w - 0.36) < 0.022) {
          if (abs(Y - 0.329) < 0.0045) {
            cr = pick < 0.5 ? 0.9 : 0.1;
            cg = pick < 0.5 ? 0.85 : 0.35;
            cb = pick < 0.5 ? 0.75 : 0.6;
          }
          if (ny > 0.7) {
            cr = 0.1;
            cg = 0.05;
            cb = 0.03;
          }
        }
      } // a stripe, and coffee
      else {
        // the screen: what one writes there, line by line
        cr = cg = cb = 0.05;
        if (w < 0.497 && hypot(u - 0.172, Y - 0.3895) < 0.0013) {
          cr = 0.3;
          cg = 1.5;
          cb = 0.6;
          glow = 1;
        } else if (w < 0.497 && abs(u) < 0.011 && abs(Y - 0.3895) < 0.0011) cr = cg = cb = 0.4;
        if (w < 0.497 && abs(u) < WIDE && abs(Y - 0.495) < HIGH)
          if (who) {
            o.su = (u / WIDE + 1) / 2;
            o.sv = (1 - (Y - 0.495) / HIGH) / 2;
            cityOn(chance, picture, o.su, o.sv, o);
            cr = o.r;
            cg = o.g;
            cb = o.b;
            glow = 1;
          } else {
            const row = floor((0.598 - Y) * 78),
              a = (u + 0.18) / 0.36,
              scroll = row + floor(now * 0.7 + id * 3),
              indent = 0.05 + 0.06 * floor(3 * chance(scroll, id, 5)),
              long = indent + 0.15 + 0.6 * chance(scroll, id, 6),
              word = floor(a * 11),
              c = chance(scroll, word, id),
              on =
                ((0.598 - Y) * 78) % 1 < 0.55 &&
                a > indent &&
                a < long &&
                chance(floor(a * 42), scroll, id) > 0.16 &&
                chance(scroll, id, 8) > 0.14;
            glow = 1;
            if (h(19) < 0.2) {
              const i = floor(a * 17),
                j = floor((0.58 - Y) / 0.02),
                lit = j >= 0 && j < 7 && (a * 17) % 1 < 0.78 && ((0.58 - Y) / 0.02) % 1 < 0.78 ? chance(i, j, id) : -1;
              cr = lit < 0 ? 0.03 : 0.06 + 0.1 * lit;
              cg = lit < 0 ? 0.05 : 0.12 + 1.5 * lit * lit;
              cb = lit < 0 ? 0.08 : 0.12 + 0.5 * lit;
            } // or a year, as a field of little squares
            else if (on) {
              cr = c < 0.3 ? 1.5 : c < 0.55 ? 0.35 : c < 0.8 ? 1.2 : 0.5;
              cg = c < 0.3 ? 0.5 : c < 0.55 ? 1.2 : c < 0.8 ? 1.25 : 1.4;
              cb = c < 0.3 ? 0.9 : c < 0.55 ? 1.5 : c < 0.8 ? 1.3 : 0.6;
            } else {
              cr = 0.05;
              cg = 0.09;
              cb = 0.17;
            }
          }
      }
    } else if (t === tz) {
      // the back wall
      nz = -1;
      cr = wr * 0.62;
      cg = wg * 0.62;
      cb = wb * 0.62;
      const a = (X + SIDE) / (like + 2 * SIDE),
        q = h(4),
        skin = h(25);
      if (skin < 0.35) {
        const row = floor(Y * 34),
          s = (X * 13 + (row & 1) * 0.5) % 1,
          c = 0.78 + 0.34 * chance(floor(X * 13 + (row & 1) * 0.5), row, id);
        if ((Y * 34) % 1 < 0.13 || (s + 1) % 1 < 0.05) {
          cr *= 1.12;
          cg *= 1.12;
          cb *= 1.12;
        } else {
          cr *= c;
          cg *= c * 0.86;
          cb *= c * 0.76;
        }
      } // bricks
      else if (skin < 0.7) {
        const s = abs(((X * 9 + 40) % 1) - 0.5),
          c = Y < 0.3 ? (s > 0.46 ? 0.62 : 0.8) : abs(Y - 0.31) < 0.01 ? 1.25 : s < 0.25 ? 0.93 : 1;
        cr *= c;
        cg *= c;
        cb *= c;
      } // panels below, stripes above
      if (Y < 0.035) {
        cr *= 0.5;
        cg *= 0.5;
        cb *= 0.5;
      } else if (q < 0.5) {
        const all = like + 2 * SIDE,
          long = all * 0.88;
        if (a > 0.06 && a < 0.94 && Y < 0.035 + 5 * ROW + 0.016)
          books((a - 0.06) * all, Y - 0.035, long, max(1, floor(long / 0.55 + 0.5)), 5, false);
      } else if (q < 0.86) {
        if (st || h(26) >= 0.75) {
          const fx = X - like * (0.3 + 0.4 * h(20)),
            fy = Y - 0.68,
            big = 0.15;
          if (abs(fx) < big * 1.35 && abs(fy) < big) {
            if (abs(fx) > big * 1.27 || abs(fy) > big * 0.91) {
              cr = cg = cb = 0.05;
            } else if (q < 0.68) {
              const d = hypot(fx, fy),
                ring = abs(hypot(fx * 0.55 + fy * 0.25, fy * 1.9 - fx * 0.5) - 0.085);
              cr = 0.08;
              cg = 0.06;
              cb = 0.2;
              if (d < 0.062) {
                const s = 0.7 + 0.3 * sin(fy * 90);
                cr = 0.95 * s;
                cg = 0.55 * s;
                cb = 0.6 * s;
              }
              if (ring < 0.008) {
                cr = 0.95;
                cg = 0.85;
                cb = 0.7;
              }
            } else {
              const i = floor((fx + 0.2) * 52),
                j = floor((fy + 0.07) * 52),
                c =
                  j >= 0 && j < 7 && ((fx + 0.2) * 52) % 1 < 0.75 && ((fy + 0.07) * 52) % 1 < 0.75
                    ? chance(i, j, id)
                    : -1;
              cr = c < 0 ? 0.9 : 0.75 * (1 - c);
              cg = c < 0 ? 0.9 : 0.9 - 0.45 * c;
              cb = c < 0 ? 0.88 : 0.75 * (1 - c);
            }
          }
        }
      } else if (abs(X - like * 0.3) < 0.17 && Y < 0.86) {
        const fx = abs(X - like * 0.3);
        cr = 0.4;
        cg = 0.25;
        cb = 0.15;
        if (fx > 0.155 || Y > 0.845) {
          cr = cg = cb = 0.75;
        } else if (abs(fx - 0.075) < 0.05 && (abs(Y - 0.62) < 0.15 || abs(Y - 0.24) < 0.16)) {
          cr *= 0.75;
          cg *= 0.75;
          cb *= 0.75;
        }
      }
      if (!st && q >= 0.5 && q < 0.86) {
        // what somebody puts up over the desk: a shelf, photographs, or a string of lights. And notes beside the screen
        const x1 = X - sx,
          over = h(26),
          c = floor(x1 / 0.09 + 50),
          e = (x1 / 0.09 + 50) % 1,
          side = abs(x1);
        if (over < 0.4) {
          if (side < 0.34 && Y > 0.735 && Y < 0.91) books(x1 + 0.34, Y - 0.735, 0.68, 1, 1, true);
        } else if (over < 0.75) {
          const j = floor((Y - 0.66) / 0.115),
            f = ((Y - 0.66) / 0.115) % 1;
          if (side < 0.36 && j >= 0 && j < 3 && chance(c, j, id) > 0.22 && e > 0.1 && e < 0.9 && f > 0.08 && f < 0.94) {
            const in_ = e > 0.17 && e < 0.83 && f > 0.27 && f < 0.87,
              k = chance(c, j, id + 1),
              hill = 0.45 + 0.14 * sin(e * 9 + k * 20);
            cr = cg = 0.86;
            cb = 0.82;
            if (in_) {
              const low = f < hill,
                sun = hypot(e - 0.3 - 0.4 * k, (f - 0.72) * 1.2) < 0.07;
              cr = sun ? 1 : low ? 0.1 + 0.3 * k : 0.35 + 0.5 * k;
              cg = sun ? 0.85 : low ? 0.3 : 0.5;
              cb = sun ? 0.5 : low ? 0.25 + 0.2 * k : 0.8 - 0.4 * k;
            }
          }
        } else {
          const line = 0.86 - 0.05 * abs(sin(x1 * 7));
          if (side < 0.5) {
            if (abs(Y - line) < 0.0025) cr = cg = cb = 0.1;
            const i = floor(x1 * 17 + 50),
              d = hypot(((x1 * 17 + 50) % 1) - 0.5, (Y - line + 0.016) * 17);
            if (d < 0.17) {
              const k = i % 3;
              cr = k === 1 ? 0.4 : 1;
              cg = k === 2 ? 0.45 : 0.8;
              cb = k === 1 ? 1 : 0.4;
              glow = 1.6;
            }
          }
        }
        if (side > 0.22 && side < 0.36 && Y > 0.4 && Y < 0.62) {
          const i = floor(side / 0.047),
            j = floor(Y / 0.055),
            f = (side / 0.047) % 1,
            v = (Y / 0.055) % 1,
            k = chance(i, j + (x1 < 0 ? 40 : 0), id);
          if (k > 0.45 && f > 0.1 && f < 0.9 && v > 0.1 && v < 0.9) {
            const s = v > 0.25 && v < 0.75 && (v * 8) % 1 < 0.35 && f > 0.2 && f < 0.5 + k * 0.35 ? 0.4 : 1;
            cr = s * (k < 0.8 ? 0.95 : 0.5);
            cg = s * (k < 0.62 ? 0.85 : k < 0.8 ? 0.5 : 0.85);
            cb = s * (k < 0.62 ? 0.3 : k < 0.8 ? 0.65 : 0.95);
          }
        }
      }
    } else if (t === ty) {
      ny = vy > 0 ? -1 : 1;
      if (ny > 0) {
        const plank = floor(X * 11),
          s = 0.75 + 0.35 * chance(plank, floor(Z * 2.3 + chance(plank, 1, id) * 3), id),
          e = (X * 11) % 1;
        const grain =
          1 +
          0.3 *
            min(1, max(0, 0.002 / (size + spread * t) - 0.3)) *
            (chance(floor(X * 420), floor(Z * 7 + plank * 0.37), 75) - 0.5) +
          0.05 * sin(X * 260 + 5 * sin(Z * 5 + plank));
        cr = 0.42 * s * grain;
        cg = 0.27 * s * grain;
        cb = 0.17 * s * grain;
        if (e < 0.05) {
          cr *= 0.5;
          cg *= 0.5;
          cb *= 0.5;
        }
        const d = hypot((X - like * 0.5) / 0.48, (Z - 0.6) / 0.4);
        if (d < 1 && h(21) < 0.6) {
          const k = d > 0.9 || (d > 0.55 && d < 0.62) ? 1.5 : 0.8;
          cr = r * 0.5 * k + 0.05;
          cg = g * 0.5 * k + 0.05;
          cb = b * 0.5 * k + 0.05;
        }
      } else {
        cr = cg = cb = 0.72;
      }
    } else {
      nx = vx > 0 ? -1 : 1;
      cr = wr * 0.6;
      cg = wg * 0.6;
      cb = wb * 0.6;
      if (Y < 0.035) {
        cr *= 0.5;
        cg *= 0.5;
        cb *= 0.5;
      }
      const q = h(30),
        a = (Z - 0.66) * (vx > 0 ? -1 : 1),
        b = Y - 0.7,
        far = hypot(a, b); // a clock, or a poster, or a board full of plans
      if (q < 0.35) {
        if (far < 0.085) {
          const turn = Math.atan2(a, b) / (2 * PI) + 1,
            big = h(31) + now / 3600,
            long = (((turn - big) % 1) + 1) % 1,
            short = (((turn - big / 12 - h(32)) % 1) + 1) % 1,
            tick = ((turn * 12 + 0.5) % 1) - 0.5;
          cr = cg = cb = 0.9;
          if (far > 0.077) cr = cg = cb = 0.08;
          else if (
            (far > 0.062 && abs(tick) < 0.07) ||
            (far < 0.06 && min(long, 1 - long) * far * 6.3 < 0.0024) ||
            (far < 0.04 && min(short, 1 - short) * far * 6.3 < 0.0034) ||
            far < 0.006
          )
            cr = cg = cb = 0.06;
        }
      } else if (q < 0.7) {
        if (abs(a) < 0.13 && abs(b) < 0.18) {
          cr = cg = cb = 0.88;
          if (abs(a) < 0.115 && abs(b) < 0.165) {
            const k = h(31),
              hill = -0.05 + 0.035 * sin(a * 30 + k * 9),
              sun = hypot(a - 0.03, b - 0.05) < 0.045,
              tall = 0.11 * chance(floor(a * 60 + 50), 2, id);
            cr = sun ? 1 : 0.95 - 0.5 * k - b;
            cg = sun ? 0.9 : 0.45 + b;
            cb = sun ? 0.6 : 0.4 + 0.5 * k;
            if (b < hill + tall * 0.9) {
              cr = 0.14;
              cg = 0.1;
              cb = 0.3;
              if (chance(floor(a * 180 + 90), floor(b * 120 + 90), id) > 0.72 && b > hill - 0.05) {
                cr = 1;
                cg = 0.8;
                cb = 0.4;
              }
            }
          }
        }
      } else if (abs(a) < 0.24 && abs(b) < 0.16) {
        cr = cg = cb = 0.85;
        if (abs(a) > 0.232 || abs(b) > 0.152) cr = cg = cb = 0.35;
        else {
          const i = floor((a + 0.24) / 0.096),
            j = floor((b + 0.16) / 0.08),
            x = ((a + 0.24) / 0.096) % 1,
            y = ((b + 0.16) / 0.08) % 1,
            k = chance(i, j, id + 9);
          if (k > 0.4 && x > 0.12 && x < 0.88 && y > 0.18 && y < 0.82) {
            const edge = x < 0.17 || x > 0.83 || y < 0.24 || y > 0.76;
            if (edge || ((y * 7) % 1 < 0.3 && x < 0.3 + k * 0.5)) {
              cr = k < 0.6 ? 0.1 : k < 0.8 ? 0.8 : 0.1;
              cg = k < 0.6 ? 0.25 : k < 0.8 ? 0.15 : 0.5;
              cb = k < 0.6 ? 0.8 : k < 0.8 ? 0.15 : 0.25;
            }
          } else if (k > 0.4 && abs(y - 0.5) < 0.03) cr = cg = cb = 0.2;
        }
      }
    }
    if (glow > 0.9) {
      o.r = cr * glow;
      o.g = cg * glow;
      o.b = cb * glow;
    } else {
      // the lamp, the glow of the screen, and shade where things stand close together
      const Lx = like / 2 - X,
        Ly = LAMP[0] - 0.05 - Y,
        Lz = LAMP[1] - Z,
        d2 = Lx * Lx + Ly * Ly + Lz * Lz,
        L = 1 / sqrt(d2),
        lamp = (0.3 + 0.7 * max(0, (nx * Lx + ny * Ly + nz * Lz) * L)) * (2.1 / (1 + 3.2 * d2));
      const qx = sx + 0.5 * st - X,
        qy = 0.495 - Y,
        qz = sz + 0.5 * ct - Z,
        q2 = qx * qx + qy * qy + qz * qz,
        Q = 1 / sqrt(q2 + 1e-4),
        face = max(0, (qx * st + qz * ct) * Q),
        cool = who === 0 ? max(0, (nx * qx + ny * qy + nz * qz) * Q) * face * (0.14 / (0.05 + q2)) : 0;
      const shade =
          min(1, max(0.25, things(X + nx * 0.07, Y + ny * 0.07, Z + nz * 0.07) / 0.07)) *
          (0.55 + 0.45 * min(1, max(0, things(X + Lx * L * 0.2, Y + Ly * L * 0.2, Z + Lz * L * 0.2) / 0.09))),
        all = 0.26 + lamp;
      o.r = cr * (all * 1.06 * shade + cool * 0.45) + cr * glow;
      o.g = cg * (all * 0.96 * shade + cool * 0.8) + cg * glow;
      o.b = cb * (all * 0.84 * shade + cool * 1.15) + cb * glow;
    }
    const k = oz ? 0.5 : cloth;
    if (k < 0.3) {
      const edge = 0.1 + 0.25 * k,
        f = min(x, 1 - x);
      if (f < edge) {
        const fold = 0.5 + 0.3 * sin(x * like * 110 + 2 * sin(y * 3));
        o.r = o.r * 0.04 + (r * 0.6 + 0.35) * fold;
        o.g = o.g * 0.04 + (g * 0.6 + 0.35) * fold;
        o.b = o.b * 0.04 + (b * 0.6 + 0.35) * fold;
      }
    } // curtains
    else if (k > 0.9 && y > 0.6) {
      const s = (y * 26) % 1 < 0.55 ? 1 : 0.15;
      o.r = o.r * (1 - s) + 0.6 * s * (r * 0.5 + 0.4);
      o.g = o.g * (1 - s) + 0.6 * s * (g * 0.5 + 0.4);
      o.b = o.b * (1 - s) + 0.6 * s * (b * 0.5 + 0.4);
    } // a blind
    return who;
  }
  // who lives behind a window and where the screen stands, in the measures of the room
  room.guest = (window, wide) => {
    enter(window, wide, 0);
    return {
      who,
      waves,
      cat,
      cloth,
      open: cloth >= 0.3 && cloth <= 0.9,
      duck,
      books: h(4) < 0.5,
      hung: h(4) >= 0.5 && h(4) < 0.86 && h(26) < 0.75,
      screen: [sx + 0.488 * st, 0.495, sz + 0.488 * ct],
    };
  };
  room.host = (window) => {
    host = window;
    return room;
  };
  return room;
}
