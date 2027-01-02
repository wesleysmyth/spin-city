// cut out of src/finish.js by the trial: what is drawn over the picture, without glow and curve
// From light to picture: traffic in the air, the stream that falls over the edge, the words, the glow around everything bright, and at last eight bits for each colour.
const SPIN = process.env.SPIN ?? "/home/rock/repos/spin-city";
const { strokes, widthOf, inkOf } = await import(`${SPIN}/src/letters.js`);
const { grouped, hueOf, dice, LANES, laneAt, flow, TAU, OUT, EDGE, CORE, RISE } = await import(`${SPIN}/src/scene.js`);
const { min, max, floor, ceil, hypot, exp, cos, sin, PI, round, abs } = Math;

// now: seconds, for a film. air: false in a room. lift: the words come nearer with the city: { at, scale, strong }
export function overlay(colour, depth, scene, camera, { words = true, cars = true, now = 0, air = true, motes = 1, stream = true, lanes = 1, still = false, lift } = {}) {
  const { wide, high } = camera,
    unit = high / 1080,
    roll = dice(scene.login + " air");
  const dot = (x, y, r, g, b, far) => {
    const i = floor(x),
      j = floor(y),
      u = x - i,
      v = y - j;
    for (let q = 0; q < 2; q++)
      for (let p = 0; p < 2; p++) {
        const X = i + p,
          Y = j + q;
        if (X < 0 || Y < 0 || X >= wide || Y >= high) continue;
        const at = Y * wide + X;
        if (depth[at] < far) continue;
        const k = (p ? u : 1 - u) * (q ? v : 1 - v),
          o = at * 3;
        colour[o] += r * k;
        colour[o + 1] += g * k;
        colour[o + 2] += b * k;
      }
  };
  // a streak between two places in the world, hidden where something stands in front of it
  const streak = (p, q, [r, g, b], strong, thick = 1) => {
    const [x0, y0, d0, a] = camera.see(p),
      [x1, y1, d1, c] = camera.see(q);
    if (
      a < 1 ||
      c < 1 ||
      (x0 < 0 && x1 < 0) ||
      (y0 < 0 && y1 < 0) ||
      (x0 > wide && x1 > wide) ||
      (y0 > high && y1 > high)
    )
      return;
    const long = hypot(x1 - x0, y1 - y0),
      n = ceil(long * 1.5) + 1,
      ux = long ? -(y1 - y0) / long : 1,
      uy = long ? (x1 - x0) / long : 0,
      rows = max(1, round(thick * unit));
    for (let i = 0; i < n; i++) {
      const t = n > 1 ? i / (n - 1) : 0.5,
        k = ((strong * (0.25 + 0.75 * t)) / rows ** 0.5) * min(1, thick * unit);
      for (let w = 0; w < rows; w++) {
        const s = w - (rows - 1) / 2;
        dot(x0 + (x1 - x0) * t + ux * s, y0 + (y1 - y0) * t + uy * s, r * k, g * k, b * k, d0 + (d1 - d0) * t - 0.6);
      }
    }
  };
  // ---- flying traffic: two ways on every lane, one shows its white lights and the other its red ones ----
  if (air)
    for (const lane of LANES)
      for (const way of [1, -1]) {
        const at = (a, lift = 0) => laneAt(lane, a, way, lift),
          n = 720,
          hue = way > 0 ? [1, 0.2, 0.12] : [0.7, 0.9, 1];
        for (let i = 0; lanes && i < n; i++) streak(at((i / n) * TAU), at(((i + 1) / n) * TAU), hue, 0.075 * lanes, 1);
        for (let i = 0; cars && i < lane.many; i++) {
          const a = roll() * TAU + (way * now * 11) / lane.r,
            long = ((2 + roll() * 5) / lane.r) * way;
          if (still) {
            // a short exposure: no streaks, only the lamps that an aircraft shows, and the red one blinks
            const lamp = (p, hue, strong) => {
              const [x, y, far, seen] = camera.see(p);
              if (seen < 1) return;
              for (let q = -1; q <= 1; q++) for (let w = -1; w <= 1; w++) dot(x + w * unit * 0.6, y + q * unit * 0.6, ...hue.map((c) => c * strong * exp(-(w * w + q * q))), far - 0.6);
            };
            const size = (0.3 + roll() * 0.35) / lane.r, blink = roll() < 0.4;
            lamp(at(a), [1, 0.96, 0.9], 0.9 + roll() * 1.4);
            lamp(at(a + size), [1, 0.1, 0.05], 0.5);
            lamp(at(a - size), [0.1, 1, 0.45], 0.35);
            if (blink) lamp(at(a, 0.12), [1, 0.08, 0.04], 2.2);
            continue;
          }
          for (let k = 0; k < 4; k++)
            streak(
              at(a - long * (1 - k / 4)),
              at(a - long * (1 - (k + 1) / 4)),
              hue,
              0.3 * (k + 1) ** 1.3 * (0.5 + roll() * 0.5),
              1.1,
            );
        }
      }
  // ---- the stream of light from the core, down the terraces and over the edge: here one year ends and the other begins ----
  if (air && stream)
    for (let i = 0; i < 5200; i++) {
      const s = (roll() * 1.35 + now * 0.16) % 1.35,
        side = (roll() + roll() + roll() - 1.5) * 1.15,
        k = roll(),
        hue = [0.22 + 0.5 * k * k, 0.8, 1],
        strong = 0.12 + k ** 3 * 1.5;
      if (s < 1) {
        const r = 27 + (EDGE - 27) * s,
          long = 0.9 + roll() * 1.6,
          level = (q) => (q > OUT ? 0 : ceil((OUT - q) / 8) * RISE) + 0.2,
          p = flow(r - long, side),
          q = flow(r, side);
        streak([...p, level(r - long)], [...q, level(r)], hue, strong, 1);
      } else {
        const d = (s - 1) / 0.35,
          r = EDGE + 0.4 + 2.4 * d ** 0.6 + roll() * 0.5,
          long = 0.8 + 4.5 * d;
        streak(
          [...flow(r, side * (1 + d * 0.5)), -64 * d ** 1.4 + long],
          [...flow(r, side * (1 + d * 0.5)), -64 * d ** 1.4],
          hue,
          strong * (1 - d * 0.75) * 1.2,
          1,
        );
      }
    }
  // ---- motes of light over the core, and the red lamps on the masts ----
  if (air)
    for (let i = 0; motes && i < 500; i++) {
      const a = roll() * TAU,
        r = 18 * roll() ** 1.5,
        z = CORE + 75 * ((roll() ** 1.4 + now * 0.05) % 1),
        p = [cos(a) * r, sin(a) * r, z];
      streak(p, [p[0], p[1], z + 0.5 + roll() * 1.5], [0.3, 0.85, 1], (0.3 + roll() * 0.8) * motes, 1);
    }
  if (air)
    for (const [x, y, z] of scene.masts) {
      const [u, v, far] = camera.see([x, y, z + 0.2]);
      for (let j = -2; j <= 2; j++)
        for (let i = -2; i <= 2; i++)
          dot(
            u + i * unit * 0.7,
            v + j * unit * 0.7,
            2.6 * exp(-(i * i + j * j) / 2),
            0.25 * exp(-(i * i + j * j) / 2),
            0.2 * exp(-(i * i + j * j) / 2),
            far - 1,
          );
    }
  // ---- the words ----
  const { at: [mx, my] = [0, 0], scale = 1, strong: bright = 1 } = lift ?? {},
    to = ([x, y]) => [mx + (x - mx) * scale, my + (y - my) * scale];
  const lay = (x0, y0, x1, y1, [r, g, b], strong, cover) => {
    strong *= bright;
    for (let y = max(0, y0); y <= min(high - 1, y1); y++)
      for (let x = max(0, x0); x <= min(wide - 1, x1); x++) {
        const k = cover(x, y) * strong,
          o = (y * wide + x) * 3;
        colour[o] = max(colour[o], r * k);
        colour[o + 1] = max(colour[o + 1], g * k);
        colour[o + 2] = max(colour[o + 2], b * k);
      }
  };
  const write = (text, x, y, size, hue, strong, widest = 560, thick = 0.13) => {
    const h = min(size, (size * widest) / max(1, widthOf(text, size))) * unit;
    for (const q of strokes(text, h, h * thick)) {
      const ink = inkOf(q.map(([u, v]) => to([x * unit + u, y * unit - v])));
      lay(ink.x0, ink.y0, ink.x1, ink.y1, hue, strong, ink.cover);
    }
    return widthOf(text, h) / unit;
  };
  if (words) {
    const ice = [0.55, 0.9, 1],
      white = [0.95, 0.98, 1],
      one = scene.total === 1,
      bar = (x, y, w, h, hue, strong) => {
        const [x0, y0] = to([x * unit, y * unit]),
          [x1, y1] = to([(x + w) * unit, (y + h) * unit]);
        lay(round(x0), round(y0), round(x1) - 1, round(y1) - 1, hue, strong, () => 1);
      },
      { first, end } = scene.span;
    write(scene.login, 74, 112, 30, ice, 1.05, 560, 0.095);
    write(grouped(scene.total), 72, 226, 88, white, 1.7, 560, 0.07);
    write(
      `contribution${one ? "" : "s"} in ${scene.days} day${scene.days === 1 ? "" : "s"}`,
      74,
      274,
      17,
      ice,
      0.9,
      560,
      0.1,
    );
    if (scene.total) write("every lit window is one", 74, 304, 12, ice, 0.6, 560, 0.11);
    bar(46, 80, 1.5, 226, ice, 0.8);
    bar(46, 80, 12, 1.5, ice, 0.8);
    bar(46, 304.5, 12, 1.5, ice, 0.8);
    for (let i = 0; i < 180; i++) bar(74 + i * 2, 1002, 1.2, i % 15 ? 4 : 10, hueOf(i / 179), 1.2);
    write(first, 74, 1032, 10.5, ice, 0.7, 560, 0.11);
    write(end, 434 - widthOf(end, 10.5), 1032, 10.5, ice, 0.7, 560, 0.11);
  }
  return colour;
}
