// The endless flight: from the whole city through one lit window, past somebody who waves, onto their screen. That screen
// shows the whole city, so the end of the flight is its beginning.
import { KIND } from "./scene.js";
import { raysThrough } from "./rays.js";
import { roomsWith, WIDE, HIGH } from "./room.js";
import { chance } from "./surface.js";
import { cameraFrom } from "./trace.js";
const { PI, SQRT2, cos, sin, asin, acos, atan, atan2, hypot, min, max, floor, exp, log, abs } = Math;
const less = (a, b) => a.map((v, i) => v - b[i]),
  dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  along = (p, ...moves) => p.map((v, i) => moves.reduce((s, [d, k]) => s + d[i] * k, v));

// one window of a tower with even walls: where its lower left corner is, seen from outside, and how large the glass is
export function windowOf(b, face, n, i, j) {
  const a = (2 * PI * face) / b.sides,
    half = b.sides === 4 ? 1 : b.cut * SQRT2 - 1,
    out = [-b.sa * (cos(a) / b.hx) + b.ca * (sin(a) / b.hy), b.ca * (cos(a) / b.hx) + b.sa * (sin(a) / b.hy), 0],
    l = hypot(...out),
    normal = out.map((v) => v / l);
  const u = (((i + 0.5) / n) * 2 - 1) * 0.96,
    px = (cos(a) - sin(a) * half * u) * b.hx,
    py = (sin(a) + cos(a) * half * u) * b.hy,
    high = ((2 * b.hz * 0.975) / b.rows) * 0.74,
    wide = ((2 * half * (abs(cos(a)) > 0.5 ? b.hy : b.hx) * 0.96) / n) * 0.8;
  const right = [-normal[1], normal[0], 0],
    middle = [
      b.x - b.sa * px + b.ca * py,
      b.y + b.ca * px + b.sa * py,
      b.z + (((j + 0.51) / b.rows) * 2 - 1) * 0.975 * b.hz,
    ];
  return { corner: along(middle, [right, -wide / 2], [[0, 0, 1], -high / 2]), right, normal, high, like: wide / high };
}

// home: the camera of the whole picture. pane: a window, screen: where the screen stands behind it, in heights of the window.
// Gives the camera for every moment from 0 to 1
export function flightTo(home, pane, screen) {
  const { wide, high, k, cx, cy, lens = (2 * k) / high } = home,
    { corner, right, normal, high: unit } = pane,
    up = [0, 0, 1],
    w = min(WIDE, (HIGH * wide) / high) * unit,
    h = min(HIGH, (WIDE * high) / wide) * unit; // a picture with another shape has a dark edge
  const middle = along(corner, [right, screen[0] * unit], [up, screen[1] * unit], [normal, -screen[2] * unit]),
    on = (x, y) => along(middle, [right, (2 * x - 1) * w], [up, (1 - 2 * y) * h]); // a place on the screen, from 0 to 1
  const last = along(on(cx / wide, cy / high), [normal, lens * h]); // from here the screen fills the picture exactly
  let aim = middle,
    p;
  for (let n = 0; n < 6; n++) {
    p = home.see(aim);
    aim = on(p[0] / wide, p[1] / high);
  } // the one place that is where it is in the picture of itself
  const way = (from) => {
      const d = less(from, aim),
        l = hypot(...d);
      return [d.map((v) => v / l), l];
    },
    [d0, far] = way(home.eye),
    [d1, near] = way(last),
    turn = acos(min(1, dot(d0, d1))),
    u = (p[0] - cx) / k,
    v = -(p[1] - cy) / k,
    c = hypot(u, v, 1);
  const moment = (t) => {
    const s = min(1, t / 0.46),
      e = s * s * s * (s * (s * 6 - 15) + 10),
      d = turn < 1e-6 ? d0 : d0.map((x, i) => (x * sin((1 - e) * turn) + d1[i] * sin(e * turn)) / sin(turn)),
      l = far * exp(log(near / far) * t);
    // the aim stays where it is in the picture, and the horizon level: that leaves one way to hold the camera
    const pitch = atan(v) + asin((c * d[2]) / hypot(1, v)),
      yaw = atan2(-d[1], -d[0]) - atan2(u, -v * sin(pitch) - cos(pitch));
    return cameraFrom({
      wide,
      high,
      k,
      cx,
      cy,
      back: [cos(yaw) * cos(pitch), sin(yaw) * cos(pitch), sin(pitch)],
      right: [-sin(yaw), cos(yaw), 0],
      over: [-cos(yaw) * sin(pitch), -sin(yaw) * sin(pitch), cos(pitch)],
      eye: along(aim, [d, l]),
    });
  };
  return { moment, aim, at: [p[0], p[1]], scale: (t) => exp(-log(near / far) * t), middle };
}
// where the eye is, measured in the room
export const inRoom = ({ corner, right, normal, high }, eye) => {
  const d = less(eye, corner);
  return [dot(d, right) / high, d[2] / high, -dot(d, normal) / high];
};
// Whoever is this close to the glass is as good as through: it fills the whole picture, and right before it a ray would miss it and a graphics card cut it away
const GLASS = 0.05;
export const indoorsAt = ({ id, pane, hue }, eye) => {
  const at = inRoom(pane, eye);
  return at[2] > -GLASS ? { id, pane, hue, at } : null;
};

