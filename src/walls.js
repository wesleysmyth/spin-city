// What hangs on the walls. Every terrace carries the name of its weekday, and around the names is all that a city needs to run:
// doors, balconies, stairs, pipes and hanging gardens, and on the rim the docks for the small ships.
import { KIND, TAU, RING, OUT, EDGE, RISE, GATE, dice, hueOf, yearAround, grouped } from "./scene.js";
import { widthOf } from "./letters.js";
const { PI, min, max, abs, round, floor } = Math;
const DAYS = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"],
  ICE = [0.3, 0.82, 1],
  WARM = [1, 0.62, 0.28],
  RED = [1, 0.14, 0.08];

export function wallsOf({ login, total, last, m, box, place, light, person, letters }) {
  const roll = dice(login + " walls"),
    between = (a, b) => a + (b - a) * roll(),
    pick = (list) => list[floor(roll() * list.length)],
    yearAt = yearAround(last),
    hueAt = (a) => hueOf(min(1, max(0, yearAt(a)))),
    pipe = { sides: 0 };
  const ring = (r, z, high, extra) =>
    box({
      kind: KIND.metal,
      sides: 0,
      x: 0,
      y: 0,
      z: z + high / 2,
      hx: r,
      hy: r,
      hz: high / 2,
      ca: 1,
      sa: 0,
      ...extra,
    });
  const apart = (a, b) => {
    const d = (a - b) / TAU;
    return abs(d - round(d)) * TAU;
  };
  // letters side by side on a wall, each on a plate of its own, so that they follow the curve
  const write = (text, a, r, z, size, hue) => {
    const w = size * 0.8;
    Array.from(text).forEach((c, i) => {
      if (c !== " ")
        place(a + ((i - (text.length - 1) / 2) * w * 1.02) / r, r, z)(0, 0.06, 0, w / 2, 0.03, size, {
          kind: KIND.sign,
          level: 1,
          hue,
          first: letters(c),
          rows: 1,
        });
    });
    return (text.length * w * 0.51 + 0.25) / r;
  };
  const plant = (put, x, y, top, hue) => {
    const long = between(0.25, 0.8);
    put(x, y, top - long, 0.05, 0.05, long, {
      kind: KIND.leaf,
      hue: hue.map((v, c) => v * 0.6 + [0.02, 0.3, 0.1][c] * roll()),
      sides: 0,
      taper: -between(1, 2.4),
    });
  };
  const rail = (put, x, y, low, half) => {
    put(x, y, low + 1.02 * m, half, 0.012, 0.03);
    put(x, y, low + 0.55 * m, half, 0.008, 0.02);
    for (let k = -3; k <= 3; k++) put(x + (half * k) / 3, y, low, 0.012, 0.012, 1.05 * m);
  };
  const door = (put, x, low, hue) => {
    put(x, 0.03, low, 0.62 * m, 0.04, 2.5 * m);
    put(x, 0.05, low, 0.45 * m, 0.04, 2.2 * m, { kind: KIND.folk, hue: hue.map((v) => v * 0.25) });
    put(x, 0.1, low + 2.5 * m, 0.7 * m, 0.09, 0.05);
    put(x, 0.09, low + 2.42 * m, 0.5 * m, 0.03, 0.04, light(WARM, 2.2));
  };

  const LOW = [
      // what stands at the foot of a wall
      (put, a, r, z, hue) => {
        for (const x of [-0.8, 0.5]) {
          door(put, x, 0, hue);
          if (roll() < 0.6) person(a + (x + between(-0.2, 0.2)) / r, r + between(0.2, 0.4), z);
        }
      },
      (put, a, r, z, hue) => {
        for (let k = 0; k < 7; k++)
          put(
            between(-1.2, 1.2),
            between(0.14, 0.3),
            0,
            between(0.5, 0.9) * m,
            between(0.4, 0.6) * m,
            between(0.5, 1.5) * m,
            roll() < 0.5 ? { kind: KIND.folk, hue: pick([hue, ICE, WARM, RED]).map((v) => v * 0.5) } : {},
          );
      },
      (put, a, r, z) => {
        put(0, 0.05, 0, 1.1, 0.06, 3.6 * m);
        for (let k = 0; k < 9; k++) put(0, 0.12, (0.1 + k * 0.36) * m, 1, 0.02, 0.26 * m);
        put(0, 0.14, 3.55 * m, 1.05, 0.05, 0.06, light(RED, 1.1));
        person(a + 0.4 / r, r + 0.35, z);
      },
      (put, a, r, z, hue) => {
        put(-0.5, 0.25, 0.4 * m, 0.45, 0.22 * m, 0.08 * m);
        for (const x of [-0.85, -0.15]) put(x, 0.25, 0, 0.03, 0.2 * m, 0.42 * m);
        person(a - 0.4 / r, r + 0.42, z);
        put(0.7, 0.24, 0, 0.5 * m, 0.5 * m, 0.55 * m, pipe);
        for (let k = 0; k < 4; k++)
          put(0.7 + between(-0.05, 0.05), 0.24 + between(-0.05, 0.05), 0.5 * m, 0.09, 0.09, between(0.5, 1.6) * m, {
            kind: KIND.leaf,
            hue,
            sides: 0,
            taper: 0.8,
          });
      },
    ],
    MIDDLE = [
      // what hangs halfway up
      (put) => {
        for (const x of [-0.75, 0, 0.75]) {
          put(x, 0.04, 1.15, 0.31, 0.05, 0.5);
          for (let k = 0; k < 6; k++) put(x, 0.1, 1.19 + k * 0.075, 0.27, 0.025, 0.03);
        }
      },
      (put) => {
        for (let k = 0; k < 5; k++) {
          const x = -1.1 + k * 0.55;
          put(x, 0.12, 1.2, 0.18, 0.1, 0.27);
          put(x, 0.23, 1.24, 0.14, 0.01, 0.19);
          put(x + 0.14, 0.05, 0, 0.02, 0.02, 1.2, pipe);
        }
        put(0, 0.06, 1.55, 1.35, 0.04, 0.05);
      },
      (put) => {
        for (let k = 0; k < 9; k++)
          put(
            between(-1.1, 1.1),
            0.02,
            between(0.95, 1.8),
            between(0.12, 0.45),
            between(0.03, 0.07),
            between(0.1, 0.5),
          );
      },
      (put, a, r, z, hue) => {
        put(0, 0.24, 1.15, 1.25, 0.24, 0.05);
        rail(put, 0, 0.47, 1.2, 1.24);
        for (const x of [-0.7, 0.7]) door(put, x, 1.2, hue);
        for (const x of [-1.1, 0, 1.1]) put(x, 0.14, 0.95, 0.03, 0.12, 0.2, { taper: -0.5 });
        for (let k = 0; k < 3; k++) person(a + between(-1.1, 1.1) / r, r + between(0.2, 0.38), z + 1.2);
        plant(put, between(-1, 1), 0.47, 1.2, hue);
        plant(put, between(-1, 1), 0.47, 1.2, hue);
      },
      (put) => {
        for (let k = 0; k < 5; k++) put(-0.9 + k * 0.17, 0.09, 0, 0.055, 0.055, 2.7, pipe);
        put(-0.56, 0.1, 1.3, 0.52, 0.1, 0.07);
        put(-0.56, 0.1, 2.1, 0.52, 0.1, 0.07);
        put(0.65, 0.22, 0.95, 0.24, 0.2, 1.1, pipe);
        put(0.65, 0.22, 2.05, 0.2, 0.17, 0.09, pipe);
        for (const q of [1.1, 1.8]) put(0.65, 0.22, q, 0.26, 0.22, 0.04, pipe);
      },
      (put, a, r, z) => {
        for (const x of [-0.07, 0.07]) put(x, 0.12, 0, 0.012, 0.012, 2.9);
        for (let k = 0; k < 17; k++) put(0, 0.12, 0.12 + k * 0.165, 0.07, 0.01, 0.014);
        if (roll() < 0.5) person(a, r + 0.2, z + between(0.5, 1.9));
        put(0.8, 0.05, 1, 0.35, 0.06, 0.7);
        put(0.8, 0.12, 1.75, 0.3, 0.02, 0.03, light(ICE, 1.3));
        put(-0.8, 0.05, 1.2, 0.3, 0.07, 0.4);
      },
    ],
    HIGH = [
      // what hangs down from the edge
      (put, a, r, z, hue) => {
        for (let k = 0; k < 11; k++)
          plant(put, -1.4 + k * 0.28 + between(-0.06, 0.06), between(0.05, 0.13), RISE - 0.2, hue);
      },
      (put, a, r, z, hue) => {
        for (let k = 0; k < 4; k++) plant(put, between(-1.4, 1.4), 0.08, RISE - 0.2, hue);
        put(0, 0.1, 2.35, 1.5, 0.08, 0.1);
      },
      (put) => {
        for (const x of [-0.9, 0, 0.9]) {
          put(x, 0.12, 2.5, 0.02, 0.1, 0.03);
          put(x, 0.21, 2.42, 0.05, 0.05, 0.08, { ...pipe, ...light(WARM, 2.6), taper: 0.4 });
        }
      },
      (put) => {
        put(0, 0.14, 2.25, 1.53, 0.12, 0.22);
        for (let k = -2; k <= 2; k++) put(k * 0.6, 0.14, 2.23, 0.03, 0.14, 0.26);
      },
    ];

  // ---- the seven terraces ----
  for (let level = 0; level < 7; level++) {
    const r = OUT - RING * level,
      z = RISE * level,
      name = DAYS[6 - level],
      taken = [[GATE, 2.4 / r]],
      free = (a, half) => taken.every(([b, w]) => apart(a, b) > half + w);
    for (let k = 0; k < 3; k++)
      for (const side of [-1, 1]) {
        const a = GATE + (k * TAU) / 3 + (side * (8.6 + level * 0.5)) / r;
        taken.push([a, write(name, a, r, z + 0.85, 1.25, hueAt(a))]);
      }
    ring(r + 0.05, z + 0.62, 0.045);
    ring(r + 0.035, z + 2.18, 0.06);
    for (let k = 0; k < 6; k++) {
      // stairs along the wall, from one weekday up to the one before
      const a = GATE + ((k + 0.5) / 6) * TAU + level * 0.09,
        steps = 24;
      if (!free(a, 3.2 / r)) continue;
      taken.push([a, 3.1 / r]);
      for (let j = 0; j < steps; j++) {
        const s = place(a + ((j - steps / 2) * 0.235) / r, r, z + (j * RISE) / steps);
        s(0, 0.24, 0, 0.125, 0.23, 0.05);
        s(0, 0.45, 0, 0.012, 0.012, 1.05 * m + 0.05);
        s(0, 0.45, 1.05 * m, 0.13, 0.014, 0.03);
        if (j % 6 === 2) s(0, 0.04, 0.3, 0.05, 0.03, 0.04, light(WARM, 2));
      }
      for (let j = 0; j < 3; j++) {
        const q = floor(roll() * steps);
        person(a + ((q - steps / 2) * 0.235) / r, r + 0.24, z + (q * RISE) / steps + 0.05);
      }
    }
    for (let j = 0, n = round((TAU * r) / 3.1); j < n; j++) {
      const a = ((j + 0.5) / n) * TAU;
      if (!free(a, 1.55 / r)) continue;
      const put = place(a, r, z),
        hue = hueAt(a),
        middle = pick(MIDDLE);
      put(-1.55, 0.06, 0, 0.08, 0.07, RISE - 0.3);
      if (roll() < 0.8 && ![MIDDLE[1], MIDDLE[4], MIDDLE[5]].includes(middle)) pick(LOW)(put, a, r, z, hue);
      middle(put, a, r, z, hue);
      if (roll() < 0.85) pick(HIGH)(put, a, r, z, hue);
    }
  }

  // ---- the rim of the platform, five units high, where the small ships dock ----
  const foot = -5,
    taken = [],
    free = (a, half) => taken.every(([b, w]) => apart(a, b) > half + w),
    DOCKS = [
      (put, a, hue, n) => {
        // a dock, with a ship in it or an empty one
        for (const x of [-2, 2]) {
          put(x, 0.3, 0.7, 0.13, 0.32, 3.5);
          put(x * 0.92, 0.5, 0.8, 0.03, 0.06, 3.2, light(hue, 1.3));
        }
        put(0, 0.3, 4.15, 2.13, 0.32, 0.28);
        put(0, 0.04, 0.7, 1.9, 0.04, 3.45, { kind: KIND.hull, level: 1, hue });
        put(0, 0.95, 0.72, 1.85, 0.95, 0.09);
        for (const x of [-1.6, 1.6]) put(x, 1.88, 0.7, 0.16, 0.03, 0.1, light([1, 0.6, 0.1], 2.4));
        for (let k = 0; k < 7; k++) put(-1.5 + k * 0.5, 0.95, 0.812, 0.02, 0.8, 0.004, light([1, 0.6, 0.1], 0.5));
        taken.push([a, write(String(n).padStart(2, "0"), a, EDGE + 0.62, foot + 4.16, 0.3, [1, 0.7, 0.3])]);
        if (roll() < 0.75) {
          const s = { sides: 8, cut: 1.12 };
          put(0, 0.95, 1.15, 0.42, 0.85, 0.42, s);
          put(0, 1.75, 1.2, 0.3, 0.2, 0.28, { ...s, taper: 0.3 });
          put(0, 1.35, 1.52, 0.26, 0.34, 0.2, { taper: 0.5 });
          put(0, 1.52, 1.53, 0.2, 0.2, 0.1, light(ICE, 0.7));
          put(0, 0.7, 1.28, 1.2, 0.42, 0.07);
          for (const x of [-1.15, 1.15]) {
            put(x, 0.7, 1.16, 0.13, 0.55, 0.3, s);
            put(x, 1.27, 1.22, 0.07, 0.02, 0.14, light(x < 0 ? RED : [0.2, 1, 0.4], 2));
          }
          for (const x of [-0.3, 0.3]) put(x, 0.9, 0.8, 0.04, 0.04, 0.4);
        }
        for (let k = 0; k < 3; k++) person(a + between(-1.6, 1.6) / EDGE, EDGE + between(0.4, 1.7), foot + 0.81);
        for (let k = 0; k < 4; k++)
          put(pick([-1, 1]) * between(1.3, 1.7), between(0.2, 0.5), 0.81, 0.11, 0.1, between(0.1, 0.35), {
            kind: KIND.folk,
            hue: pick([ICE, WARM, RED]).map((v) => v * 0.5),
          });
      },
      (put) => {
        for (const x of [-1.5, -0.5, 0.5, 1.5]) {
          put(x, 0.5, 0.75, 0.43, 0.43, 2.9, pipe);
          put(x, 0.5, 3.65, 0.34, 0.34, 0.16, { ...pipe, taper: 0.5 });
          for (const q of [1.1, 2.1, 3.1]) put(x, 0.5, q, 0.455, 0.455, 0.05, pipe);
          put(x, 0.94, 1.5, 0.1, 0.01, 0.3, light(ICE, 0.8));
          put(x + 0.25, 0.1, 3.6, 0.05, 0.05, 1.2, pipe);
        }
        put(0, 0.1, 4.5, 2.1, 0.09, 0.1);
      },
      (put) => {
        put(0, 0.08, 0.8, 2.1, 0.1, 3.5);
        for (let k = 0; k < 17; k++) put(0, 0.2, 0.95 + k * 0.19, 1.95, 0.06, 0.05);
        for (const x of [-2.05, 0, 2.05]) put(x, 0.22, 0.8, 0.06, 0.1, 3.5);
      },
      (put) => {
        for (let j = 0; j < 5; j++)
          for (let i = 0; i < 3; i++)
            if (roll() < 0.85) {
              const x = -1.4 + i * 1.4,
                hue = pick([
                  [0.9, 0.2, 0.1],
                  [0.1, 0.45, 0.9],
                  [0.95, 0.6, 0.1],
                  [0.5, 0.55, 0.65],
                  [0.1, 0.6, 0.45],
                  [0.55, 0.2, 0.8],
                ]).map((v) => v * 0.55),
                t = { kind: KIND.folk, hue };
              put(x, 0.36, 0.75 + j * 0.6, 0.64, 0.3, 0.55, t);
              for (let k = 0; k < 9; k++) put(x - 0.56 + k * 0.14, 0.67, 0.8 + j * 0.6, 0.025, 0.02, 0.45, t);
            }
        for (const x of [-2.15, 2.15]) put(x, 0.4, 0.6, 0.05, 0.36, 3.4);
      },
      (put) => {
        for (let k = 0; k < 9; k++) put(-1.8 + k * 0.45, 0.14, 0.2, 0.09, 0.09, between(3, 4.6), pipe);
        for (const q of [1.2, 2.4, 3.5]) put(0, 0.15, q, 2.1, 0.17, 0.09);
        put(1, 0.5, 1.5, 0.5, 0.3, 0.7);
        put(1, 0.82, 1.7, 0.3, 0.02, 0.06, light(WARM, 1.6));
        put(-1.1, 0.45, 2.6, 0.6, 0.25, 0.5);
      },
      (put) => {
        for (const [x, q, s] of [
          [-1.2, 2.2, 0.62],
          [0.5, 3.1, 0.45],
          [1.5, 1.5, 0.5],
        ]) {
          put(x, 0.4, q, 0.05, 0.4, 0.07);
          put(x, 0.85, q - 0.1, 0.06, 0.06, 0.35, pipe);
          put(x, 0.85, q + 0.25, s * 0.2, s * 0.2, 0.26, { ...pipe, taper: -3.6 });
          put(x, 0.85, q + 0.5, 0.015, 0.015, 0.4, pipe);
          put(x, 0.85, q + 0.9, 0.04, 0.04, 0.06, { ...pipe, ...light(RED, 4) });
        }
        for (let k = 0; k < 8; k++)
          put(between(-1.9, 1.9), 0.04, between(0.8, 3.6), between(0.15, 0.5), 0.05, between(0.15, 0.6));
      },
    ];
  for (const turn of [0, PI]) {
    taken.push([-PI / 2 + 0.34 + turn, widthOf(login.toUpperCase(), 2.9) / 2 / EDGE + 0.008]);
    taken.push([0.2 + turn, widthOf(`${grouped(total)} CONTRIBUTIONS`, 2.3) / 2 / EDGE + 0.008]);
  }
  for (const k of [0.09, 0.3, 0.47, 0.66, 0.86]) taken.push([-PI / 2 + k * TAU, 0.02]);
  taken.push([GATE, 0.03]); // the ways to the landing pads, and the stream
  for (let j = 0, n = 138; j < n; j++) {
    const a = -PI / 2 + ((j + 0.5) / n) * TAU;
    if (free(a, 2.2 / EDGE)) (roll() < 0.42 ? DOCKS[0] : pick(DOCKS))(place(a, EDGE, foot), a, hueAt(a), j + 1);
  }
  ring(EDGE + 0.72, foot + 0.4, 0.06); // a way around it all, below the docks
  for (let j = 0, n = 300; j < n; j++) {
    const put = place((j / n) * TAU, EDGE, foot + 0.46);
    put(0, 0.68, 1.02 * m, 1.06, 0.014, 0.03);
    put(0, 0.68, 0.55 * m, 1.06, 0.01, 0.02);
    for (const x of [-0.7, 0, 0.7]) put(x, 0.68, 0, 0.013, 0.013, 1.05 * m);
    put(1, 0.3, -0.5, 0.05, 0.3, 0.44, { taper: -0.6 });
    if (j % 4 === 0) put(0, 0.05, 0.8, 0.06, 0.05, 0.08, light(WARM, 2.6));
  }
  for (let j = 0; j < 130; j++) person(roll() * TAU, EDGE + between(0.15, 0.6), foot + 0.46);
}
