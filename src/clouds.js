// The sea of clouds below the city. Two small blocks of noise are baked once; every ray that looks down then walks through them.
import { glowAt, CLOUDS } from "./scene.js";
const { floor, min, max, exp, hypot, sqrt, atan2, PI, imul } = Math,
  N = 64,
  ALL = N * N * N;
export const NEAR = CLOUDS + 27,
  HIGH = 106,
  WIDE = 420,
  BOTTOM = CLOUDS - 50; // near the city no cloud is higher than NEAR, further away they tower up to HIGH; below BOTTOM it is too dark to look

const dot3 = (x, y, z, s) => {
  let h = (imul(x, 374761393) + imul(y, 668265263) + imul(z, 1274126177) + imul(s, 1103515245)) | 0;
  h = imul(h ^ (h >>> 13), 1274126177);
  h = imul(h ^ (h >>> 16), 0x2c1b3c6d);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
};
const wrap = (v, n) => ((v % n) + n) % n,
  ease = (t) => t * t * t * (t * (t * 6 - 15) + 10);

// both kinds of noise repeat without a seam after one block
function cells(x, y, z, n, seed) {
  // 1 in the middle of a cell, 0 far from every middle: round heaps
  const cx = floor(x * n),
    cy = floor(y * n),
    cz = floor(z * n);
  let best = 9;
  for (let k = -1; k < 2; k++)
    for (let j = -1; j < 2; j++)
      for (let i = -1; i < 2; i++) {
        const a = wrap(cx + i, n),
          b = wrap(cy + j, n),
          c = wrap(cz + k, n),
          dx = cx + i + dot3(a, b, c, seed) - x * n,
          dy = cy + j + dot3(a, b, c, seed + 1) - y * n,
          dz = cz + k + dot3(a, b, c, seed + 2) - z * n,
          d = dx * dx + dy * dy + dz * dz;
        if (d < best) best = d;
      }
  return max(0, 1 - sqrt(best));
}
function smooth(x, y, z, n, seed) {
  const i = floor(x * n),
    j = floor(y * n),
    k = floor(z * n),
    u = ease(x * n - i),
    v = ease(y * n - j),
    w = ease(z * n - k),
    at = (a, b, c) => dot3(wrap(i + a, n), wrap(j + b, n), wrap(k + c, n), seed);
  const mix = (a, b, t) => a + (b - a) * t;
  return mix(
    mix(mix(at(0, 0, 0), at(1, 0, 0), u), mix(at(0, 1, 0), at(1, 1, 0), u), v),
    mix(mix(at(0, 0, 1), at(1, 0, 1), u), mix(at(0, 1, 1), at(1, 1, 1), u), v),
    w,
  );
}
export function bake() {
  // the large forms, then the small ones
  const noise = new Float32Array(ALL * 2);
  for (let k = 0, o = 0; k < N; k++)
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++, o++) {
        const x = i / N,
          y = j / N,
          z = k / N,
          soft = 0.55 * smooth(x, y, z, 4, 1) + 0.3 * smooth(x, y, z, 8, 2) + 0.15 * smooth(x, y, z, 16, 3),
          heaps = 0.6 * cells(x, y, z, 4, 11) + 0.27 * cells(x, y, z, 8, 21) + 0.13 * cells(x, y, z, 16, 31);
        noise[o] = min(1, max(0, 0.35 * soft + 0.95 * heaps - 0.05));
        noise[ALL + o] = 0.6 * cells(x, y, z, 6, 41) + 0.28 * cells(x, y, z, 12, 51) + 0.12 * cells(x, y, z, 24, 61);
      }
  return noise;
}

const peak = (v) => 84 * (1 - exp(-v / 84)); // no mountain reaches HIGH, or it would be cut off flat there

