// The sky: stars, a veil of dust, and a planet with rings that hangs low behind the city.
const { sqrt, abs, floor, min, max, exp, cos, sin, atan2, asin, imul, hypot } = Math;
const chance = (x, y, s) => {
  let h = (imul(x | 0, 374761393) + imul(y | 0, 668265263) + imul(s, 1442695041)) | 0;
  h = imul(h ^ (h >>> 13), 1274126177);
  h = imul(h ^ (h >>> 16), 0x2c1b3c6d);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
};
const soft = (x, y, s) => {
  const i = floor(x),
    j = floor(y),
    u = x - i,
    v = y - j,
    a = u * u * (3 - 2 * u),
    b = v * v * (3 - 2 * v);
  return (
    (chance(i, j, s) * (1 - a) + chance(i + 1, j, s) * a) * (1 - b) +
    (chance(i, j + 1, s) * (1 - a) + chance(i + 1, j + 1, s) * a) * b
  );
};
const dust = (x, y, s) =>
  0.5 * soft(x, y, s) +
  0.25 * soft(x * 2.03 + 17, y * 2.03, s) +
  0.125 * soft(x * 4.1, y * 4.1 + 31, s) +
  0.0625 * soft(x * 8.3 + 5, y * 8.3, s) +
  0.04 * soft(x * 16.7, y * 16.7 + 3, s);
const unit = (v) => {
    const l = hypot(...v);
    return v.map((x) => x / l);
  },
  cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

// where the lights and the planet are, seen from the camera of the picture
export function heavens({ back, right }, { side = 0.3, rise = 0.105, size = 0.27 } = {}) {
  const ahead = unit([-back[0], -back[1], 0]),
    key = unit([-0.86 * right[0] + 0.16 * back[0], -0.86 * right[1] + 0.16 * back[1], 0.5]);
  const sun = unit([-0.8 * right[0] + 0.32 * back[0], -0.8 * right[1] + 0.32 * back[1], 0.42]),
    home = unit([ahead[0] + right[0] * side, ahead[1] + right[1] * side, rise]),
    R = sin(size);
  const pole = unit([0.34 * right[0] + 0.3 * back[0], 0.34 * right[1] + 0.3 * back[1], 1]),
    px = unit(cross(pole, home)),
    py = cross(pole, px);
  return { key, sun, home, R, size, pole, px, py, right };
}

