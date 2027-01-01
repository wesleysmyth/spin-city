// The ray tracer. For every pixel: what does the eye meet, which light falls on it, and what does it mirror?
// All numbers are linear light; z is up, and the city stands around 0, 0.
import { CORE, glowAt } from "./scene.js";
import { raysThrough, TOP, FOOT } from "./rays.js";
import { surfaceOf, chance } from "./surface.js";
import { roomsWith } from "./room.js";
import { lettersOf } from "./shelf.js";
import { cloudsOf } from "./clouds.js";
import { skyOf } from "./sky.js";
const { sqrt, abs, min, max, exp, cos, sin, atan2, PI, imul, hypot, round } = Math,
  TAU = 2 * PI;
export const FAR = 1e9;
const TINT = [0.9, 1, 1.24]; // of everything that gives off no light

export const FRONT = 9; // the side from which the whole city is shown, in degrees
export function cameraOf(
  wide,
  high,
  { turn = FRONT, up = 10.5, far = 205, lens = 2.12, shift = 0.07, slide = 0.045, aim = 15, planet = {} } = {},
) {
  const a = ((turn - 90) * PI) / 180,
    e = (up * PI) / 180,
    back = [cos(a) * cos(e), sin(a) * cos(e), sin(e)],
    right = [-sin(a), cos(a), 0];
  const over = [
    back[1] * right[2] - back[2] * right[1],
    back[2] * right[0] - back[0] * right[2],
    back[0] * right[1] - back[1] * right[0],
  ];
  const eye = [back[0] * far, back[1] * far, back[2] * far + aim],
    k = (lens * high) / 2;
  return cameraFrom({
    wide,
    high,
    back,
    right,
    over,
    eye,
    k,
    planet,
    cx: wide * (0.5 + slide),
    cy: high * (0.5 + shift),
  });
}
export function cameraFrom(numbers) {
  const { eye, back, right, over, k } = numbers;
  return {
    ...numbers,
    see(p) {
      // where in the picture a place of the world is, how far from the eye, and how deep
      const x = p[0] - eye[0],
        y = p[1] - eye[1],
        z = p[2] - eye[2],
        deep = -(x * back[0] + y * back[1] + z * back[2]);
      return [
        this.cx + ((x * right[0] + y * right[1]) / deep) * k,
        this.cy - ((x * over[0] + y * over[1] + z * over[2]) / deep) * k,
        hypot(x, y, z),
        deep,
      ];
    },
  };
}

// what the tracer writes down for every pixel. The soft light and the blurred mirrors are noisy: they are kept apart and smoothed later
export const sheets = (wide, high) => {
  const n = wide * high,
    floats = (k) => new Float32Array(new SharedArrayBuffer(n * k * 4));
  return {
    wide,
    high,
    sharp: floats(3),
    soft: floats(3),
    gloss: floats(3),
    base: floats(1),
    depth: floats(1),
    guide: new Int32Array(new SharedArrayBuffer(n * 4)),
    screen: floats(1),
    edge: new Uint8Array(new SharedArrayBuffer(n)),
  };
};