// Looks for the windows one can fly into: they face this way, and nothing stands between. Who lives there will wave, and their
// screen faces the glass
const HIDDEN = 0.3; // in a quiet year the window may come out from behind another tower during the first part of the flight
function scout({ boxes, windows }, columns) {
  const rooms = roomsWith(chance),
    { meet, hit } = raysThrough(columns),
    days = new Map();
  boxes.forEach((b, q) => {
    if (b.kind !== KIND.tower) return;
    if (!days.has(b.day)) days.set(b.day, { lit: 0, all: 0, towers: [] });
    const d = days.get(b.day);
    d.lit += b.power * b.slots;
    d.all += b.slots;
    if (b.sides && !b.taper) d.towers.push(q);
  });
  for (const [day, { lit, towers }] of days) if (!lit || !towers.length) days.delete(day);

  // the lit windows of one day that can be seen well from here, each with how much there is to see
  function facing(home, day, strict) {
    const { lit, all, towers } = days.get(day),
      found = [];
    for (const q of towers) {
      const b = boxes[q];
      for (let face = 0; face < b.sides; face += b.sides === 8 ? 2 : 1) {
        const n = columns.COLS[columns.FACES[q] + face],
          first = columns.FIRST[columns.FACES[q] + face];
        if (!n) continue;
        const sample = windowOf(b, face, n, 0, 0),
          side = dot(sample.normal, home.back);
        if (side < (strict ? 0.55 : 0.3) || sample.like < (strict ? 0.95 : 0.75)) continue;
        for (let id = first; id < first + n * b.rows; id++)
          if (windows[id]) {
            const pane = windowOf(b, face, n, (id - first) % n, floor((id - first) / n)),
              [x, , , deep] = home.see(pane.corner);
            if (x < home.wide * 0.2 || x > home.wide * 0.85) continue;
            const g = rooms.host(id).guest(id, sample.like),
              good =
                (6 * lit) / all +
                0.5 * g.duck +
                0.5 * g.hung +
                1.5 * g.books +
                pane.high * 2.5 +
                min(1.7, pane.like) -
                2 * abs(side - 0.9) -
                abs(x / home.wide - 0.55) -
                0.004 * deep;
            found.push({ id, q, day, hue: b.hue, pane, screen: g.screen, good });
          }
      }
    }
    return found;
  }

  function free(home, { q, pane, screen }, strict) {
    const { moment } = flightTo(home, pane, screen),
      side = strict ? 0.16 : 0.05;
    let before = null;
    for (let t = 0; t <= 1; t += 1 / 160) {
      const { eye, back, right, over } = moment(t),
        [x, y, z] = inRoom(pane, eye);
      if (z > -0.02) return x > side && x < pane.like - side && y > 0.2 && y < 0.9; // through the glass, with some room on all sides
      const d = less(flightAim(pane, screen), eye),
        l = hypot(...d),
        reach = l * (-z / (screen[2] - z));
      if (meet(...eye, ...d.map((v) => v / l), reach * 0.995, false) && hit.who !== q && (strict || t > HIDDEN))
        return false; // another tower stands between
      const room = min(0.9, 0.03 * l + 0.01);
      for (const way of [right, over, right.map((v) => -v), over.map((v) => -v), back.map((v) => -v)])
        if (-z * pane.high > room && meet(...eye, ...way, room, true)) return false;
      if (before) {
        const m = less(eye, before),
          f = hypot(...m);
        if (meet(...before, ...m.map((v) => v / f), f, true)) return false;
      }
      before = eye;
    }
    return false;
  }
  return { days: [...days.keys()], facing, free };
}
const best = (a, b) => b.good - a.good;

// the best window of the whole year, always the same one
export function windowFor(scene, columns, home) {
  const { days, facing, free } = scout(scene, columns);
  for (const strict of [true, false]) {
    const all = days.flatMap((day) => facing(home, day, strict)).sort(best),
      found = all.find((w) => free(home, w, strict));
    if (found) return found;
  }
  return null;
}

