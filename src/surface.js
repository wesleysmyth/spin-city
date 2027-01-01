// What the city is made of: for a place on a prism, the light it gives off, its colour, and how well it mirrors.
import { KIND, TAU, STEP, IN, RING, OUT, EDGE, hueOf, yearAround } from "./scene.js";
import { TOP, FOOT } from "./rays.js";
import { roomsWith } from "./room.js";
import { lettersOf } from "./shelf.js";
import { facadeWith, beamWith, gableWith } from "./facade.js";
const { abs, floor, min, max, exp, atan2, hypot, PI, SQRT2, imul } = Math;
export const chance = (x, y, z) => {
  let h = (imul(x | 0, 374761393) + imul(y | 0, 668265263) + imul(z | 0, 1442695041)) | 0;
  h = imul(h ^ (h >>> 13), 1274126177);
  h = imul(h ^ (h >>> 16), 0x2c1b3c6d);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
};

export function surfaceOf(
  { columns, windows, marks, atlas, months, names, last, offset },
  { picture, now = 0, target, spread = 0 } = {},
) {
  // spread: how much wider a pixel gets with each step away from the eye
  const { KINDS, SIDES, CUT, LEVEL, ROWS, POWER, HX, HY, HZ, Z, SIGN, HUE, FACES, COLS, FIRST } = columns,
    yearAt = yearAround(last);
  // light given off (r, g, b), colour (all things are grey, a little towards blue), mirror: 0 to 1, rough: 0 for glass
  const m = { r: 0, g: 0, b: 0, base: 0, mirror: 0, rough: 0, id: -1, su: -1, sv: 0 }; // and which window it was, and where on a screen behind it
  const add = (k, r, g, b) => {
    m.r += r * k;
    m.g += g * k;
    m.b += b * k;
  };
  const letter = (s, a, z) => {
    const x = floor(((a < 0 ? a + TAU : a) / TAU) * s.wide) % s.wide,
      y = floor(z * s.dense);
    return y < 0 || y >= s.high ? 0 : s.pixels[y * s.wide + x] / 255;
  };

  const along = (q, f, spot) => {
    // how far to the side on a face, in the measures of the city
    if (f >= TOP) return spot.u * HX[q];
    if (!SIDES[q]) return spot.u * PI * HX[q];
    const a = (f / SIDES[q]) * TAU,
      half = SIDES[q] === 4 ? 1 : f & 1 ? SQRT2 - CUT[q] : CUT[q] * SQRT2 - 1;
    return spot.u * half * hypot(Math.sin(a) * HX[q], Math.cos(a) * HY[q]);
  };
  const { glyph, digit } = lettersOf(atlas),
    room = roomsWith(chance, picture, target, glyph),
    outside = facadeWith(chance, digit),
    gable = gableWith(chance, digit),
    END = { u: 1 }, // of a face
    plain = {},
    beam = beamWith(chance),
    METRE = 0.68; // a storey of most towers, in the measures of the city
  function tower(q, f, spot, fine, way, pixel) {
    const r = HUE[q * 3],
      g = HUE[q * 3 + 1],
      u = HUE[q * 3 + 2];
    if (f >= TOP) {
      // roofs: dark, with an edge of light
      m.base = 0.05;
      m.mirror = 0.06;
      m.rough = 0.25;
      const e = SIDES[q] ? max(abs(spot.u), abs(spot.v)) : hypot(spot.u, spot.v),
        w = e / spot.w;
      if (w > 0.95) add(0.55, r, g, u);
      else if (w > 0.9) m.base = 0.14;
      else if (fine && w > 0.72 && w < 0.75) m.base = 0.02;
      return;
    }
    const n = COLS[FACES[q] + f],
      rows = ROWS[q];
    m.base = 0.03;
    m.mirror = 0.1;
    m.rough = 0.08;
    if (!fine) {
      add(POWER[q] * 1.15 * (n ? 1 : 0.2), r * 0.62 + 0.38, g * 0.62 + 0.3, u * 0.62 + 0.26);
      return;
    }
    if (!n) {
      // no windows: the narrow end of a house or a bevelled edge. From afar it only catches the light
      m.base = 0.1;
      m.mirror = 0.22;
      m.rough = 0.12;
      const ch = (2 * HZ[q] * 0.975) / rows,
        size = pixel / ch,
        near = min(1, (0.035 - size) / 0.02);
      if (!(near > 0)) return;
      const half = (along(q, f, END) * spot.w) / ch;
      gable(plain, (1 - spot.u) * half, ((spot.v / 0.975 + 1) / 2) * rows, 2 * half, FIRST[FACES[q] + f], size, now);
      m.base += (plain.base - m.base) * near;
      m.mirror += (plain.mirror - m.mirror) * near;
      m.rough = plain.rough;
      add(near * plain.spill, r, g, u);
      add(near * plain.amber, 1, 0.66, 0.34);
      return;
    }
    const x = ((spot.u / 0.96 + 1) / 2) * n,
      y = ((spot.v / 0.975 + 1) / 2) * rows,
      i = floor(x),
      j = floor(y);
    const long =
        SIDES[q] === 4 || (SIDES[q] === 8 && !(f & 1))
          ? 2 *
            ((SIDES[q] === 4 ? f & 1 : (f >> 1) & 1) ? HX[q] : HY[q]) *
            (SIDES[q] === 8 ? CUT[q] * SQRT2 - 1 : 1) *
            spot.w
          : 2 * PI * HX[q] * spot.w,
      cw = (long * 0.96) / n,
      ch = (2 * HZ[q] * 0.975) / rows;
    if (i < 0 || i >= n || j < 0 || j >= rows) {
      // the posts at the corners, and the beams at the top and the bottom
      m.base = 0.085;
      m.mirror = 0.14;
      const size = pixel / ch,
        near = min(1, (0.014 - size) / 0.008);
      if (near <= 0) return;
      const post = i < 0 || i >= n,
        wide = post ? (long * 0.02) / ch : (HZ[q] * 0.025) / ch;
      m.base +=
        (beam(
          post ? ((abs(spot.u) - 0.96) / 0.04) * wide : ((abs(spot.v) - 0.975) / 0.025) * wide,
          post ? y : (x * cw) / ch,
          wide,
          0.085,
          q,
          size,
        ) -
          m.base) *
        near;
      return;
    }
    const fx = x - i,
      fy = y - j;
    const id = FIRST[FACES[q] + f] + j * n + i,
      w = windows[id];
    if (fx < 0.1 || fx > 0.9 || fy < 0.14 || fy > 0.88) {
      if (fy < 0.06) m.base = 0.014;
      else if (fx < 0.05 || fx > 0.95) m.base = 0.06;
      const size = pixel / ch,
        near = min(1, (0.014 - size) / 0.008);
      if (near <= 0) return;
      outside(plain, (1 - fx) * (cw / ch), fy, cw / ch, id, id - j * n, n - i, j + 1, w ? 1 : 0, size);
      m.base += (plain.base - m.base) * near;
      m.mirror += (plain.mirror - m.mirror) * near;
      m.rough = plain.rough; // the light of the room on its frame, and paint
      add(near * plain.spill * plain.base * 3, r * 0.5 + 0.44, g * 0.5 + 0.43, u * 0.5 + 0.44);
      add(near * plain.amber * 0.07, 1, 0.5, 0.06);
      return;
    }
    if (!w) {
      // nobody there: dark glass, drawn curtains, or a blind
      const k = chance(id, 1, 31),
        near = pixel < ((2 * HZ[q]) / rows) * 0.03,
        low = 0.14 + 0.74 * (1 - 0.35 - 0.65 * chance(id, 2, 31));
      m.base = 0.008;
      m.mirror = 0.2;
      m.rough = 0;
      add(0.01, r, g, u);
      if (k < 0.3) {
        m.base = near
          ? 0.045 + 0.035 * Math.sin(fx * 70 + 0.5 * Math.sin(fy * 4 + k * 40)) + (abs(fx - 0.5) < 0.012 ? -0.03 : 0)
          : 0.045;
        m.mirror = 0.07;
      } else if (k < 0.65 && fy > low) {
        m.base = near ? ((fy * 34) % 1 < 0.62 ? 0.075 : 0.012) : 0.05;
        m.mirror = 0.07;
      }
      return;
    }
    // somebody is at home: brighter below the ceiling, some with a blind half down, most in the colour of the season, some in white
    const inside = min(1, max(0, 2.4 - (pixel / cw) * 6));
    if (inside > 0) {
      // near enough to look inside. Seen from outside, u runs from right to left
      const l = 1 / (hypot(spot.nx, spot.ny) || 1),
        gh = ch * 0.74,
        ahead = -(way[0] * spot.nx + way[1] * spot.ny) * l,
        away = min(1, max(0, ((ahead * pixel) / spread / gh - 0.05) / 0.75)),
        veil = away * away * (3 - 2 * away); // whoever stands right at the glass sees neither a mirror image nor the light of the street on it
      room(
        id,
        1 - (fx - 0.1) / 0.8,
        (fy - 0.14) / 0.74,
        (way[1] * spot.nx - way[0] * spot.ny) * l,
        way[2],
        ahead,
        (cw * 0.8) / gh,
        r,
        g,
        u,
        m,
        now,
        0,
        pixel / gh,
        spread,
      );
      m.id = id;
      const k = 1.25 * inside;
      m.r *= k;
      m.g *= k;
      m.b *= k;
      m.mirror = 0.05 * veil;
      m.base *= veil;
      m.rough = 0;
      if (inside === 1) return;
    }
    const white = w % 5 === 0 ? 0.62 : w % 5 === 1 ? 0.3 : 0.1,
      strong =
        (0.9 + ((w & 31) / 31) ** 2 * 2.1) *
        (0.55 + 0.6 * fy) *
        (w % 7 === 0 && fy > 0.55 ? 0.4 : 1) *
        (0.82 + 0.18 * (1 - abs(fx * 2 - 1)));
    add(strong * (1 - inside), r * (1 - white) + white, g * (1 - white) + 0.86 * white, u * (1 - white) + 0.74 * white);
    m.mirror = 0.04;
    m.rough = 0;
  }

  // the date on a tower: every letter has a square of its own, from top to bottom. The names on the walls have a plate for each letter
  function sign(q, f, spot) {
    if (LEVEL[q]) {
      m.base = 0.035;
      m.mirror = 0.05;
      if (f === 1) {
        const px = floor((marks[SIGN[q]] + min(0.99, (1 - spot.u) / 2)) * atlas.wide),
          py = floor(((1 + spot.v) / 2) * atlas.high * 0.999),
          ink = atlas.pixels[py * atlas.all + px] / 255;
        add(ink * 1.9, HUE[q * 3] * 0.6 + 0.4, HUE[q * 3 + 1] * 0.6 + 0.4, HUE[q * 3 + 2] * 0.6 + 0.4);
      }
      return;
    }
    const r = HUE[q * 3],
      g = HUE[q * 3 + 1],
      u = HUE[q * 3 + 2];
    m.base = 0.03;
    if (f > 3 || f & 1) {
      add(0.8, r, g, u);
      return;
    }
    const y = ((1 - spot.v) / 2) * ROWS[q],
      j = min(ROWS[q] - 1, floor(y)),
      x = (1 - spot.u) / 2,
      c = marks[SIGN[q] + j],
      px = floor((c + x) * atlas.wide),
      py = floor((1 - (y - j)) * atlas.high * 0.999);
    const ink = atlas.pixels[py * atlas.all + min(atlas.all - 1, px)] / 255,
      edge = abs(spot.u) > 0.93 || abs(spot.v) > 1 - (0.05 / ROWS[q]) * 2.5;
    add(ink * 2.6, r * 0.6 + 0.4, g * 0.6 + 0.4, u * 0.6 + 0.4);
    if (edge) add(1.1, r, g, u);
    else add(0.05, r, g, u);
  }

  function terrace(q, f, r, a, z) {
    const t = yearAt(a),
      gap = t < 0 || t > 1,
      h = hueOf(gap ? (t > 1 ? 1 : 0) : t);
    if (f !== TOP) {
      // the step down to the next one
      const down = Z[q] + HZ[q] - z;
      m.base = 0.06;
      m.mirror = 0.16;
      m.rough = 0.12;
      if (down < 0.28) add(1.7, h[0], h[1], h[2]);
      else {
        const c = (a * HX[q]) / 1.7,
          e = c - floor(c);
        if (e < 0.05) m.base = 0.016;
        else if (down > 1.3 && down < 1.38) m.base = 0.018;
      }
      return;
    }
    m.base = 0.03;
    m.mirror = 0.16;
    m.rough = 0.035; // streets between the weeks, and lines like those on a circuit board
    const k = LEVEL[q],
      out = HX[q] - r;
    if (out < 0.16) {
      add(1.5, h[0], h[1], h[2]);
      return;
    }
    const day = 6 - k,
      week = 7 * STEP,
      shift = (((day - offset) % 7) - 7) % 7,
      p = (a - (-PI / 2 + 4 * STEP - shift * STEP)) / week,
      c = floor(p),
      road = (p - c - 0.5) * week * r;
    if (gap) {
      m.base = 0.024;
      m.mirror = 0.3;
      return;
    }
    if (abs(road) < 0.05) {
      const s = out * 0.9 + chance(c, k, 9) * 9;
      add(chance(floor(s), c, k) > 0.5 ? 1.35 : 0.25, h[0], h[1], h[2]);
      return;
    }
    if (out > 0.72 && out < 0.79) {
      add(0.6, h[0], h[1], h[2]);
      return;
    }
    // the building plot of each day: a quiet one stays empty, but it is there
    const side = 3.5 * STEP * r - abs(road),
      lane = side - 3.5 * STEP * r * 0.2,
      v = abs(out - 4.15) - 2.9;
    if (lane > 0 && v < 0 && (lane < 0.05 || v > -0.05)) {
      add(0.3, h[0], h[1], h[2]);
      return;
    }
    if (lane < 0 && chance(c * 5 + floor(road * 2), floor(out * 2), k) > 0.978) add(0.6, h[0], h[1], h[2]);
  }

  function road(f, r, a, z, fine) {
    if (f !== TOP) {
      // the rim, with the names
      const up = z + 5,
        down = -z,
        c = (a * EDGE) / 6.5,
        e = c - floor(c);
      m.base = 0.05 + 0.03 * chance(floor(c), 3, 1);
      m.mirror = 0.2;
      m.rough = 0.1;
      const w = fine ? letter(names, a, up - 0.1) : 0;
      if (w > 0) {
        add(2.3 * w, 0.8, 0.95, 1);
        return;
      }
      if (down < 0.16) add(2.1, 0.35, 0.85, 1);
      else if (up < 0.12) add(1.5, 1, 0.3, 0.12);
      else if (e < 0.014) m.base = 0.012;
      return;
    }
    const t = yearAt(a),
      h = hueOf(t > 1 ? 1 : t < 0 ? 0 : t);
    m.base = 0.03;
    m.mirror = 0.22;
    m.rough = 0.03;
    const w = fine ? letter(months, a, 13.2 - (r - OUT)) : 0;
    if (w > 0) {
      add(2 * w, h[0] * 0.55 + 0.45, h[1] * 0.55 + 0.45, h[2] * 0.55 + 0.45);
      return;
    }
    if (r > EDGE - 0.35) {
      add(1.6, 0.35, 0.85, 1);
      return;
    }
    const l = (r - OUT - 0.6) / 1.25,
      lane = floor(l),
      e = l - lane;
    if (lane >= 0 && lane < 6) {
      if (e < 0.03) add(0.16, 0.3, 0.65, 1);
    } else if (r > EDGE - 5.9 && r < EDGE - 5.78) add(1, h[0], h[1], h[2]);
    else {
      const c = (a / TAU) * 360,
        d = c - floor(c);
      if (r > EDGE - 0.9 && d < 0.1) m.base = 0.1;
    }
  }

  function plateau(r, a) {
    // rings and spokes of a machine around the core
    m.base = 0.04;
    m.mirror = 0.2;
    m.rough = 0.05;
    const e = r % 4.5;
    if (abs(r - 27.6) < 0.16 || abs(r - 16.4) < 0.12) add(2, 0.25, 0.85, 1);
    else if (e < 0.06) m.base = 0.012;
    const s = (a / TAU) * 48,
      c = floor(s),
      f = ((s - c - 0.5) * TAU * r) / 48;
    if (r < 16 && r > 5 && abs(f) < 0.07) add(1.5 * exp(-(r - 5) / 7) + 0.3, 0.2, 0.75, 1);
    if (r < 5) add(3.2 * exp((-r * r) / 9), 0.45, 0.9, 1);
  }

  function hull(level, f, r, a, spot) {
    // plates, grooves and lines of light; nothing that could be taken for a window
    if (level === 0) {
      m.base = 0.03;
      add(f === FOOT ? 0 : 1, 0.12, 0.6, 1);
      return;
    }
    const plates = [0, 72, 48, 36, 18, 6][level],
      c = (a / TAU) * plates,
      i = floor(c),
      e = ((c - i) * TAU * r) / plates,
      v = (spot.v + 1) / 2,
      rows = level === 1 ? 2 : 3,
      j = floor(v * rows),
      d = v * rows - j;
    m.base = 0.035 + 0.05 * chance(i, j, level + 20);
    m.mirror = 0.18;
    m.rough = 0.14;
    if (f !== 0) {
      m.base = 0.03;
      return;
    }
    if (e < 0.1 || d < 0.035) {
      m.base = 0.008;
      m.mirror = 0.05;
      return;
    }
    if (v > 0.975) {
      add(1.1, 1, 0.34, 0.08);
      return;
    }
    if (i % 6 === 0 && e > 0.5 && e < 0.68) add(1.4 * v * v + 0.1, 0.2, 0.72, 1);
    else if (chance(i * 7 + floor(e * 1.7), floor(v * rows * 6), level) > 0.9) m.base *= 1.9;
  }

  function pad(f, spot) {
    m.base = 0.05;
    m.mirror = 0.14;
    m.rough = 0.1;
    if (f !== TOP) {
      if (f === 0) add(0.9, 0.25, 0.75, 1);
      return;
    }
    const r = hypot(spot.u, spot.v),
      a = (atan2(spot.v, spot.u) / TAU) * 24,
      e = a - floor(a);
    if (r > 0.9 && r < 0.94) add(1.5, 1, 0.62, 0.2);
    else if (r > 0.52 && r < 0.56) add(1.1, 0.9, 0.95, 1);
    else if (r > 0.66 && r < 0.84 && e < 0.12) add(1.3, 0.25, 0.8, 1);
    else if (
      r < 0.4 &&
      (abs(abs(spot.u) - 0.16) < 0.035 || (abs(spot.v) < 0.03 && abs(spot.u) < 0.16)) &&
      abs(spot.v) < 0.26
    )
      add(1.3, 0.9, 0.95, 1);
  }

  // way: where the eye looks, pixel: how wide a pixel is there
  return function surface(q, f, x, y, z, spot, fine, way, pixel) {
    const kind = KINDS[q];
    m.r = m.g = m.b = 0;
    m.id = m.su = -1;
    m.base = 0.04;
    m.mirror = 0.1;
    m.rough = 0.15;
    if (kind === KIND.tower) tower(q, f, spot, fine, way, pixel);
    else if (kind === KIND.light) {
      m.base = 0.08;
      m.mirror = 0.02;
      let k = POWER[q];
      if (pixel < 0.03) {
        // strips of light are made of panes, seen from near
        const s = along(q, f, spot) / 0.62,
          i = floor(s),
          edge = f >= TOP ? 0 : spot.v;
        k *= s - i < 0.04 ? 0.25 : (0.78 + 0.3 * chance(i, q, 41)) * (1 - 0.45 * edge ** 4);
      }
      add(k, HUE[q * 3] * 0.85 + 0.15, HUE[q * 3 + 1] * 0.85 + 0.15, HUE[q * 3 + 2] * 0.85 + 0.15);
    } else if (kind === KIND.metal) {
      m.base = 0.07 + 0.06 * chance(q, 1, 1);
      m.mirror = 0.16;
      m.rough = 0.16;
      if (pixel < 0.03 && min(HX[q], HY[q], HZ[q]) > 0.12) {
        // plates with seams between them
        const a = along(q, f, spot),
          b = f >= TOP ? spot.v * HY[q] : spot.v * HZ[q],
          j = floor(b * 2.9),
          i = floor(a * 1.7 + chance(j, q, 5)),
          e = a * 1.7 + chance(j, q, 5) - i,
          d = b * 2.9 - j;
        m.base *= e < 0.03 || d < 0.045 ? 0.3 : 0.75 + 0.55 * chance(i, j, q);
        if (chance(i, j, q + 9) > 0.93 && e > 0.3 && e < 0.7 && d > 0.3 && d < 0.6) m.base *= 0.35;
      } else if (pixel < 0.01 && f < TOP) {
        // a beam, lying or standing
        spot.u += 1;
        const half = along(q, f, spot) - along(q, f, { u: spot.u - 1 });
        spot.u -= 1;
        const lies = HZ[q] < half,
          e = lies ? spot.v * HZ[q] + HZ[q] : along(q, f, spot) + half,
          wide = 2 * min(HZ[q], half);
        if (wide > 0.04) {
          const near = min(1, (0.01 - pixel) / 0.005);
          m.base +=
            (beam(
              e / METRE,
              (lies ? along(q, f, spot) : spot.v * HZ[q]) / METRE,
              wide / METRE,
              m.base,
              q,
              pixel / METRE,
            ) -
              m.base) *
            near;
        }
      }
    } else if (kind === KIND.leaf) {
      const c = chance(floor(x * 11), floor(y * 11), floor(z * 11));
      m.base = 0.03 + 0.05 * c;
      m.mirror = 0;
      add((0.05 + 0.3 * c * c) * (f === FOOT ? 1.5 : 1), HUE[q * 3], HUE[q * 3 + 1], HUE[q * 3 + 2]);
    } else if (kind === KIND.folk) {
      m.base = 0.1;
      m.mirror = 0;
      add(0.09, HUE[q * 3], HUE[q * 3 + 1], HUE[q * 3 + 2]);
    } else if (kind === KIND.lawn) {
      const c = chance(floor(x * 7), floor(y * 7), 3);
      m.base = 0.03 + 0.03 * c;
      m.mirror = 0.01;
      add(0.02 + 0.05 * c * c, HUE[q * 3], HUE[q * 3 + 1] * 0.8 + 0.2, HUE[q * 3 + 2]);
    } else if (kind === KIND.water) {
      m.base = 0.006;
      m.mirror = 0.5;
      m.rough = 0.02;
      add(0.05, HUE[q * 3], HUE[q * 3 + 1], HUE[q * 3 + 2]);
    } else if (kind === KIND.sign) sign(q, f, spot);
    else if (kind === KIND.pad) pad(f, spot);
    else {
      const r = hypot(x, y),
        a = atan2(y, x);
      if (kind === KIND.terrace) terrace(q, f, r, a, z);
      else if (kind === KIND.road) road(f, r, a, z, fine);
      else if (kind === KIND.plateau) {
        if (r < IN) plateau(r, a);
      } else hull(LEVEL[q], f, r, a, spot);
    }
    return m;
  };
}