// home: the camera that has the planet where it should be. indoors: the eye is in a room already: { id, pane, hue }. target: the window whose screen is of interest
export function tracer(scene, camera, noise, { home = camera, indoors = null, target = -1, picture, now = 0 } = {}) {
  const { meet, hit, place } = raysThrough(scene.columns),
    surface = surfaceOf(scene, { picture, now, target, spread: 1 / camera.k }),
    { look: heaven, key } = skyOf({ ...home, k: camera.k }, home.planet),
    clouds = cloudsOf(noise, key),
    [ox, oy, oz] = camera.eye,
    room = indoors && roomsWith(chance, picture, target, lettersOf(scene.atlas).glyph),
    within = {},
    [rx, ry, rz] = indoors?.at ?? [];
  let seed = 1;
  const luck = () => {
    seed = imul(seed ^ (seed >>> 15), 0x2c1b3c6d);
    seed = imul(seed ^ (seed >>> 12), 0x297a2d39);
    seed ^= seed >>> 15;
    seed = (seed + 0x9e3779b9) | 0;
    return (seed >>> 0) / 4294967296;
  };

  const back = new Float64Array(3),
    way = new Float64Array(3);
  // what comes back along a ray that left a surface. fine: a mirror shows the windows, soft light only needs their average
  function echo(x, y, z, dx, dy, dz, fine) {
    if (!meet(x, y, z, dx, dy, dz, fine ? 700 : 110, false)) {
      if (dz < -0.02) {
        const t = (z + 46) / -dz,
          far = hypot(x + dx * t, y + dy * t),
          h = glowAt(atan2(y + dy * t, x + dx * t)),
          c = 0.34 * exp(-max(0, far - 80) / 55);
        back[0] = 0.02 + c * h[0];
        back[1] = 0.022 + c * h[1];
        back[2] = 0.055 + c * h[2];
        return;
      }
      const s = heaven(dx, dy, dz, false);
      back[0] = s[0];
      back[1] = s[1];
      back[2] = s[2];
      return;
    }
    const { t, who, face } = hit,
      px = x + dx * t,
      py = y + dy * t,
      pz = z + dz * t,
      spot = place(px, py, pz, who, face),
      m = surface(who, face, px, py, pz, spot, fine, way, 9),
      s = m.base * (max(0, spot.nx * key[0] + spot.ny * key[1] + spot.nz * key[2]) * 0.7 + 0.35);
    back[0] = m.r + s * 0.55;
    back[1] = m.g + s * 0.7;
    back[2] = m.b + s;
  }

  const sharp = new Float64Array(3),
    soft = new Float64Array(3),
    gloss = new Float64Array(3),
    one = { t: 0, base: 0, guide: 0, screen: 0 };
  function look(dx, dy, dz, quick = false) {
    // one ray from the eye. A quick one leaves out the soft light and the mirrors
    way[0] = dx;
    way[1] = dy;
    way[2] = dz;
    soft.fill(0);
    gloss.fill(0);
    one.base = 0;
    one.guide = -1;
    one.screen = 0;
    if (room) {
      const {
        id,
        pane: { right: r, normal: n, like, high },
        hue,
      } = indoors;
      within.su = -1;
      room(
        id,
        rx / like,
        ry,
        dx * r[0] + dy * r[1],
        dz,
        -(dx * n[0] + dy * n[1]),
        like,
        ...hue,
        within,
        now,
        rz,
        0,
        1 / camera.k,
      );
      sharp[0] = within.r * 1.25;
      sharp[1] = within.g * 1.25;
      sharp[2] = within.b * 1.25;
      one.t = high;
      one.screen = +(within.su >= 0);
      return;
    }
    if (!meet(ox, oy, oz, dx, dy, dz, FAR, false)) {
      const s = heaven(dx, dy, dz, true);
      sharp[0] = s[0];
      sharp[1] = s[1];
      sharp[2] = s[2];
      one.t = FAR;
    } else {
      const { t, who, face } = hit,
        x = ox + dx * t,
        y = oy + dy * t,
        z = oz + dz * t,
        spot = place(x, y, z, who, face),
        { nx, ny, nz } = spot,
        m = surface(who, face, x, y, z, spot, true, way, t / camera.k),
        { base, mirror, rough } = m,
        px = x + nx * 4e-3,
        py = y + ny * 4e-3,
        pz = z + nz * 4e-3;
      sharp[0] = m.r;
      sharp[1] = m.g;
      sharp[2] = m.b;
      one.t = t;
      one.base = base;
      one.screen = +(m.id === target && m.su >= 0);
      one.guide =
        who * 256 +
        (face === TOP ? 255 : face === FOOT ? 254 : round(((atan2(ny, nx) + PI) / TAU) * 128) & 127) +
        (rough > 0.02 ? 0 : 128 * (face < TOP));
      if (m.r + m.g + m.b < 2.2) {
        const lit = nx * key[0] + ny * key[1] + nz * key[2];
        if (lit > 0 && !meet(px, py, pz, key[0], key[1], key[2], 400, true)) {
          const s = lit * 3.4 * base;
          sharp[0] += s * 0.5;
          sharp[1] += s * 0.62;
          sharp[2] += s;
        }
        if (quick) one.base = base;
        else {
          // one ray into the half of the world that this place can see
          const a = luck() * TAU,
            r2 = luck(),
            s = sqrt(r2),
            c = sqrt(1 - r2),
            flat = abs(nz) > 0.5,
            l = flat ? 1 / hypot(nz, ny) : 1 / hypot(nx, ny),
            tx = flat ? 0 : -ny * l,
            ty = flat ? nz * l : nx * l,
            tz = flat ? -ny * l : 0,
            qx = ny * tz - nz * ty,
            qy = nz * tx - nx * tz,
            qz = nx * ty - ny * tx,
            p = cos(a) * s,
            q = sin(a) * s;
          echo(px, py, pz, tx * p + qx * q + nx * c, ty * p + qy * q + ny * c, tz * p + qz * q + nz * c, false);
          for (let i = 0; i < 3; i++) soft[i] = min(3, back[i]);
          const dot = dx * nx + dy * ny + dz * nz,
            shine = mirror + (1 - mirror) * (1 - min(1, abs(dot))) ** 5 * 0.8;
          if (shine > 0.025) {
            let rx = dx - 2 * dot * nx + (luck() - 0.5) * rough,
              ry = dy - 2 * dot * ny + (luck() - 0.5) * rough,
              rz = dz - 2 * dot * nz + (luck() - 0.5) * rough;
            const k = 1 / hypot(rx, ry, rz);
            rx *= k;
            ry *= k;
            rz *= k;
            if (rx * nx + ry * ny + rz * nz > 0) {
              echo(px, py, pz, rx, ry, rz, true);
              for (let i = 0; i < 3; i++) gloss[i] = min(5, back[i]) * shine;
            }
          }
        }
      }
    }
    // the air between the towers glows, the more the further one looks through it
    const mid = -(ox * dx + oy * dy + (oz - 20) * dz),
      off = (ox + dx * mid) ** 2 + (oy + dy * mid) ** 2 + (oz + dz * mid - 20) ** 2,
      end = min(one.t, mid + 150),
      part = max(0, 0.5 * (Math.tanh((end - mid) / 42) + Math.tanh(mid / 42))), // only what lies in front of the eye
      air = 0.05 * exp(-off / 4600) * part;
    if (air > 0.0006) {
      const at = min(one.t, mid),
        h = glowAt(atan2(oy + dy * at, ox + dx * at));
      sharp[0] += air * (h[0] * 0.75 + 0.1);
      sharp[1] += air * (h[1] * 0.75 + 0.1);
      sharp[2] += air * (h[2] * 0.75 + 0.3);
    }
    // the beam that rises from the core, and the shine around it
    const flat = dx * dx + dy * dy,
      near = -(ox * dx + oy * dy) / flat,
      h = oz + dz * near;
    if (near > 0 && near < one.t && h > CORE) {
      const d2 = (ox + dx * near) ** 2 + (oy + dy * near) ** 2,
        i = exp(-(h - CORE) / 110) * (2.4 * exp(-d2 / 0.35) + 0.42 * exp(-d2 / 7) + 0.035 * exp(-d2 / 240));
      sharp[0] += i * 0.4;
      sharp[1] += i * 0.84;
      sharp[2] += i;
    }
  }

  // one row of the picture, `rays` of them for every pixel. With `more`, those pixels get that many on top that are marked as an edge
  function row(y, rays, sheet, more = 0) {
    const { wide, back: bk, right, over, k, cx, cy } = camera;
    for (let x = 0; x < wide; x++) {
      if (more && !sheet.edge[y * wide + x]) continue;
      seed = imul(y * wide + x + 1, 0x9e3779b1) | 1;
      luck();
      const j0 = luck(),
        j1 = luck(),
        p = y * wide + x,
        o = p * 3;
      let sr = 0,
        sg = 0,
        sb = 0,
        lr = 0,
        lg = 0,
        lb = 0,
        gr = 0,
        gg = 0,
        gb = 0,
        base = 0,
        depth = FAR,
        guide = -1,
        screen = 0,
        left = 1,
        seen = -1,
        c0 = 0,
        c1 = 0,
        c2 = 0;
      for (let s = more ? rays : 0; s < rays + more; s++) {
        const u = (x + ((j0 + s * 0.7548776662) % 1) - cx) / k,
          v = -(y + ((j1 + s * 0.569840291) % 1) - cy) / k;
        let dx = right[0] * u + over[0] * v - bk[0],
          dy = right[1] * u + over[1] * v - bk[1],
          dz = over[2] * v - bk[2];
        const l = 1 / hypot(dx, dy, dz);
        dx *= l;
        dy *= l;
        dz *= l;
        look(dx, dy, dz, s >= rays);
        const t = one.t;
        // clouds lie in front of some things; rays of one pixel that end at the same distance share the walk through them
        if (t === FAR || oz + dz * t < -12) {
          if (seen < 0 || abs(t - seen) > 0.02 * seen) {
            const q = clouds(ox, oy, oz, dx, dy, dz, t, luck());
            c0 = q[0];
            c1 = q[1];
            c2 = q[2];
            left = q[3];
            seen = t;
          }
        } else {
          c0 = c1 = c2 = 0;
          left = 1;
        }
        sr += min(6, sharp[0]) * left + c0;
        sg += min(6, sharp[1]) * left + c1;
        sb += min(6, sharp[2]) * left + c2;
        lr += soft[0];
        lg += soft[1];
        lb += soft[2];
        gr += gloss[0] * left;
        gg += gloss[1] * left;
        gb += gloss[2] * left;
        base += one.base * left;
        screen += one.screen;
        if (s === 0) guide = one.guide;
        if (t < depth) depth = t;
      }
      const n = 1 / rays,
        e = 1 / (rays + more);
      if (more) {
        const k = rays * e,
          mix = (sheet, at, v) => {
            sheet[at] = sheet[at] * k + v * e;
          };
        mix(sheet.sharp, o, sr);
        mix(sheet.sharp, o + 1, sg);
        mix(sheet.sharp, o + 2, sb);
        mix(sheet.screen, p, screen);
        mix(sheet.base, p, base);
        sheet.depth[p] = min(sheet.depth[p], depth);
        continue;
      }
      sheet.sharp[o] = sr * e;
      sheet.sharp[o + 1] = sg * e;
      sheet.sharp[o + 2] = sb * e;
      sheet.soft[o] = lr * n;
      sheet.soft[o + 1] = lg * n;
      sheet.soft[o + 2] = lb * n;
      sheet.gloss[o] = gr * n;
      sheet.gloss[o + 1] = gg * n;
      sheet.gloss[o + 2] = gb * n;
      sheet.screen[p] = screen * e;
      sheet.base[p] = base * e;
      sheet.depth[p] = depth;
      sheet.guide[p] = guide;
    }
  }
  return { look, meet, hit, row };
}