// The endless flight, round after round. From one side most of the year stands behind other towers, so each round begins on
// another side, and goes to a day where nobody was yet. Only when there is no such day left do they come back.
// homeAt: the camera on that side. luck: dice. Looking for a window takes longer than a picture may, so this gives nothing
// again and again, until it has found one: whoever asks can go on later
const GOLDEN = 180 * (3 - Math.sqrt(5)), // degrees. However often one turns by it, the sides stay evenly spread
  SIDES = 13,
  TRIES = 5;
export function* tour(scene, columns, homeAt, turn, luck) {
  const { days, facing, free } = scout(scene, columns);
  let seen = new Set(),
    last = null;
  const anyOrder = (list) => list.map((v) => [luck(), v]).sort(([a], [b]) => a - b);
  function* look() {
    for (const strict of [true, false])
      for (let k = 0; k < SIDES; k++, turn += GOLDEN) {
        const home = homeAt(turn);
        for (const [, day] of anyOrder(days.filter((d) => !seen.has(d)))) {
          for (const w of facing(home, day, strict).sort(best).slice(0, TRIES)) {
            if (free(home, w, strict)) return { ...w, ...flightTo(home, w.pane, w.screen), home, turn };
            yield;
          }
          yield;
        }
      }
    return null;
  }
  while (true) {
    const found = yield* look();
    if (found) {
      seen.add(found.day);
      last = found;
      turn += GOLDEN;
      yield found;
    } else if (seen.size) seen = new Set(seen.size > 1 ? [last.day] : []);
    else if (last) yield last;
    else return;
  }
}
const flightAim = ({ corner, right, normal, high }, s) =>
  along(corner, [right, s[0] * high], [[0, 0, 1], s[1] * high], [normal, -s[2] * high]);

// the small picture on the screen, laid over a finished one: exactly where the rays have met the screen
export function onScreen(rgb, mask, camera, pane, middle, picture) {
  const { wide, high, eye, right, over, back, k, cx, cy } = camera,
    { normal } = pane,
    w = WIDE * pane.high,
    h = HIGH * pane.high,
    d = less(middle, eye),
    front = dot(d, normal),
    steps = [picture];
  while (steps.at(-1).wide > 24) {
    const a = steps.at(-1),
      W = a.wide >> 1,
      H = a.high >> 1,
      out = new Float32Array(W * H * 3);
    for (let y = 0; y < H; y++)
      for (let x = 0; x < W; x++)
        for (let c = 0; c < 3; c++) {
          const o = (y * 2 * a.wide + x * 2) * 3 + c;
          out[(y * W + x) * 3 + c] = (a.rgb[o] + a.rgb[o + 3] + a.rgb[o + a.wide * 3] + a.rgb[o + a.wide * 3 + 3]) / 4;
        }
    steps.push({ rgb: out, wide: W, high: H });
  }
  const place = (x, y) => {
    const u = (x - cx) / k,
      v = -(y - cy) / k,
      r = right.map((e, i) => e * u + over[i] * v - back[i]),
      t = front / dot(r, normal),
      q = r.map((e, i) => e * t - d[i]);
    return [(dot(q, pane.right) / w + 1) / 2, (1 - q[2] / h) / 2];
  };
  const [ax] = place(wide / 2, high / 2),
    [bx] = place(wide / 2 + 1, high / 2),
    fine = max(0, Math.log2(max(1e-9, abs(bx - ax)) * picture.wide)),
    low = min(steps.length - 1, floor(fine)),
    mix = low === steps.length - 1 ? 0 : fine - low;
  const from = (s, x, y, c) => {
    const u = min(s.wide - 1, max(0, x * s.wide - 0.5)),
      v = min(s.high - 1, max(0, y * s.high - 0.5)),
      i = min(s.wide - 2, floor(u)),
      j = min(s.high - 2, floor(v)),
      a = u - i,
      b = v - j,
      o = (j * s.wide + i) * 3 + c;
    return (
      (s.rgb[o] * (1 - a) + s.rgb[o + 3] * a) * (1 - b) +
      (s.rgb[o + s.wide * 3] * (1 - a) + s.rgb[o + s.wide * 3 + 3] * a) * b
    );
  };
  for (let y = 0; y < high; y++)
    for (let x = 0; x < wide; x++) {
      const q = y * wide + x,
        m = mask[q];
      if (!m) continue;
      const [sx, sy] = place(x + 0.5, y + 0.5);
      for (let c = 0; c < 3; c++) {
        const v = from(steps[low], sx, sy, c) * (1 - mix) + (mix ? from(steps[low + 1], sx, sy, c) * mix : 0);
        rgb[q * 3 + c] = rgb[q * 3 + c] * (1 - m) + v * m + 0.5;
      }
    }
  return rgb;
}