export function cloudsOf(noise, key) {
  const at = (x, y, z, from) => {
    // between eight values
    x *= N;
    y *= N;
    z *= N;
    const i = floor(x),
      j = floor(y),
      k = floor(z),
      u = x - i,
      v = y - j,
      w = z - k,
      i0 = i & 63,
      i1 = (i + 1) & 63,
      j0 = (j & 63) * N,
      j1 = ((j + 1) & 63) * N,
      k0 = (k & 63) * 4096 + from,
      k1 = ((k + 1) & 63) * 4096 + from;
    const a = noise[k0 + j0 + i0],
      b = noise[k0 + j0 + i1],
      c = noise[k0 + j1 + i0],
      d = noise[k0 + j1 + i1],
      e = noise[k1 + j0 + i0],
      f = noise[k1 + j0 + i1],
      g = noise[k1 + j1 + i0],
      h = noise[k1 + j1 + i1];
    const p = a + (b - a) * u,
      q = c + (d - c) * u,
      r = e + (f - e) * u,
      s = g + (h - g) * u,
      l = p + (q - p) * v,
      m = r + (s - r) * v;
    return l + (m - l) * w;
  };
  function density(x, y, z, fine) {
    const r = hypot(x, y),
      swell = at(x / 760 + 0.3, y / 760 + 0.7, 0.37, 0),
      dish = exp(-((r / 125) ** 4)); // around the hull the clouds keep away a little
    const tower =
      r > WIDE ? min(1, (r - WIDE) / 500) * peak(max(0, at(x / 3100 + 0.1, y / 3100 + 0.45, 0.81, 0) - 0.5) * 420) : 0; // and on the horizon they stand like mountains
    const tall = 24 + tower * 0.5,
      top = CLOUDS - 8 + 36 * swell * (1 - dish) - 7 * dish + tower,
      h = (z - top) / tall;
    if (h > 0.5) return 0;
    const need = h > -1 ? max(0, 0.4 + 0.66 * h) : 0,
      wide = tower > 0 ? 210 : 165,
      d = at(x / wide, y / wide, z / 140, 0) * 1.3 - need;
    if (d <= 0) return 0;
    return fine ? max(0, d - (0.62 - at(x / 41, y / 41, z / 41, ALL)) * 0.62 * max(0, 1 - d * 1.3)) : d;
  }
  const out = new Float64Array(4); // light, and how much of what lies behind is left
  // from the eye as far as `most`
  return function through(ox, oy, oz, dx, dy, dz, most, luck) {
    out[0] = out[1] = out[2] = 0;
    out[3] = 1;
    let t = 0,
      end = most;
    const a = dx * dx + dy * dy,
      b = ox * dx + oy * dy,
      d2 = b * b - a * (ox * ox + oy * oy - WIDE * WIDE),
      out1 = (-b + sqrt(max(0, d2))) / a; // where the ray leaves the calm zone
    t = dz < -1e-5 ? min((NEAR - oz) / dz, out1) : out1;
    if (oz + dz * t > HIGH && dz >= 0) return out;
    if (dz > 1e-5) end = min(end, (HIGH - oz) / dz);
    else if (dz < -1e-5) end = min(end, (BOTTOM - oz) / dz);
    if (t >= end) return out;
    end = min(end, t + 3200);
    let left = 1,
      empty = 0;
    t += (1.5 + t * 0.006) * luck;
    for (let n = 0; n < 130 && t < end && left > 0.015; n++) {
      const x = ox + dx * t,
        y = oy + dy * t,
        z = oz + dz * t,
        step = 1.6 + t * 0.008,
        d = density(x, y, z, t < 900);
      if (d <= 0.002) {
        empty++;
        t += step * (empty > 3 ? 2.2 : 1);
        continue;
      }
      empty = 0;
      const r = hypot(x, y) || 1,
        sun =
          density(x + key[0] * 9, y + key[1] * 9, z + key[2] * 9, false) +
          0.6 * density(x + key[0] * 24, y + key[1] * 24, z + key[2] * 24, false),
        in1 = (60 - r) / 60,
        sx = (x / r) * in1,
        sy = (y / r) * in1,
        l = 1 / hypot(sx, sy, 0.9),
        home = density(x + sx * l * 8, y + sy * l * 8, z + 0.9 * l * 8, false);
      // three lights: the far sun, the city with the colours of its year, and the engine in the middle
      const moon = 0.34 * exp(-sun * 5.5) + 0.045 * exp(-sun * 1.2),
        far = max(0, r - 88),
        deep = max(0, CLOUDS + 4 - z),
        city = (0.95 * exp(-far / 42) + 0.12 * exp(-far / 190)) * exp(-home * 2.6) * exp(-deep / 30),
        core = 1.7 * exp(-r / 20) * exp(-deep / 60),
        h = glowAt(atan2(y, x)),
        low = exp(-deep / 26) * 0.5 + 0.5;
      const haze = 1 - exp(-((t / 1500) ** 1.5)),
        thick = 1 - exp(-d * step * 0.16);
      const red = moon * 0.34 + 0.007 * low + city * (h[0] * 0.55 + 0.06) + core * 0.25,
        green = moon * 0.38 + 0.0075 * low + city * (h[1] * 0.55 + 0.06) + core * 0.75,
        blue = moon * 0.72 + 0.028 * low + city * (h[2] * 0.55 + 0.1) + core;
      const part = left * thick;
      out[0] += part * (red * (1 - haze) + 0.05 * haze);
      out[1] += part * (green * (1 - haze) + 0.041 * haze);
      out[2] += part * (blue * (1 - haze) + 0.15 * haze);
      left *= 1 - thick;
      t += step;
    }
    out[3] = left < 0.02 ? 0 : left;
    return out;
  };
}