// where a pixel and its neighbours differ there is an edge, or something small: these need more rays
export function findEdges({ wide, high, sharp, base, edge }, y) {
  const tone = (q) => {
    const o = q * 3,
      v = 0.3 * sharp[o] + 0.6 * sharp[o + 1] + 0.1 * sharp[o + 2] + base[q] * 0.4;
    return v / (v + 0.35);
  };
  for (let x = 0; x < wide; x++) {
    let lo = 9,
      hi = 0;
    for (let j = max(0, y - 1); j <= min(high - 1, y + 1); j++)
      for (let i = max(0, x - 1); i <= min(wide - 1, x + 1); i++) {
        const t = tone(j * wide + i);
        if (t < lo) lo = t;
        if (t > hi) hi = t;
      }
    edge[y * wide + x] = +(hi - lo > 0.06);
  }
}

// ---- smoothing: a pixel asks its neighbours on the same wall, first the near ones, then further and further ones ----
const alike = (a, b) => {
  if (a >> 8 !== b >> 8) return false;
  const p = a & 255,
    q = b & 255;
  if (p === q) return true;
  if (p > 127 || q > 127) return false;
  const d = abs(p - q);
  return d < 4 || d > 124;
};
export const PASSES = [
  ["soft", 1],
  ["soft", 2],
  ["soft", 4],
  ["soft", 8],
  ["soft", 16],
  ["gloss", 1],
  ["gloss", 2],
];
export function smooth(sheet, from, to, y, pass) {
  const { wide, high, guide } = sheet,
    [what, step] = PASSES[pass];
  for (let x = 0; x < wide; x++) {
    const p = y * wide + x,
      o = p * 3,
      g = guide[p];
    if (g < 0 || (what === "gloss" && (g & 255) < 254 && g & 128)) {
      to[o] = from[o];
      to[o + 1] = from[o + 1];
      to[o + 2] = from[o + 2];
      continue;
    }
    let sum = 0,
      r = 0,
      gr = 0,
      b = 0;
    for (let j = -1; j < 2; j++) {
      const Y = y + j * step;
      if (Y < 0 || Y >= high) continue;
      for (let i = -1; i < 2; i++) {
        const X = x + i * step;
        if (X < 0 || X >= wide) continue;
        const q = Y * wide + X;
        if (q !== p && !alike(g, guide[q])) continue;
        const w = (i ? 1 : 2) * (j ? 1 : 2),
          e = q * 3;
        sum += w;
        r += from[e] * w;
        gr += from[e + 1] * w;
        b += from[e + 2] * w;
      }
    }
    to[o] = r / sum;
    to[o + 1] = gr / sum;
    to[o + 2] = b / sum;
  }
}
// everything together again
export function joined({ wide, high, sharp, soft, gloss, base }) {
  for (let p = 0, o = 0; p < wide * high; p++)
    for (let c = 0; c < 3; c++, o++) sharp[o] += soft[o] * base[p] * 3.3 * TINT[c] + soft[o] * 0.006 + gloss[o];
  return sharp;
}
