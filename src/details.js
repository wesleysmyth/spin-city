// Everything one finds only when one looks closer. None of it lights up like a window, and what can mean something does:
// a day off is a park, a bridge joins two days in a row, every tower wears its date, and today is still being built.
import { KIND, TAU, STEP, IN, RING, OUT, EDGE, RISE, CORE, dice, hueOf } from "./scene.js";
import { wallsOf } from "./walls.js";
const { cos, sin, min, max, floor, ceil, round, PI, hypot } = Math;
const MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const ICE = [0.3, 0.82, 1],
  WARM = [1, 0.62, 0.28],
  RED = [1, 0.14, 0.08],
  WHITE = [0.85, 0.95, 1];
export const SIGNS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"; // what can stand on a sign; the place in this row is its number

export function detailsOf({ login, days, total, size, houses, angle, box, marks }) {
  const roll = dice(login + " details"),
    pick = (list) => list[floor(roll() * list.length)],
    between = (a, b) => a + (b - a) * roll();
  const m = min(0.42, (size * 1.3) / 3.2); // one metre: a floor is a little over three of them high
  // a small world of its own: a place on the platform, and things put down around it. x runs along the ring, y outwards
  const place = (a, r, z, turn = 0, more = {}) => {
    const c = cos(a),
      s = sin(a),
      ct = cos(turn),
      st = sin(turn);
    return (x, y, low, hx, hy, high, extra = {}) => {
      const u = x * ct - y * st,
        v = x * st + y * ct;
      return box({
        fine: true,
        x: c * (r + v) - s * u,
        y: s * (r + v) + c * u,
        z: z + low + high / 2,
        hx,
        hy,
        hz: high / 2,
        ca: cos(a - turn),
        sa: sin(a - turn),
        ...more,
        ...extra,
      });
    };
  };
  const light = (hue, power) => ({ kind: KIND.light, hue, power }),
    round_ = { sides: 0 };

  function person(a, r, z) {
    const put = place(a, r, z, roll() * TAU),
      tall = m * between(1.55, 1.9),
      coat = pick([ICE, WARM, [1, 0.3, 0.5], [0.6, 0.5, 1], WHITE, [0.3, 1, 0.6]]);
    put(0, 0, 0, 0.19 * m, 0.13 * m, tall * 0.5, { kind: KIND.folk, hue: [0.1, 0.1, 0.16], taper: -0.25, sides: 8 });
    put(0, 0, tall * 0.5, 0.26 * m, 0.16 * m, tall * 0.34, { kind: KIND.folk, hue: coat, taper: 0.35, sides: 8 });
    put(0, 0, tall * 0.86, 0.11 * m, 0.11 * m, tall * 0.14, {
      kind: KIND.folk,
      hue: [0.8, 0.55, 0.42],
      sides: 0,
      taper: 0.25,
    });
  }
  function tree(put, x, y, tall, hue) {
    const w = tall * between(0.2, 0.3),
      leaf = { kind: KIND.leaf, hue, sides: 0 };
    put(x, y, 0, 0.05 * tall, 0.05 * tall, tall * 0.4, { sides: 0, taper: 0.3 });
    put(x, y, tall * 0.26, w, w, tall * 0.34, { ...leaf, taper: 0.5 });
    put(x, y, tall * 0.5, w * 0.78, w * 0.78, tall * 0.28, { ...leaf, taper: 0.55 });
    put(x, y, tall * 0.7, w * 0.52, w * 0.52, tall * 0.3, { ...leaf, taper: 0.92 });
  }
  const lamp = (put, x, y, hue, tall = 4.2 * m) => {
    put(x, y, 0, 0.05 * m, 0.05 * m, tall, round_);
    put(x, y, tall, 0.16 * m, 0.16 * m, 0.22 * m, { ...round_, ...light(hue, 3.2), taper: -0.4 });
  };

  // ---- a day off is a park ----
  function park(i, a, r, z, hue) {
    const put = place(a, r, z, 0, { day: i }),
      wx = r * 3.5 * STEP * 0.78,
      wy = 2.75,
      pond = roll() < 0.5,
      px = between(-0.35, 0.35) * wx,
      py = between(-0.3, 0.3) * wy,
      pr = min(wx, wy) * between(0.3, 0.42);
    put(0, 0, 0, wx, wy, 0.09, { kind: KIND.lawn, hue, sides: 8, cut: 1.25 });
    if (pond) {
      put(px, py, 0.09, pr * 1.1, pr * 0.9, 0.08, round_);
      put(px, py, 0.1, pr, pr * 0.8, 0.09, { kind: KIND.water, hue, sides: 0 });
    } else {
      put(px, py, 0.09, pr, 0.12, 0.02, light(hue, 0.5));
      put(px, py, 0.09, 0.12, pr, 0.02, light(hue, 0.5));
      put(px, py, 0.09, pr * 0.34, pr * 0.34, 0.3, round_);
      put(px, py, 0.39, 0.05, 0.05, 0.9, { ...round_, ...light(ICE, 1.6), taper: 0.7 });
    }
    for (let k = 0, n = 8 + floor(wx * 2.4); k < n; k++) {
      const x = between(-0.9, 0.9) * wx,
        y = between(-0.9, 0.9) * wy;
      if (hypot(x - px, y - py) < pr * 1.35) continue;
      tree(
        put,
        x,
        y,
        m * between(3.4, 8),
        hue.map((v, c) => v * 0.75 + [0.02, 0.25, 0.12][c] * roll()),
      );
    }
    for (let k = 0; k < 2; k++) {
      const s = k ? 1 : -1,
        x = px + s * pr * 1.25,
        y = py;
      put(x, y, 0.09, 0.24 * m, 0.8 * m, 0.45 * m);
      lamp(put, x, y + 1.1 * m, WARM);
    }
    for (let k = 0; k < 3; k++) {
      const t = roll() * TAU,
        q = pr * between(1.15, 1.5);
      person(a + (px + cos(t) * q) / r, r + py + sin(t) * q * 0.9, z + 0.09);
    }
  }

  // ---- what a tower has on its walls, at its door and on its roof ----
  function house({ i, a, r, z, h, wx, wy, parts, hue, style }) {
    const date = days[i].date;
    for (const p of parts) {
      const put = place(a, r, p.z - p.hz, 0, { day: i }),
        high = p.hz * 2,
        spin = { ca: p.ca, sa: p.sa },
        x0 = -sin(a) * (p.x - cos(a) * r) + cos(a) * (p.y - sin(a) * r),
        y0 = cos(a) * (p.x - cos(a) * r) + sin(a) * (p.y - sin(a) * r);
      const level = (j) => high * (0.5 + 0.4875 * ((2 * j) / p.rows - 1)),
        s = (v) => 1 - p.taper * (v / high);
      // ledges between the floors: as deep as an arm is long
      for (let j = 1, step = max(1, ceil(p.rows / 9)); j < p.rows; j += step)
        put(x0, y0, level(j) - 0.03, p.hx * s(level(j)) + 0.06, p.hy * s(level(j)) + 0.06, 0.06, {
          sides: p.sides,
          cut: p.cut,
          ...spin,
        });
      if (p.sides && !p.taper && p.sides === 8 && high > 2.5)
        for (const [face, wide, out] of [
          [0, p.hx, p.hy],
          [1, p.hy, p.hx],
        ]) {
          // fins between the windows
          const n = p.cols[face ? 0 : 2] || 0,
            half = wide * (p.cut * Math.SQRT2 - 1);
          for (let j = 0; j <= n; j += max(1, ceil(n / 4))) {
            const u = half * 0.96 * ((2 * j) / max(1, n) - 1);
            for (const e of [-1, 1])
              put(
                x0 + (face ? e * (out + 0.05) : u),
                y0 + (face ? u : e * (out + 0.05)),
                0,
                face ? 0.07 : 0.035,
                face ? 0.035 : 0.07,
                high,
                spin,
              );
          }
        }
    }
    const put = place(a, r, z, 0, { day: i }),
      foot = parts[0],
      top = parts.at(-1),
      roof = h,
      rx = top.hx * (1 - top.taper),
      ry = top.hy * (1 - top.taper);
    // the door, with a roof over it and somebody in front
    put(0, foot.hy + 0.2, 1.05 * 2.5 * m, 1.1 * m, 0.5 * m, 0.1 * m);
    put(0, foot.hy + 0.03, 0, 0.7 * m, 0.05, 2.3 * m, { kind: KIND.folk, hue: hue.map((v) => v * 0.35) }); // it stays dark: whatever is lit and looks like a window has to be one
    if (roll() < 0.7) person(a + (between(-1, 1) * 0.5) / r, r + foot.hy + between(0.35, 0.75), z);
    // the date, from top to bottom
    if (h > 5.5) {
      const text = `${MONTHS[+date.slice(5, 7) - 1]} ${+date.slice(8)}`,
        w = min(0.62, 1.5 * m),
        long = text.length * w * 1.25,
        e = roll() < 0.5 ? -1 : 1;
      if (long < h * 0.8) {
        const low = max(3 * m, min(h * 0.55, foot.hz * 2 - long - 0.3)),
          x = e * (foot.hx * 0.98),
          first = marks.length;
        for (const c of text) marks.push(SIGNS.indexOf(c));
        put(x, foot.hy + 0.14 + w / 2, low, 0.05, w / 2, long, { kind: KIND.sign, hue, first, rows: text.length });
        put(x, foot.hy + 0.07, low + long * 0.2, 0.03, 0.1, 0.06);
        put(x, foot.hy + 0.07, low + long * 0.8, 0.03, 0.1, 0.06);
      }
    }
    // machines on the roof, or a garden
    if (["block", "drum", "steps", "twins"].includes(style) && rx > 0.5) {
      const x0 = style === "twins" ? -wx * 0.57 : 0,
        garden = roll() < 0.3,
        q = style === "drum" ? 0.35 : 0.72;
      if (garden && style !== "drum")
        for (let k = 0; k < 5; k++)
          tree(
            place(a, r, z + roof, 0, { day: i }),
            x0 + between(-q, q) * rx,
            between(-q, q) * ry,
            m * between(2, 3.4),
            hue.map((v, c) => v * 0.7 + [0, 0.25, 0.1][c]),
          );
      else
        for (let k = 0; k < 6; k++) {
          const x = x0 + between(-q, q) * rx,
            y = between(-q, q) * ry,
            w = m * between(0.4, 1);
          if (style === "drum") break;
          put(x, y, roof, w, w * between(0.6, 1.4), w * between(0.8, 1.6));
          if (k < 3) put(x, y, roof + w * 1.5, w * 0.6, w * 0.6, w * 0.25, round_);
        }
      for (let k = 0; k < 3; k++)
        put(x0 + between(-q, q) * rx, between(-q, q) * ry, roof, 0.03 * 1, 0.03, m * between(2, 6), round_);
      if (roll() < 0.4) {
        const x = x0 + between(-q, q) * rx,
          y = between(-q, q) * ry;
        put(x, y, roof, 0.1 * m, 0.1 * m, 1.1 * m, round_);
        put(x, y, roof + 1.1 * m, 0.25 * m, 0.25 * m, 0.5 * m, { sides: 0, taper: -3 });
      }
    }
    if (h > 9 && foot.sides !== 0) {
      const e = roll() < 0.5 ? -1 : 1;
      put(e * (foot.hx + 0.12), -foot.hy * 0.3, 0, 0.05, 0.16, foot.hz * 2);
      put(e * (foot.hx + 0.2), -foot.hy * 0.3, foot.hz * 2 * between(0.15, 0.85), 0.1, 0.2, 0.55);
    } // a lift outside on the wall
  }

  const last = days.length - 1,
    hueAt = (i) => hueOf(i / max(1, last)),
    byDay = new Map(houses.map((h) => [h.i, h]));
  days.forEach(({ date, count }, i) => {
    if (count || i === last) return;
    const k = new Date(date + "T00:00:00Z").getUTCDay(),
      r = IN + RING * (k + 0.5) - 0.15;
    park(i, angle(i), r, (7 - k) * RISE, hueAt(i));
  });
  houses.forEach(house);

  // ---- bridges join two days in a row, where their towers stand next to each other ----
  for (const one of houses) {
    const two = byDay.get(one.i + 1);
    if (!two || two.r < one.r) continue;
    const low = max(one.z, two.z),
      high = min(one.z + one.h * 0.8, two.z + two.h * 0.8);
    if (high - low < 2.4) continue;
    for (let k = 0, n = min(3, 1 + floor((high - low) / 9)); k < n; k++) {
      const z = low + (high - low) * ((k + between(0.45, 0.85)) / n),
        p = [cos(one.a) * one.r, sin(one.a) * one.r],
        q = [cos(two.a) * two.r, sin(two.a) * two.r],
        dx = q[0] - p[0],
        dy = q[1] - p[1],
        far = hypot(dx, dy),
        from = one.wy * 0.5,
        to = far - two.wy * 0.5,
        mid = (from + to) / 2 / far,
        half = (to - from) / 2,
        ca = dx / far,
        sa = dy / far,
        w = 0.9 * m,
        base = { fine: true, x: p[0] + dx * mid, y: p[1] + dy * mid, ca, sa, day: one.i };
      box({ ...base, z, hx: w, hy: half, hz: 0.05 });
      for (const e of [-1, 1]) {
        box({
          ...base,
          x: base.x - sa * e * w,
          y: base.y + ca * e * w,
          z: z + 0.5 * m,
          hx: 0.02,
          hy: half,
          hz: 0.5 * m,
          kind: KIND.metal,
        });
        box({
          ...base,
          x: base.x - sa * e * w,
          y: base.y + ca * e * w,
          z: z + 1.02 * m,
          hx: 0.03,
          hy: half,
          hz: 0.03,
          ...light(one.hue, 1.5),
        });
      }
    }
  }

  // ---- today is not finished: a crane turns over it ----
  {
    const a = angle(last),
      k = new Date(days[last].date + "T00:00:00Z").getUTCDay(),
      r = IN + RING * (k + 0.5) - 0.15,
      z = (7 - k) * RISE,
      h = (byDay.get(last)?.h ?? 0) + 7,
      side = -r * 3.5 * STEP * 0.9,
      put = place(a + side / r, r + 2.4, z, 0, { day: last }),
      jib = place(a + side / r, r + 2.4, z + h, -0.9, { day: last }),
      w = 0.22,
      yellow = light([1, 0.6, 0.08], 0.32);
    for (const [x, y] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ])
      put(x * w, y * w, 0, 0.035, 0.035, h, yellow);
    for (let q = 0; q < h; q += 0.55) {
      put(0, -w, q, w, 0.02, 0.05, yellow);
      put(0, w, q, w, 0.02, 0.05, yellow);
      put(-w, 0, q + 0.27, 0.02, w, 0.05, yellow);
      put(w, 0, q + 0.27, 0.02, w, 0.05, yellow);
    }
    for (const y of [-0.16, 0.16]) jib(4.2, y, 0, 6.2, 0.03, 0.07, yellow);
    jib(4.2, 0, 0.42, 6.2, 0.03, 0.07, yellow);
    for (let q = -1.8; q < 10.4; q += 0.42) {
      jib(q, 0, 0, 0.02, 0.17, 0.04, yellow);
      jib(q, 0, 0.04, 0.02, 0.02, 0.4, yellow);
    }
    jib(-1.7, 0, -0.9, 0.5, 0.3, 0.9);
    jib(0, 0, -0.75, 0.34, 0.34, 0.7);
    jib(0, 0, 0.45, 0.04, 0.04, 1.4);
    jib(0, 0, 1.85, 0.1, 0.1, 0.14, { ...round_, ...light(RED, 5) });
    jib(10.3, 0, 0.45, 0.07, 0.07, 0.12, { ...round_, ...light(RED, 5) });
    jib(7.4, 0, -4.2, 0.015, 0.015, 4.2);
    jib(7.4, 0, -4.7, 0.5, 0.12, 0.5, { kind: KIND.folk, hue: [0.5, 0.3, 0.1] }); // the next window, still dark
    for (let n = 0; n < 5; n++) person(a + (between(-1, 1) * 1.4) / r, r + between(3.1, 3.6), z);
  }

  // ---- on the terraces: lamps along the edge, and people ----
  for (let k = 0; k < 7; k++) {
    const r = OUT - RING * k,
      z = RISE * (k + 1),
      n = round((TAU * r) / 3.1),
      many = round(r * 2.6);
    for (let j = 0; j < n; j++) {
      const a = (j / n) * TAU,
        put = place(a, r - 0.34, z);
      lamp(put, 0, 0, j % 2 ? WHITE : WARM, 3.4 * m);
      if (j % 3 === 0) {
        put(1.3, 0, 0, 0.3 * m, 0.9 * m, 0.45 * m);
      } else if (j % 3 === 1) {
        put(1.5, 0.02, 0, 0.55 * m, 0.55 * m, 0.5 * m, round_);
        tree(
          place(a + 1.5 / r, r - 0.34, z + 0.4 * m),
          0,
          0,
          2.6 * m,
          hueOf(roll()).map((v, c) => v * 0.6 + [0, 0.2, 0.1][c]),
        );
      }
    }
    for (let j = 0; j < many; j++) {
      const a = roll() * TAU;
      person(a, r - between(0.25, 1.05), z);
    }
  }
  for (let j = 0; j < 130; j++) {
    const a = roll() * TAU;
    person(a, 7 + roll() * 20, CORE);
  }
  for (let j = 0; j < 260; j++) person(roll() * TAU, EDGE - between(0.5, 5.4), 0);

  // ---- the ring road: cars on six lanes, lamps, and a gate for every month ----
  const driving = [];
  for (let j = 0; j < 210; j++) {
    const lane = floor(roll() * 6),
      a = roll() * TAU;
    if (driving.some(([l, b]) => l === lane && Math.abs(Math.sin((a - b) / 2)) < 0.012)) continue;
    driving.push([lane, a]);
    const r = OUT + 0.6 + (lane + 0.5) * 1.25,
      way = lane < 3 ? 1 : -1,
      put = place(a, r, 0.02),
      l = m * between(1.9, 2.6),
      w = 0.9 * m,
      bus = roll() < 0.14,
      long = bus ? l * 2 : l,
      tall = bus ? 2.3 * m : 0.65 * m;
    put(0, 0, 0.2 * m, long, w, tall, { taper: 0.06 });
    if (!bus) put(-way * l * 0.1, 0, 0.85 * m, l * 0.55, w * 0.85, 0.55 * m, { taper: 0.35 });
    put(way * long * 1.005, 0, 0.45 * m, 0.03, w * 0.86, 0.16 * m, light(WHITE, 3.4));
    put(-way * long * 1.005, 0, 0.5 * m, 0.03, w * 0.86, 0.14 * m, light(RED, 2.6));
    put(0, 0, 0.12 * m, long * 0.9, w * 0.9, 0.05 * m, light(way > 0 ? RED : ICE, 0.9));
  }
  for (let j = 0; j < 96; j++) {
    const put = place((j / 96) * TAU, EDGE - 5.65, 0);
    put(0, 0, 0, 0.05, 0.05, 2.2, { sides: 0, taper: 0.4 });
    put(0, -0.7, 2.2, 0.05, 0.9, 0.05);
    put(0, -1.3, 2.14, 0.08, 0.3, 0.05, light(ICE, 2.8));
  }
  days.forEach(({ date }, i) => {
    if (!date.endsWith("-01") || i < 7) return;
    const a = angle(i) + STEP / 2,
      put = place(a, OUT + 4.3, 0, 0, {}),
      hue = hueAt(i);
    for (const y of [-3.9, 3.9]) {
      put(0, y, 0, 0.14, 0.14, 3.6);
      put(0, y, 0, 0.17, 0.05, 3.6, light(hue, 1.6));
    }
    put(0, 0, 3.6, 0.2, 4.1, 0.5);
    put(0, 0, 3.56, 0.22, 4.1, 0.06, light(hue, 2.2));
  });

  // ---- below: pipes, boxes, hatches and lamps on the machine that carries it all ----
  const cone = [
    [90, 99, -12.5, -6.2],
    [66, 84, -20, -12.5],
    [34, 56, -31, -21.4],
    [7, 24, -50, -32.4],
  ];
  for (let j = 0; j < 2600; j++) {
    const c = cone[min(3, floor(roll() * 4.6) % 4)],
      v = between(0.06, 0.94),
      r = c[0] + (c[1] - c[0]) * v,
      z = c[2] + (c[3] - c[2]) * v,
      put = place(roll() * TAU, r, z),
      w = between(0.1, 0.75) * (roll() < 0.15 ? 2 : 1);
    put(0, 0, -0.3, w, between(0.15, 0.5), between(0.2, 1.3), roll() < 0.2 ? round_ : {});
    if (roll() < 0.12) put(0, 0.5, -0.2, 0.07, 0.07, 0.12, { ...round_, ...light(roll() < 0.6 ? ICE : WARM, 3) });
  }
  for (let j = 0; j < 170; j++) {
    const c = cone[j % 2],
      a = roll() * TAU;
    for (let k = 0; k < 6; k++) {
      const v = (k + 0.5) / 6;
      place(a, c[0] + (c[1] - c[0]) * v + 0.1, c[2] + (c[3] - c[2]) * v - 0.6)(0, 0, 0, 0.09, 0.9, 0.16);
    }
  }

  // ---- ships: one on every second pad, and three freighters that wait outside ----
  const ship = (a, r, z, turn, k) => {
    const put = place(a, r, z, turn),
      s = (x, y, low, hx, hy, high, more) => put(x * k, y * k, low * k, hx * k, hy * k, high * k, more);
    s(0, 0, 0.5, 3, 0.8, 0.8, { sides: 8, cut: 1.15 });
    s(2.9, 0, 0.6, 1.2, 0.5, 0.5, { sides: 8, cut: 1.1, taper: 0.3 });
    s(1.5, 0, 1.3, 0.9, 0.45, 0.42, { taper: 0.5 });
    s(1.9, 0, 1.36, 0.6, 0.36, 0.2, light(ICE, 0.8));
    s(-1.6, 0, 1.3, 1.2, 0.6, 0.35);
    for (const e of [-1, 1]) {
      s(-1.2, e * 1.3, 0.7, 1.1, 0.7, 0.16);
      s(-1.8, e * 2, 0.55, 1.5, 0.34, 0.5, { sides: 8, cut: 1.1 });
      s(-3.34, e * 2, 0.62, 0.06, 0.26, 0.36, light([0.35, 0.8, 1], 5));
      s(-0.2, e * 2, 0.62, 0.1, 0.28, 0.3, light(WARM, 1.2));
      s(1, e * 0.8, 0, 0.07, 0.07, 0.5);
      s(-1.6, e * 0.8, 0, 0.07, 0.07, 0.5);
      s(-2.6, e * 0.5, 1.3, 0.5, 0.05, 1.1, { taper: 0.5 });
      s(0, e * 0.81, 0.86, 2.8, 0.02, 0.06, light(e > 0 ? [0.2, 1, 0.4] : RED, 1.8));
    }
    for (let j = 0; j < 14; j++)
      s(between(-2.6, 1.2), between(-0.6, 0.6), 1.28, between(0.06, 0.3), between(0.05, 0.2), between(0.08, 0.24));
    s(-3.05, 0, 0.66, 0.06, 0.5, 0.46, light([0.35, 0.8, 1], 4));
  };
  [0.09, 0.47, 0.86].forEach((k) => ship(-PI / 2 + k * TAU, EDGE + 8.5, -1.6, 0.6 + k * 5, 0.82));
  [
    [0.2, 136, 6, 1.1, 2.6],
    [0.61, 150, 22, -0.4, 3.2],
    [0.9, 126, 3, 2.9, 1.7],
  ].forEach(([k, r, z, turn, s]) => ship(-PI / 2 + k * TAU, r, z, turn, s));
  for (let j = 0; j < 26; j++) {
    const k = between(0.08, 0.92);
    ship(-PI / 2 + k * TAU, between(108, 116 + 70 * min(k, 1 - k)), between(-9, 46), roll() * TAU, between(0.28, 0.8));
  }

  // ---- in the streets of the air: drones with parcels, and somebody has to clean all these windows ----
  for (const { a, r, z, h, wx, wy, parts, style } of houses) {
    for (let k = 0; k < 2; k++)
      if (roll() < 0.45) {
        const put = place(
            a + (between(-1, 1) * wx * 1.3) / r,
            r + wy + between(0.3, 1.1),
            z + h * between(0.12, 1.05),
            roll() * TAU,
          ),
          s = m * between(0.8, 1.3);
        put(0, 0, 0, 0.22 * s, 0.22 * s, 0.14 * s, { sides: 8 });
        put(0, 0, -0.34 * s, 0.2 * s, 0.16 * s, 0.3 * s, { kind: KIND.folk, hue: [0.75, 0.45, 0.2] });
        for (const [x, y] of [
          [-1, -1],
          [1, -1],
          [1, 1],
          [-1, 1],
        ]) {
          put(x * 0.3 * s, y * 0.3 * s, 0.1 * s, 0.14 * s, 0.02 * s, 0.03 * s);
          put(x * 0.46 * s, y * 0.3 * s, 0.17 * s, 0.17 * s, 0.17 * s, 0.015 * s, round_);
        }
        put(0, 0.23 * s, 0.03 * s, 0.05 * s, 0.03 * s, 0.05 * s, light(k ? RED : [0.2, 1, 0.45], 4));
      }
    const foot = parts[0];
    if (h < 9 || foot.taper || foot.sides !== 8 || roll() > 0.4) continue;
    const put = place(a, r, z),
      x = style === "twins" ? -wx * 0.57 : 0,
      y = foot.hy + 0.13 + 0.55 * m,
      high = foot.hz * 2,
      low = high * between(0.25, 0.8),
      w = min(foot.hx * 0.7, 2.2 * m);
    put(x, y, low, w, 0.4 * m, 0.1 * m);
    for (const e of [-1, 1]) {
      put(x, y + e * 0.4 * m, low + 0.95 * m, w, 0.02, 0.03, light([1, 0.6, 0.1], 0.6));
      put(x + e * w, y, low, 0.02, 0.4 * m, 1 * m);
      put(x + e * w * 0.9, y, low, 0.008, 0.008, high - low + 0.2);
      put(x + e * w * 0.9, y - 0.3, high + 0.14, 0.03, 0.45, 0.05);
      person(a + (x + e * w * 0.45) / r, r + y, z + low + 0.1 * m);
    }
    put(x, y + 0.1 * m, low + 0.1 * m, 0.14 * m, 0.14 * m, 0.3 * m, { kind: KIND.folk, hue: [0.1, 0.5, 1], sides: 0 });
  }
  wallsOf({ login, total, last, m, box, place, light, person, letters: (c) => marks.push(SIGNS.indexOf(c)) - 1 });
}