export function skyOf(camera, planet) {
  const { key, sun, home, R, size, pole, px, py, right } = heavens(camera, planet),
    fine1 = 1 / camera.k;
  const sky = new Float64Array(3);
  function look(dx, dy, dz, fine) {
    const up = max(0, dz),
      low = exp(-up * 7),
      mid = exp(-up * 2.2),
      c0 = dx * home[0] + dy * home[1] + dz * home[2];
    const near = exp((c0 - 1) * 7); // the planet lights the sky around it
    sky[0] = 0.0022 + 0.034 * low + 0.008 * mid + near * 0.02;
    sky[1] = 0.003 + 0.028 * low + 0.007 * mid + near * 0.016;
    sky[2] = 0.0095 + 0.1 * low + 0.03 * mid + near * 0.05;
    if (!fine) {
      const p = exp((c0 - 1) * 26);
      sky[0] += p * 0.16;
      sky[1] += p * 0.13;
      sky[2] += p * 0.3;
      return sky;
    }
    // the planet, and its rings in front of it and behind
    const d = c0 * c0 - 1 + R * R,
      t = c0 > 0 && d > 0 ? c0 - sqrt(d) : 9,
      n = dx * pole[0] + dy * pole[1] + dz * pole[2],
      hp = home[0] * pole[0] + home[1] * pole[1] + home[2] * pole[2],
      s = hp / (n || 1e-9);
    let open = 1,
      rr = 0,
      rg = 0,
      rb = 0;
    if (s > 0 && s < 4) {
      const qx = dx * s - home[0],
        qy = dy * s - home[1],
        qz = dz * s - home[2],
        rad = hypot(qx, qy, qz) / R;
      if (rad > 1.32 && rad < 2.45 && s < t) {
        const wide = (fine1 / R) * 1.2,
          band = 0.35 + 0.65 * soft(rad * 34, 2.5, 5) * (0.55 + 0.45 * soft(rad * 140, 7.5, 6)),
          gap = rad > 1.93 && rad < 2.02 ? 0.07 : 1,
          edge = min(1, (rad - 1.32) / (0.06 + wide), (2.45 - rad) / (0.1 + wide)),
          b = qx * sun[0] + qy * sun[1] + qz * sun[2],
          off = hypot(qx - b * sun[0], qy - b * sun[1], qz - b * sun[2]),
          dark = b < 0 ? min(1, max(0.03, (off / R - 0.96) * 14)) : 1;
        const a = band * gap * edge * 0.8;
        open = 1 - a;
        rr = a * dark * 0.42;
        rg = a * dark * 0.36;
        rb = a * dark * 0.5;
      }
    }
    if (t < 9) {
      const nx = (dx * t - home[0]) / R,
        ny = (dy * t - home[1]) / R,
        nz = (dz * t - home[2]) / R,
        lit = nx * sun[0] + ny * sun[1] + nz * sun[2],
        day = max(0, lit + 0.06) ** 0.85,
        lat = asin(max(-1, min(1, nx * pole[0] + ny * pole[1] + nz * pole[2]))),
        lon = atan2(nx * py[0] + ny * py[1] + nz * py[2], nx * px[0] + ny * px[1] + nz * px[2]);
      const swirl = dust(lon * 2.6 + 4, lat * 9, 8),
        belt = dust(lat * 7 + swirl * 1.15, lon * 0.5 + swirl * 0.4, 9),
        thin = dust(lat * 26 + swirl * 1.4, lon * 1.4, 12),
        tone = 0.35 + 0.95 * belt + 0.35 * (thin - 0.45),
        warm = max(0, min(1, (belt - 0.36) * 3.4)),
        face = max(0, -(dx * nx + dy * ny + dz * nz)),
        rim = (1 - face) ** 3.2;
      // the rings throw a thin shadow on the clouds of the planet
      const k =
          -(nx * pole[0] + ny * pole[1] + nz * pole[2]) /
          (sun[0] * pole[0] + sun[1] * pole[1] + sun[2] * pole[2] || 1e-9),
        far = hypot(nx + sun[0] * k, ny + sun[1] * k, nz + sun[2] * k),
        veil = k > 0 && far > 1.32 && far < 2.45 ? 0.5 + 0.35 * soft(far * 34, 2.5, 5) : 1,
        light = day * veil * (0.25 + 0.75 * face ** 0.4);
      sky[0] = light * tone * (0.2 + 0.34 * warm) + rim * max(0, lit + 0.25) * 0.3;
      sky[1] = light * tone * (0.17 + 0.16 * warm) + rim * max(0, lit + 0.25) * 0.46;
      sky[2] = light * tone * (0.42 + 0.06 * warm) + rim * max(0, lit + 0.25) * 1.15;
      sky[0] += 0.0022 + 0.03 * low;
      sky[1] += 0.003 + 0.024 * low;
      sky[2] += 0.0095 + 0.09 * low;
    } else {
      const off = Math.acos(min(1, c0)) - size,
        edge =
          exp(-off * 34) *
          0.2 *
          max(0, 0.3 - ((dx - home[0]) * sun[0] + (dy - home[1]) * sun[1] + (dz - home[2]) * sun[2]) * -2.6);
      sky[0] += edge * 0.3;
      sky[1] += edge * 0.55;
      sky[2] += edge * 1.3;
      const a = atan2(dy, dx),
        e = asin(dz),
        way = dz * 0.8 - (dx * right[0] + dy * right[1]) * 0.62 - 0.22,
        veil = exp(-way * way * 16),
        m = dust(a * 5 + 3, e * 5, 3),
        fil = dust(a * 11 + m * 3, e * 11 + m * 2, 4),
        mist = veil * max(0, m * 1.5 - 0.35) * (0.35 + fil);
      sky[0] += mist * 0.07;
      sky[1] += mist * 0.035;
      sky[2] += mist * 0.125;
      for (const [size2, many, dim, s2] of [
        [0.011, 0.2 + veil * 0.45, 0.3, 1],
        [0.06, 0.22, 1.1, 2],
      ]) {
        // stars, as small as a pixel allows
        const x = (a * cos(e)) / size2,
          y = e / size2,
          i = floor(x),
          j = floor(y),
          h = chance(i, j, s2 * 7);
        if (h > many) continue;
        const sx = i + 0.2 + 0.6 * chance(i, j, s2 * 7 + 1),
          sy = j + 0.2 + 0.6 * chance(i, j, s2 * 7 + 2),
          far2 = ((x - sx) ** 2 + (y - sy) ** 2) * (size2 / fine1) ** 2,
          b = dim * chance(i, j, s2 * 7 + 3) ** 9 + 0.03 * dim,
          big = 0.5 + b * 0.55,
          g = b * exp(-far2 / (big * big)) * 2.2,
          c = chance(i, j, s2 * 7 + 4);
        sky[0] += g * (c > 0.6 ? 1 : 0.72);
        sky[1] += g * 0.86;
        sky[2] += g * (c > 0.6 ? 0.74 : 1.1);
      }
    }
    const clear = 1 - exp(-max(0, dz - 0.004) * 13); // the air above the horizon swallows what stands low
    sky[0] = (sky[0] * open + rr) * clear + (1 - clear) * 0.05;
    sky[1] = (sky[1] * open + rg) * clear + (1 - clear) * 0.041;
    sky[2] = (sky[2] * open + rb) * clear + (1 - clear) * 0.15;
    return sky;
  }
  return { look, key };
}
