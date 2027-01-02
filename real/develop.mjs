// node develop.mjs PLANFOLDER SHOTFOLDER OUT.jpg ['{"rooms":1,...}']   the darkroom: layers of light from Blender, our sky and clouds behind them, air, lens and film
import { Worker, isMainThread, workerData, parentPort } from "node:worker_threads";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
const SRC = `${process.env.SPIN ?? "/home/rock/repos/spin-city"}/src/`;
const { sceneOf, glowAt, CORE } = await import(SRC + "scene.js"), { cameraOf, cameraFrom } = await import(SRC + "trace.js"), { skyOf } = await import(SRC + "sky.js"), { bake, cloudsOf } = await import(SRC + "clouds.js"), { jpegOf } = await import(SRC + "jpeg.js");
const { exp, min, max, hypot, atan2, log2, sqrt, abs } = Math;

if (!isMainThread) {
  // what lies behind and in front of the solid things: rows of the picture, each worker its share
  const { wide, high, camera, home, look, behind, before, far, noise, part, parts } = workerData, { eye: [ox, oy, oz], back, right, over, k, cx, cy } = camera,
    { look: heaven, key } = skyOf({ ...home, k }, {}), clouds = cloudsOf(noise, key);
  let seed = 7 + part; const luck = () => ((seed = (Math.imul(seed ^ (seed >>> 15), 0x2c1b3c6d) + 0x9e3779b9) | 0) >>> 0) / 4294967296;
  for (let y = part; y < high; y += parts) for (let x = 0; x < wide; x++) {
    const p = y * wide + x, t = far[p], solid = t < 1e8;
    for (let s = 0; s < look.rays; s++) {
      const u = (x + luck() - cx) / k, v = -(y + luck() - cy) / k; let dx = right[0] * u + over[0] * v - back[0], dy = right[1] * u + over[1] * v - back[1], dz = over[2] * v - back[2]; const l = 1 / hypot(dx, dy, dz); dx *= l; dy *= l; dz *= l;
      const sky = heaven(dx, dy, dz, true), c = clouds(ox, oy, oz, dx, dy, dz, 1e9, luck());
      for (let i = 0; i < 3; i++) behind[p * 3 + i] += (sky[i] * look.sky * c[3] + c[i] * look.clouds) / look.rays;
      if (solid && oz + dz * t < -12) { const q = clouds(ox, oy, oz, dx, dy, dz, t, luck()); for (let i = 0; i < 3; i++) before[p * 4 + i] += q[i] * look.clouds / look.rays; before[p * 4 + 3] += q[3] / look.rays; } else before[p * 4 + 3] += 1 / look.rays;
    }
  }
  parentPort.postMessage("done");
} else {
  const [planFolder, folder, out, more = "{}"] = process.argv.slice(2), plan = JSON.parse(readFileSync(`${planFolder}/plan.json`, "utf8")), { wide, high, shot, groups } = JSON.parse(readFileSync(`${folder}/shot.json`, "utf8"));
  const look = { rooms: 1, neon: 1, lamps: 1, signs: 1, key: 1, sky_light: 1, sky: 0.8, clouds: 0.8, rays: 2, haze: 0.0011, glowing: 0.5, glare: 0.05, expose: 1.2, contrast: 1.2, saturation: 1.15, grain: 1, beam: 0.35, motes: 1, traffic: true, words: false, ...JSON.parse(more) };
  const n = wide * high, scaled = (c) => { const q = wide / c.wide; return { ...c, wide, high, k: c.k * q, cx: c.cx * q, cy: c.cy * q }; }, camera = cameraFrom(scaled(plan.cameras[shot])), home = cameraOf(wide, high), plain = ({ see, ...c }) => c;
  const load = (name, Kind) => { const b = readFileSync(`${folder}/${name}.raw`); return new Kind(b.buffer, b.byteOffset, b.byteLength / Kind.BYTES_PER_ELEMENT); }, shared = (k) => new Float32Array(new SharedArrayBuffer(n * k * 4));
  const alpha = load("alpha", Float16Array), place = load("position", Float32Array), rgb = new Float32Array(n * 3), far = shared(1), behind = shared(3), before = shared(4), noise = new Float32Array(new SharedArrayBuffer(64 ** 3 * 8)); noise.set(bake());
  for (const g of groups) { const a = load(g, Float16Array), w = look[g === "sky" ? "sky_light" : g], tint = look.tint?.[g] ?? [1, 1, 1]; if (w) for (let i = 0; i < n * 3; i++) rgb[i] += a[i] * w * tint[i % 3]; }
  const [ox, oy, oz] = camera.eye;
  for (let p = 0; p < n; p++) far[p] = alpha[p] > 0.02 ? hypot(place[p * 3] - ox, place[p * 3 + 1] - oy, place[p * 3 + 2] - oz) : 1e9;
  const dusk = existsSync(`${folder}/behind.raw`) && !look.old; // the sky of heaven.c, if it is there
  if (dusk) { behind.set(load("behind", Float32Array)); before.set(load("front", Float32Array)); const h = look.heaven ?? 1; for (let i = 0; i < n * 3; i++) behind[i] *= h; for (let i = 0; i < n * 4; i++) if (i % 4 < 3) before[i] *= h; }
  const parts = dusk ? 0 : 4, mist = dusk ? look.mist ?? [0.052, 0.050, 0.098] : [0.05, 0.045, 0.13]; await Promise.all(Array.from({ length: parts }, (_, part) => new Promise((ok, no) => new Worker(fileURLToPath(import.meta.url), { workerData: { wide, high, camera: plain(camera), home: plain(home), look, behind, before, far, noise, part, parts } }).once("message", ok).once("error", no))));
  // the air: it swallows light and gives back that of the sky and of the city
  for (let y = 0, p = 0; y < high; y++) for (let x = 0; x < wide; x++, p++) {
    const u = (x + 0.5 - camera.cx) / camera.k, v = -(y + 0.5 - camera.cy) / camera.k; let dx = camera.right[0] * u + camera.over[0] * v - camera.back[0], dy = camera.right[1] * u + camera.over[1] * v - camera.back[1], dz = camera.over[2] * v - camera.back[2]; const l = 1 / hypot(dx, dy, dz); dx *= l; dy *= l; dz *= l;
    const a = min(1, alpha[p]), t = min(far[p], 1500), H = 45, z0 = oz, e = abs(dz * t) < 1e-3 ? t * exp(-max(0, z0) / H) : (H / dz) * (exp(-max(-20, z0) / H) - exp(-max(-20, z0 + dz * t) / H)), T = exp(-look.haze * max(0, e));
    const mid = -(ox * dx + oy * dy + (oz - 20) * dz), off = (ox + dx * mid) ** 2 + (oy + dy * mid) ** 2 + (oz + dz * mid - 20) ** 2, reach = min(far[p], mid + 150), seen = max(0, 0.5 * (Math.tanh((reach - mid) / 42) + Math.tanh(mid / 42))), city = look.glowing * 0.05 * exp(-off / 4600) * seen, at = min(far[p], mid), h = glowAt(atan2(oy + dy * at, ox + dx * at));
    for (let i = 0; i < 3; i++) {
      const solid = rgb[p * 3 + i] * T + (1 - T) * mist[i] * a; // the layers are already multiplied by alpha
      rgb[p * 3 + i] = (solid * before[p * 4 + 3] + before[p * 4 + i] * a) + behind[p * 3 + i] * (1 - a) + city * (dusk ? [0.95, 0.62, 0.38][i] * 0.75 + h[i] * 0.2 : h[i] * 0.7 + [0.2, 0.18, 0.3][i]);
    }
    const f = dx * dx + dy * dy, near = -(ox * dx + oy * dy) / f, up = oz + dz * near;
    if (look.beam && near > 0 && near < far[p] && up > CORE) { const d2 = (ox + dx * near) ** 2 + (oy + dy * near) ** 2, b = look.beam * exp(-(up - CORE) / 110) * (2.4 * exp(-d2 / 0.35) + 0.42 * exp(-d2 / 7) + 0.035 * exp(-d2 / 240)); rgb[p * 3] += b * 0.4; rgb[p * 3 + 1] += b * 0.84; rgb[p * 3 + 2] += b; }
  }
  const user = JSON.parse(readFileSync(new URL("../data/wesleysmyth.json", import.meta.url), "utf8")).data.user, days = user.contributionsCollection.contributionCalendar.weeks.flatMap((w) => w.contributionDays).map((d) => ({ date: d.date, count: d.contributionCount })).slice(-365);
  if (look.traffic || look.words) { const { overlay } = await import("./overlay.mjs"), only = new Float32Array(n * 3); overlay(only, far, sceneOf({ login: user.login, days }, { details: false }), camera, { words: false, cars: true, lanes: look.lanes ?? 0, still: look.still ?? true, motes: look.motes, stream: look.stream ?? true }); for (let i = 0; i < n * 3; i++) rgb[i] += only[i] * 0.8; }
  // ---- the lens: a little of all light goes astray, near and far, and none is added ----
  let levels = [{ d: rgb, w: wide, h: high }];
  for (let l = 0; l < 8 && min(levels[l].w, levels[l].h) > 12; l++) {
    const { d, w, h } = levels[l], W = w >> 1, H = h >> 1, q = new Float32Array(W * H * 3);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let i = 0; i < 3; i++) { let s = 0, m = 0; for (let b = -1; b < 3; b++) for (let a = -1; a < 3; a++) { const X = min(w - 1, max(0, 2 * x + a)), Y = min(h - 1, max(0, 2 * y + b)), g = (a === 0 || a === 1 ? 3 : 1) * (b === 0 || b === 1 ? 3 : 1); s += d[(Y * w + X) * 3 + i] * g; m += g; } q[(y * W + x) * 3 + i] = s / m; }
    levels.push({ d: q, w: W, h: H });
  }
  const many = levels.length - 1, weight = Array.from({ length: many }, (_, l) => 0.5 / many + 0.5 * 2 ** -(l + 1)), all = weight.reduce((a, b) => a + b, 0);
  let up = null;
  for (let l = many; l > 0; l--) { const { d, w, h } = levels[l], s = new Float32Array(d.length); for (let i = 0; i < d.length; i++) s[i] = (d[i] * weight[l - 1]) / all; if (up) grow(up, s, w, h); up = { d: s, w, h }; }
  const stray = new Float32Array(n * 3); grow(up, stray, wide, high);
  function grow({ d, w, h }, to, W, H) { for (let y = 0; y < H; y++) { const v = max(0, min(h - 1, y / 2 - 0.25)), j = min(h - 2, v | 0), f = v - j; for (let x = 0; x < W; x++) { const u = max(0, min(w - 1, x / 2 - 0.25)), i = min(w - 2, u | 0), g = u - i, a = (j * w + i) * 3; for (let c = 0; c < 3; c++) to[(y * W + x) * 3 + c] += (d[a + c] * (1 - g) + d[a + 3 + c] * g) * (1 - f) + (d[a + w * 3 + c] * (1 - g) + d[a + w * 3 + 3 + c] * g) * f; } } }
  // ---- film: noise that grows with the light, then AgX (matrices and curve as in three.js, MIT) ----
  const eight = new Uint8Array(n * 3); let s1 = 1; const luck = () => ((s1 = (Math.imul(s1 ^ (s1 >>> 15), 0x2c1b3c6d) + 0x9e3779b9) | 0) >>> 0) / 4294967296, bell = () => luck() + luck() + luck() + luck() - 2;
  for (let y = 0, p = 0; y < high; y++) for (let x = 0; x < wide; x++, p++) {
    const vx = (x / wide - 0.5) * 1.1, vy = (y / high - 0.5) * 1.1, shade = look.expose * (1 - 0.5 * (vx * vx + vy * vy)), o = p * 3, luma = bell(), c = [0, 0, 0];
    for (let i = 0; i < 3; i++) { const v = (rgb[o + i] * (1 - look.glare) + stray[o + i] * look.glare) * shade; c[i] = max(0, v + look.grain * sqrt(v * 1e-4 + 9e-8) * 1.7 * (luma + 0.4 * bell())); }
    eight.set(film(c, look), o);
  }
  writeFileSync(out, jpegOf(eight, wide, high, 93)); console.log(out, JSON.stringify(look));
}
function film([r, g, b], { contrast, saturation }) {
  const R = 0.6274 * r + 0.3293 * g + 0.0433 * b, G = 0.0691 * r + 0.9195 * g + 0.0113 * b, B = 0.0164 * r + 0.088 * g + 0.8956 * b;
  let c = [0.856627153315983 * R + 0.0951212405381588 * G + 0.0482516061458583 * B, 0.137318972929847 * R + 0.761241990602591 * G + 0.101439036467562 * B, 0.11189821299995 * R + 0.0767994186031903 * G + 0.811302368396859 * B];
  c = c.map((v) => { const x = min(1, max(0, (log2(max(v, 1e-10)) + 12.47393) / (4.026069 + 12.47393))), q = x * x, f = q * q; return 15.5 * f * q - 40.14 * f * x + 31.96 * f - 6.868 * q * x + 0.4298 * q + 0.1191 * x - 0.00232; });
  c = c.map((v) => max(0, v) ** contrast); const l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; c = c.map((v) => l + (v - l) * saturation);
  c = [1.1271005818144368 * c[0] - 0.11060664309660323 * c[1] - 0.016493938717834573 * c[2], -0.1413297634984383 * c[0] + 1.157823702216272 * c[1] - 0.016493938717834257 * c[2], -0.14132976349843826 * c[0] - 0.11060664309660294 * c[1] + 1.2519364065950405 * c[2]].map((v) => max(0, v) ** 2.2);
  c = [1.6605 * c[0] - 0.5876 * c[1] - 0.0728 * c[2], -0.1246 * c[0] + 1.1329 * c[1] - 0.0083 * c[2], -0.0182 * c[0] - 0.1006 * c[1] + 1.1187 * c[2]];
  return c.map((v) => { v = min(1, max(0, v)); return max(0, min(255, (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055) * 255 + 0.5)); });
}
