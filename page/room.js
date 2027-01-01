// The room of src/room.js, in the language of graphics cards: the same people in the same windows.
import { DEEP, SIDE, TOP, LAMP, WIDE, HIGH } from "../src/room.js";
import { shelf, ROW } from "../src/shelf.js";
import { SIGNS } from "../src/details.js";
const f = (v) => (Number.isInteger(v) ? v + ".0" : String(v));
export const room = `
uniform int uHost; // the window one flies into: whoever lives there gets up and waves
int rId, rWho;
float rCloth, rWide, rTime, rSx, rSz, rCt, rSt, rPlant, rPx, rUp, rPlace, rLong, rEars;
bool rWave, rCat, rBare, rDuck, rReads;
float rBest, rGone;
int rMat;
float luck(int n) { return chance(rId, n, 77); }
float cube(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float limb(vec3 p, vec3 a, vec3 b, float r) {
  vec3 d = b - a;
  return length(p - a - d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0)) - r;
}
float egg(vec3 p, vec3 s) { return (length(p / s) - 1.0) * min(s.x, min(s.y, s.z)); }
float leaf(vec3 p, vec3 s, float drop) {
  p.y += drop * p.x * p.x;
  float k = length(p / s);
  return k * (k - 1.0) / (length(p / s / s) + 1e-6);
}
uniform usampler2D uTitles;
float hypot(float a, float b) { return length(vec2(a, b)); }
int cell(float v) { return int(floor(v)); }
float glyph(int c, float u, float v, float size) {
  return u < 0.0 || u > 1.0 || v < 0.0 || v > 1.0 ? 0.0 : textureLod(uAtlas, vec2((float(c) + clamp(u, 0.02, 0.98)) / ${f(SIGNS.length)}, v), max(0.0, log2(size * 60.0))).r;
}
float digit(int n, float u, float v, float size) { return glyph(27 + n % 10, u, v, size); }
int title(int n, int k) { return int(texelFetch(uTitles, ivec2(n * 16 + k, 0), 0).r); }
float red, green, blue;
void shelves(float x, float y, float wide, int bays, int rows, bool bare, float sx, float sy, int id, float size) {
  green = blue = 0.0;
  ${shelf}
}
void near(float d, int k) { if (d < rBest) { rBest = d; rMat = k; } }
void enter(int id, float wide, float now) {
  rId = id;
  rWide = wide;
  rTime = now;
  bool mine = id == uHost;
  float k = mine ? 0.9 : luck(5), t = luck(6);
  rWho = k < 0.84 ? 0 : k < 0.95 ? 1 : 2;
  rWave = mine || luck(9) < 0.5;
  rPlace = luck(1);
  rCat = rWho == 2 || (!mine && luck(10) < 0.07);
  rCloth = mine ? 0.5 : luck(22);
  if (rWho == 1 && rCloth > 0.9) rCloth = 0.5;
  rLong = luck(13);
  rBare = luck(12) < 0.5;
  rEars = luck(14);
  float way = rWho > 0 || wide < 0.85 || t < 0.36 ? 0.0 : t < 0.68 ? 1.0 : -1.0; rCt = way == 0.0 ? 1.0 : 0.0; rSt = way;
  rSx = wide * (0.5 + (rWho > 0 ? (rPlace < 0.5 ? -0.16 : 0.16) : way != 0.0 ? 0.0 : (rPlace - 0.5) * 0.3)) - way * 0.24;
  rSz = rWho > 0 ? 0.72 : way != 0.0 ? 0.52 + 0.16 * luck(2) : 0.42;
  rGone = rWho > 0 ? (rPlace < 0.5 ? -0.3 : 0.3) : 0.0;
  rDuck = luck(23) < 0.4;
  rReads = luck(24) < 0.45;
  rPlant = luck(7) < 0.5 ? 1.0 : 0.0;
  rPx = (luck(8) < 0.5) == (way > 0.0) ? 0.02 : wide - 0.02;
  rUp = sin(now * 7.0 + float(id));
}
void hand(vec3 p) {
  float far = length(p - vec3(0, 0.014, 0)) - 0.06; if (far > 0.02) { near(far, 4); return; }
  near(egg(p, vec3(0.0195, 0.023, 0.009)), 4);
  near(limb(p, vec3(-0.0145, 0.012, 0), vec3(-0.025, 0.046, 0.002), 0.0048), 4);
  near(limb(p, vec3(-0.005, 0.014, 0), vec3(-0.0085, 0.055, 0.002), 0.005), 4);
  near(limb(p, vec3(0.005, 0.014, 0), vec3(0.0085, 0.053, 0.002), 0.005), 4);
  near(limb(p, vec3(0.0145, 0.01, 0), vec3(0.024, 0.042, 0.002), 0.0045), 4);
  near(limb(p, vec3(-0.012, -0.006, 0.002), vec3(-0.034, 0.016, 0.006), 0.0055), 4);
}
void head(vec3 p) {
  float far = length(p) - 0.118; if (far > 0.03) { near(far, 4); return; }
  near(egg(p, vec3(0.046, 0.057, 0.052)), 4);
  near(egg(p - vec3(0, -0.028, 0.01), vec3(0.034, 0.035, 0.038)), 4);
  near(egg(p - vec3(0, -0.007, 0.05), vec3(0.0075, 0.011, 0.01)), 4);
  near(egg(vec3(abs(p.x) - 0.046, p.y + 0.003, p.z), vec3(0.007, 0.013, 0.009)), 4);
  near(max(egg(p - vec3(0, 0.012, -0.008), vec3(0.053, 0.06, 0.058)), (p.z - 0.022) * 0.8 - (p.y - 0.018) * 0.6), 5);
  if (rLong < 0.4) near(egg(p + vec3(0, 0.03, 0.035), vec3(0.05, 0.075, 0.026)), 5);
  else if (rLong < 0.55) near(egg(p - vec3(0, 0.068, -0.02), vec3(0.024, 0.022, 0.024)), 5);
  else if (rLong < 0.7) near(max(egg(p - vec3(0, 0.018, -0.008), vec3(0.064, 0.066, 0.064)), (p.z - 0.026) * 0.8 - (p.y - 0.022) * 0.6) + 0.0022 * sin(p.x * 110.0) * sin(p.y * 110.0) * sin(p.z * 110.0), 5);
  if (rEars < 0.3) {
    near(cube(vec3(abs(p.x) - 0.052, p.yz), vec3(0.007, 0.018, 0.016)) - 0.005, 2);
    near(max(max(abs(length(p.xy) - 0.064) - 0.005, abs(p.z) - 0.007), -p.y), 2);
  }
}
float things(vec3 q) {
  rBest = 9.0;
  float id = float(rId);
  vec3 p = vec3((q.x - rSx) * rCt - (q.z - rSz) * rSt, q.y, (q.x - rSx) * rSt + (q.z - rSz) * rCt), s = vec3(abs(p.x), p.yz), c = p - vec3(rGone, 0, 0);
  float k = p.x < 0.0 ? -1.0 : 1.0;
  float desk = cube(p - vec3(0, 0.32, 0.3), vec3(rWho > 0 ? 0.44 : 0.36, 0.34, 0.5)), sits = rWho == 0 ? cube(p - vec3(0, 0.33, 0.1), vec3(0.16, 0.36, 0.24)) : 9.0, green = rPlant > 0.0 ? length(q.xz - vec2(rPx, 1.08)) - 0.2 : 9.0;
  if (desk >= 0.12) near(desk, 2);
  else {
    near(cube(p - vec3(0, 0.3, 0.42), vec3(0.34, 0.012, 0.17)), 1);
    near(cube(s - vec3(0.32, 0.15, 0.42), vec3(0.012, 0.15, 0.15)), 2);
    near(cube(p - vec3(0, 0.495, 0.5), vec3(0.188, 0.108, 0.008)) - 0.004, 6);
    near(cube(p - vec3(0, 0.35, 0.51), vec3(0.02, 0.05, 0.01)), 2);
    near(cube(p - vec3(0, 0.316, 0.5), vec3(0.07, 0.004, 0.045)), 2);
    near(cube(p - vec3(0, 0.317, 0.335), vec3(0.1, 0.005, 0.034)), 16);
    near(max(length(p.xz - vec2(0.24, 0.36)) - 0.019, abs(p.y - 0.335) - 0.024), 9);
    near(egg(p - vec3(0.15, 0.318, 0.335), vec3(0.016, 0.01, 0.024)), 2);
    near(cube(p - vec3(-0.2, 0.314, 0.35), vec3(0.05, 0.002, 0.07)), 12);
    near(max(length(p.xz - vec2(-0.27, 0.47)) - 0.016, abs(p.y - 0.335) - 0.022), 2);
    near(limb(p, vec3(-0.272, 0.33, 0.47), vec3(-0.285, 0.395, 0.475), 0.0035), 13);
    near(limb(p, vec3(-0.266, 0.33, 0.47), vec3(-0.255, 0.39, 0.46), 0.0035), 13);
    if (rDuck) {
      near(egg(p - vec3(0.1, 0.624, 0.5), vec3(0.024, 0.017, 0.016)), 14);
      near(egg(p - vec3(0.086, 0.647, 0.5), vec3(0.013, 0.013, 0.012)), 14);
    }
    if (rReads) {
      near(max(length(p.xz - vec2(0.3, 0.5)) - 0.03, abs(p.y - 0.317) - 0.005), 2);
      near(limb(p, vec3(0.3, 0.32, 0.5), vec3(0.31, 0.5, 0.52), 0.005), 2);
      near(limb(p, vec3(0.31, 0.5, 0.52), vec3(0.27, 0.58, 0.42), 0.005), 2);
      near(egg(p - vec3(0.265, 0.575, 0.405), vec3(0.03, 0.018, 0.03)), 15);
    }
    near(cube(c - vec3(0, 0.2, 0), vec3(0.085, 0.014, 0.085)) - 0.01, 2);
    near(cube(c - vec3(0, 0.37, -0.105), vec3(0.075, 0.1, 0.006)) - 0.012, 2);
    near(limb(c, vec3(0, 0.03, 0), vec3(0, 0.2, 0), 0.011), 2);
    near(limb(vec3(abs(c.x), c.yz), vec3(0.108, 0.285, -0.04), vec3(0.108, 0.285, 0.045), 0.009), 2);
    near(limb(vec3(abs(c.x), c.yz), vec3(0.108, 0.28, 0), vec3(0.08, 0.2, 0), 0.006), 2);
    near(cube(c - vec3(0, 0.02, 0), vec3(0.1, 0.006, 0.012)) - 0.004, 2);
    near(cube(c - vec3(0, 0.02, 0), vec3(0.012, 0.006, 0.1)) - 0.004, 2);
  }
  if (sits >= 0.1) near(sits, 3);
  else {
    float hand = 0.342 + 0.006 * sin(rTime * 11.0 + id + k * 1.7);
    near(egg(p - vec3(0, 0.345, -0.01), vec3(0.085, 0.145, 0.06)), 3);
    near(limb(s, vec3(0.05, 0.445, 0), vec3(0.075, 0.435, 0), 0.034), 3);
    near(limb(p, vec3(0, 0.46, 0.005), vec3(0, 0.52, 0.015), 0.02), 4);
    near(limb(s, vec3(0.098, 0.43, 0.005), vec3(0.118, 0.325, 0.09), 0.024), 3);
    near(limb(s, vec3(0.118, 0.325, 0.09), vec3(0.05, hand, 0.27), 0.018), rBare ? 4 : 3);
    near(egg(s - vec3(0.045, hand, 0.3), vec3(0.02, 0.011, 0.03)), 4);
    head(p - vec3(0, 0.575 + 0.004 * rUp, 0.022));
    near(limb(s, vec3(0.045, 0.235, 0.02), vec3(0.055, 0.235, 0.2), 0.036), 11);
    near(limb(s, vec3(0.055, 0.235, 0.2), vec3(0.055, 0.04, 0.22), 0.027), 11);
    near(egg(s - vec3(0.055, 0.018, 0.25), vec3(0.024, 0.018, 0.05)), 9);
  }
  if (rWho == 1) {
    vec3 a = vec3(q.x - rWide * (rPlace < 0.5 ? 0.66 : 0.34), q.y, 0.2 - q.z), b = vec3(abs(a.x), a.yz);
    float far = cube(a - vec3(0, 0.4, 0), vec3(0.2, 0.42, 0.1));
    if (far < 0.08) {
      float wide = 0.074 + 0.1 * max(0.0, a.y - 0.4), thick = 0.056 - 0.25 * max(0.0, a.y - 0.52); int sleeve = rBare ? 4 : 3;
      near(limb(b, vec3(0.041, 0.36, 0), vec3(0.049, 0.2, 0.004), 0.036), 11);
      near(limb(b, vec3(0.049, 0.2, 0.004), vec3(0.052, 0.055, 0), 0.029), 11);
      near(egg(a - vec3(0, 0.375, 0), vec3(0.08, 0.05, 0.054)), 11);
      near(egg(b - vec3(0.054, 0.02, 0.026), vec3(0.027, 0.021, 0.055)), 9);
      near(cube(b - vec3(0.054, 0.005, 0.026), vec3(0.018, 0.003, 0.044)) - 0.006, 2);
      near(max(max((length(vec2(a.x / wide, a.z / thick)) - 1.0) * thick * 0.9, 0.378 - a.y), a.y - 0.606), 3);
      near(limb(b, vec3(0.05, 0.595, 0), vec3(0.078, 0.582, 0), 0.032), 3);
      near(limb(b, vec3(0.014, 0.628, 0), vec3(0.06, 0.604, 0), 0.018), 3);
      near(limb(a, vec3(0, 0.6, 0), vec3(0, 0.67, 0.005), 0.021), 4);
      head(a - vec3(0, 0.73, 0));
      near(limb(a, vec3(-0.1, 0.58, 0), vec3(-0.125, 0.45, 0.012), 0.025), 3);
      near(limb(a, vec3(-0.125, 0.45, 0.012), vec3(-0.122, 0.345, 0.03), 0.018), sleeve);
      near(egg(a - vec3(-0.121, 0.314, 0.036), vec3(0.013, 0.028, 0.019)), 4);
      near(limb(a, vec3(-0.113, 0.335, 0.046), vec3(-0.108, 0.31, 0.054), 0.006), 4);
      if (rWave) {
        float sway = 0.035 * sin(rTime * 6.0 + id);
        near(limb(a, vec3(0.1, 0.58, 0), vec3(0.165, 0.5, 0.03), 0.025), 3);
        near(limb(a, vec3(0.165, 0.5, 0.03), vec3(0.175 + sway, 0.635, 0.05), 0.0185), sleeve);
        hand(a - vec3(0.177 + sway * 1.3, 0.668, 0.053));
      }
      else {
        near(limb(a, vec3(0.1, 0.58, 0), vec3(0.13, 0.46, 0.02), 0.025), 3);
        near(limb(a, vec3(0.13, 0.46, 0.02), vec3(0.06, 0.5, 0.09), 0.0185), sleeve);
        near(egg(a - vec3(0.05, 0.508, 0.094), vec3(0.018, 0.02, 0.014)), 4);
        near(max(length(a.xz - vec2(0.035, 0.1)) - 0.02, abs(a.y - 0.515) - 0.026), 9);
      }
    } else near(far, 3);
  }
  if (rCat) {
    vec3 a = vec3(q.x - rWide * (0.25 + 0.5 * rPlace), q.y, 0.1 - q.z), b = vec3(abs(a.x), a.yz);
    float far = cube(a - vec3(0.03, 0.13, 0), vec3(0.13, 0.15, 0.08));
    if (far < 0.06) {
      near(egg(a - vec3(0, 0.085, -0.012), vec3(0.056, 0.09, 0.06)), 10);
      near(egg(b - vec3(0.022, 0.045, 0.035), vec3(0.014, 0.05, 0.016)), 10);
      near(egg(a - vec3(0, 0.196, 0.012), vec3(0.046, 0.04, 0.04)), 10);
      near(limb(b, vec3(0.027, 0.222, -0.012), vec3(0.034, 0.248, -0.012), 0.008), 10);
      near(limb(a, vec3(0.04, 0.014, 0.03), vec3(0.12, 0.016, 0.01), 0.012), 10);
      near(limb(a, vec3(0.12, 0.016, 0.01), vec3(0.145, 0.06 + 0.03 * sin(rTime * 1.6 + id), 0), 0.011), 10);
    } else near(far, 10);
  }
  if (green >= 0.1) near(green, 8);
  else {
    vec3 a = vec3(abs(q.x - rPx), q.y, abs(q.z - 1.08));
    near(max(length(a.xz) - 0.05 - 0.15 * a.y, abs(a.y - 0.07) - 0.07), 9);
    near(limb(a, vec3(0, 0.14, 0), vec3(0.03, 0.42, 0.02), 0.008), 1);
    near(limb(a, vec3(0.03, 0.42, 0.02), vec3(0.012, 0.66, 0.01), 0.006), 1);
    near(leaf(a - vec3(0.095, 0.44, 0.022), vec3(0.088, 0.007, 0.034), 3.0), 8);
    near(leaf(a.zyx - vec3(0.088, 0.5, 0.022), vec3(0.078, 0.007, 0.032), 3.2), 8);
    near(leaf(a - vec3(0.08, 0.575, 0.022), vec3(0.074, 0.007, 0.03), 3.5), 8);
    near(leaf(a.zyx - vec3(0.068, 0.64, 0.022), vec3(0.06, 0.006, 0.026), 4.0), 8);
    near(leaf(a.yxz - vec3(0.75, 0.012, 0.012), vec3(0.075, 0.006, 0.026), 2.0), 8);
  }
  near(egg(q - vec3(rWide * 0.5, ${f(LAMP[0])}, ${f(LAMP[1])}), vec3(0.06, 0.042, 0.06)), 7);
  near(limb(q, vec3(rWide * 0.5, ${f(LAMP[0])}, ${f(LAMP[1])}), vec3(rWide * 0.5, 1.1, ${f(LAMP[1])}), 0.004), 2);
  return rBest;
}
vec3 cloth(float q) {
  return q < 1.0 ? vec3(0.75, 0.16, 0.2) : q < 2.0 ? vec3(0.12, 0.35, 0.7) : q < 3.0 ? vec3(0.9, 0.62, 0.16) : q < 4.0 ? vec3(0.2, 0.55, 0.42) : q < 5.0 ? vec3(0.55, 0.3, 0.75) : vec3(0.85, 0.85, 0.88);
}
float rLit = 0.0;
uniform sampler2D uPicture;
uniform float uShown; // the whole city, as soon as there is a picture of it, and how wide it is compared to its height
vec3 cityOn(vec2 at) {
  rLit = 1.0;
  if (uShown > 0.0) { // it keeps its shape: what is narrower or wider than the screen leaves a dark edge
    vec2 q = (at - 0.5) * vec2(max(1.0, ${f(WIDE / HIGH)} / uShown), max(1.0, uShown / ${f(WIDE / HIGH)})) + 0.5;
    return abs(q.x - 0.5) > 0.5 || abs(q.y - 0.5) > 0.5 ? vec3(0.01, 0.01, 0.02) : pow(texture(uPicture, vec2(q.x, 1.0 - q.y)).rgb, vec3(2.2)) * 0.6;
  }
  float up = 1.0 - at.y, hill = (at.x - 0.6) / 0.17, tall = 0.24 + 0.6 * exp(-hill * hill) * (0.4 + 0.6 * chance(int(floor(at.x * 70.0)), 3, 4));
  bool gold = at.x > 0.52;
  if (abs(at.x - 0.56) < 0.27 && up > 0.2 && up < tall) return (chance(int(floor(at.x * 210.0)), int(floor(at.y * 118.0)), 5) > 0.45 ? 1.0 : 0.12) * (gold ? vec3(1.1, 0.72, 0.3) : vec3(0.15, 0.8, 0.75));
  if (length(vec2((at.x - 0.56) / 0.33, (up - 0.19) / 0.07)) < 1.0) return vec3(0.07, 0.1, 0.16);
  if (length(vec2((at.x - 0.76) * 1.78, up - 0.84)) < 0.33) return vec3(0.42, 0.3, 0.62);
  return vec3(0.1, 0.07, 0.3) + vec3(0.1, 0.1, 0.2) * at.y;
}
vec3 hair() {
  float q = luck(17);
  return q < 0.45 ? vec3(0.05, 0.035, 0.03) : q < 0.7 ? vec3(0.26, 0.14, 0.07) : q < 0.85 ? vec3(0.75, 0.52, 0.24) : q < 0.93 ? vec3(0.6, 0.2, 0.08) : vec3(0.55, 0.55, 0.6);
}
vec3 face(vec3 c, float x, float y) { // eyes that blink, brows, a mouth; some wear a beard or glasses
  float a = abs(x), ex = a - 0.018, ey = y - 0.004, lid = length(vec2(ex / 0.0088, ey / 0.0064)), iris = length(vec2(ex, ey)), q = luck(29);
  bool laughs = rWave && rWho == 1;
  if (length(vec2(a - 0.028, (y + 0.014) * 1.2)) < 0.009) c.gb *= 0.88;
  if (luck(28) < 0.2 && (y < -0.013 - 0.9 * max(0.0, 0.02 - a) || (a < 0.017 && abs(y + 0.0175) < 0.0032))) c = mix(c, hair(), 0.8);
  if (laughs && a < 0.0185 && y < -0.022 + x * x * 5.0 && y > -0.0365 + x * x * 42.0) c = y > -0.0275 + x * x * 5.0 ? vec3(0.92) : vec3(0.35, 0.05, 0.07);
  else if (!laughs && a < 0.016 && abs(y + 0.027 - x * x * 9.0) < 0.0021) c = vec3(0.45, 0.12, 0.12);
  if (fract(rTime * 0.3 + float(rId) * 0.37) < 0.035) {
    if (abs(ey + 0.002 - ex * ex * 30.0) < 0.0012 && abs(ex) < 0.0088) c = vec3(0.05);
  }
  else if (lid < 1.0) {
    c = iris < 0.0023 ? vec3(0.015) : iris < 0.0047 ? (q < 0.6 ? vec3(0.2, 0.1, 0.04) : q < 0.8 ? vec3(0.12, 0.35, 0.6) : vec3(0.12, 0.3, 0.14)) : vec3(0.92);
    if (length(vec2(x - (x < 0.0 ? -0.018 : 0.018) - 0.0016, ey - 0.0019)) < 0.0011) c = vec3(1.6);
  }
  else if (lid < 1.28 && ey > 0.0) c = vec3(0.05);
  if (abs(y - 0.0172 + ex * ex * 20.0) < 0.0017 && abs(ex) < 0.0115) c = mix(c, hair(), 0.9);
  if (luck(27) < 0.28 && (abs(iris - 0.0128) < 0.0013 || (a < 0.0055 && abs(ey - 0.002) < 0.0011) || (a > 0.03 && abs(ey - 0.002) < 0.0012))) c = vec3(0.04);
  return c;
}
vec3 aside(vec3 c, float a, float b) { // on the side wall: a clock, or a poster, or a board full of plans
  float q = luck(30), far = length(vec2(a, b));
  if (q < 0.35) {
    if (far < 0.085) {
      float turn = atan(a, b) / 6.283185 + 1.0, big = luck(31) + rTime / 3600.0, long_ = fract(turn - big), short_ = fract(turn - big / 12.0 - luck(32)), tick = fract(turn * 12.0 + 0.5) - 0.5;
      c = vec3(0.9);
      if (far > 0.077) c = vec3(0.08);
      else if ((far > 0.062 && abs(tick) < 0.07) || (far < 0.06 && min(long_, 1.0 - long_) * far * 6.3 < 0.0024) || (far < 0.04 && min(short_, 1.0 - short_) * far * 6.3 < 0.0034) || far < 0.006) c = vec3(0.06);
    }
  }
  else if (q < 0.7) {
    if (abs(a) < 0.13 && abs(b) < 0.18) {
      c = vec3(0.88);
      if (abs(a) < 0.115 && abs(b) < 0.165) {
        float k = luck(31), hill = -0.05 + 0.035 * sin(a * 30.0 + k * 9.0);
        c = length(vec2(a - 0.03, b - 0.05)) < 0.045 ? vec3(1.0, 0.9, 0.6) : vec3(0.95 - 0.5 * k - b, 0.45 + b, 0.4 + 0.5 * k);
        if (b < hill + 0.099 * chance(int(floor(a * 60.0 + 50.0)), 2, rId)) c = chance(int(floor(a * 180.0 + 90.0)), int(floor(b * 120.0 + 90.0)), rId) > 0.72 && b > hill - 0.05 ? vec3(1.0, 0.8, 0.4) : vec3(0.14, 0.1, 0.3);
      }
    }
  }
  else if (abs(a) < 0.24 && abs(b) < 0.16) {
    c = vec3(0.85);
    if (abs(a) > 0.232 || abs(b) > 0.152) c = vec3(0.35);
    else {
      vec2 g = vec2((a + 0.24) / 0.096, (b + 0.16) / 0.08), s = fract(g);
      float k = chance(int(floor(g.x)), int(floor(g.y)), rId + 9);
      if (k > 0.4 && s.x > 0.12 && s.x < 0.88 && s.y > 0.18 && s.y < 0.82) {
        if (s.x < 0.17 || s.x > 0.83 || s.y < 0.24 || s.y > 0.76 || (fract(s.y * 7.0) < 0.3 && s.x < 0.3 + k * 0.5)) c = k < 0.6 ? vec3(0.1, 0.25, 0.8) : k < 0.8 ? vec3(0.8, 0.15, 0.15) : vec3(0.1, 0.5, 0.25);
      } else if (k > 0.4 && abs(s.y - 0.5) < 0.03) c = vec3(0.2);
    }
  }
  return c;
}
// at: where on the glass, from 0 to 1. d: the way one looks, in heights of the window
// from: how far behind the glass the eye is already. size: how wide a pixel is at the glass, and spread: how much wider with each step
vec3 roomAt(int id, vec2 at, vec3 d, float wide, vec3 tint, float now, float from, float size, float spread) {
  enter(id, wide, now);
  d = normalize(d);
  d.z = max(d.z, 1e-3);
  vec3 o = vec3(at.x * wide, at.y, from), e3 = vec3((d.x > 0.0 ? wide + ${f(SIDE)} - o.x : -${f(SIDE)} - o.x) / (abs(d.x) < 1e-6 ? 1e-6 : d.x), (d.y > 0.0 ? ${f(TOP)} - o.y : -o.y) / (abs(d.y) < 1e-6 ? 1e-6 : d.y), (${f(DEEP)} - from) / d.z);
  // one loop for everything that has to ask where the nearest thing is, or the compiler would copy all of them for each question:
  // first along the way one looks (0), then around the place that was hit for the way it faces (1 to 4), then for the shade (5 and 6)
  float end = min(e3.x, min(e3.y, e3.z)), t = 0.004, glow = 0.0, near0 = 0.0, shade = 1.0;
  bool hit = false;
  int kind = 0, step_ = 0;
  vec3 p = vec3(0), n = vec3(0), l = vec3(0);
  for (int i = 0; i < 72; i++) {
    vec3 q = step_ == 0 ? o + d * t : step_ == 1 ? p : step_ < 5 ? p + 0.003 * vec3(step_ == 2, step_ == 3, step_ == 4) : step_ == 5 ? p + n * 0.07 : p + l * 0.2;
    float s = things(q);
    if (step_ == 0) {
      hit = s < 0.0016;
      if (!hit) t += max(0.002, s * 0.9);
      if (!hit && t < end && i < 64) continue;
      if (!hit) {
        t = end;
        n = t == e3.z ? vec3(0, 0, -1) : t == e3.y ? vec3(0, d.y > 0.0 ? -1 : 1, 0) : vec3(d.x > 0.0 ? -1 : 1, 0, 0);
      }
      kind = rMat;
      p = o + d * t;
      step_ = hit ? 1 : 5;
      l = normalize(vec3(wide * 0.5, ${f(LAMP[0] - 0.05)}, ${f(LAMP[1])}) - p);
    }
    else if (step_ == 1) {
      near0 = s;
      step_ = 2;
    } else if (step_ < 5) {
      n[step_ - 2] = s - near0;
      if (step_ == 4) n = normalize(n + 1e-7);
      step_++;
    }
    else if (step_ == 5) {
      shade = clamp(s / 0.07, 0.25, 1.0);
      step_ = 6;
    } else {
      shade *= 0.55 + 0.45 * clamp(s / 0.09, 0.0, 1.0);
      break;
    }
  }
  vec3 c = vec3(0), wall = tint * 0.55 + 0.45 * (luck(3) < 0.5 ? vec3(1.0, 0.8, 0.6) : vec3(0.62, 0.74, 0.95));
  if (hit) {
    vec2 s = vec2((p.x - rSx) * rCt - (p.z - rSz) * rSt, (p.x - rSx) * rSt + (p.z - rSz) * rCt);
    float tone = luck(15), pick = luck(16);
    if (kind == 1) {
      float v = s.y + 0.012 * sin(s.x * 9.0 + float(id)) + 0.006 * sin(s.x * 23.0);
      c = vec3(0.44, 0.25, 0.12) * (0.86 + 0.1 * sin(v * 260.0 + 2.5 * sin(v * 47.0)) + 0.12 * (chance(cell(s.x * 14.0), cell(s.y * 700.0), 74) - 0.5) * clamp(0.0015 / (size + spread * t) - 0.4, 0.0, 1.0));
    } else if (kind == 2) {
      c = vec3(0.07, 0.075, 0.1);
      float b = abs(s.x - rGone);
      if (abs(s.y + 0.105) < 0.03 && abs(p.y - 0.37) < 0.115) c *= b > 0.079 || abs(p.y - 0.37) > 0.102 ? 1.5 : 0.95 - 0.55 * clamp(0.003 / (size + spread * t) - 0.4, 0.0, 1.0) * (length(vec2(fract(b * 150.0), fract(p.y * 150.0 + float(cell(b * 150.0) & 1) * 0.5)) - 0.5) < 0.3 ? 1.0 : -0.3);
    }
    else if (kind == 3) {
      c = cloth(pick * 6.0);
      if (tone < 0.3 && fract(p.y * 40.0) < 0.45) c *= vec3(0.45, 0.45, 0.5);
      c *= 0.93 + 0.07 * sin(p.y * 75.0 + 2.0 * sin(p.x * 55.0));
      if (rWho == 1) {
        vec2 q = vec2(p.x - wide * (rPlace < 0.5 ? 0.66 : 0.34), p.y - 0.53);
        bool ink = tone < 0.3 || p.z > 0.19 ? false : tone < 0.6 ? length(q) < 0.016 || abs(length(vec2(q.x * 0.9 + q.y * 0.4, q.y * 2.2 - q.x * 0.7)) - 0.03) < 0.0024 : tone < 0.8 && abs(q.y) < 0.019 && (abs(abs(q.x) - 0.034 + abs(q.y)) < 0.0035 || abs(q.x - q.y * 0.45) < 0.003);
        if (ink) c = c.r < 0.6 ? vec3(0.95, 0.9, 0.8) : vec3(0.2, 0.2, 0.25);
        if (p.y < 0.384 || (length(vec2(q.x, p.z - 0.2)) < 0.036 && p.y > 0.618)) c *= 0.6;
      }
      }
    else if (kind == 4) {
      c = vec3(0.92, 0.66, 0.52) - vec3(0.6, 0.46, 0.4) * tone;
      vec3 q = rWho == 1 ? vec3(p.x - wide * (rPlace < 0.5 ? 0.66 : 0.34), p.y - 0.73, 0.2 - p.z) : vec3(s.x, p.y - 0.575, s.y - 0.022);
      if (q.z > 0.012 && q.y > -0.066 && q.y < 0.05) c = face(c, q.x, q.y);
    }
    else if (kind == 5) c = hair() * (0.88 + 0.12 * sin(p.x * 420.0 + p.z * 260.0 + 3.0 * sin(p.y * 45.0)));
    else if (kind == 8) {
      vec2 b = abs(vec2(p.x - rPx, p.z - 1.08));
      float along = p.y > 0.66 ? p.y - 0.66 : max(b.x, b.y), off = p.y > 0.66 ? min(b.x, b.y) : abs(min(b.x, b.y) - 0.022);
      bool rib = off < 0.0016;
      c = vec3(0.05, 0.25, 0.09) * (rib ? 2.0 : fract(abs(along - off * 0.8) * 62.0) < 0.1 ? 1.45 : 0.9 + 0.2 * chance(cell(along * 62.0), p.x > rPx ? 1 : 2, id));
      if (rib) c.r += 0.1;
    } else if (kind == 11) c = vec3(0.1 + 0.12 * pick, 0.13 + 0.1 * pick, 0.26);
    else if (kind == 10) {
      float q = luck(18), k = sin(p.y * 90.0 + p.x * 20.0) > 0.3 ? 0.55 : 1.0;
      c = q < 0.35 ? vec3(0.04, 0.04, 0.05) : q < 0.7 ? vec3(0.85, 0.45, 0.16) * k : vec3(0.8, 0.78, 0.74);
      if (0.1 - p.z > 0.04 && length(vec2(abs(p.x - wide * (0.25 + 0.5 * rPlace)) - 0.017, p.y - 0.2)) < 0.0075) {
        c = vec3(0.5, 1.6, 0.4);
        glow = 0.5;
      }
    }
    else if (kind == 7) {
      c = vec3(1.0, 0.86, 0.64);
      glow = 3.2;
    } else if (kind == 15) {
      c = vec3(1.0, 0.78, 0.45);
      glow = 1.3;
    } else if (kind == 14) {
      c = s.x > 0.0965 && p.y > 0.64 ? vec3(1.0, 0.32, 0.03) : vec3(1.0, 0.74, 0.08);
      if (length(vec2(s.x - 0.089, p.y - 0.651)) < 0.0028) c = vec3(0.02);
    } else if (kind == 13) c = s.x < -0.27 ? vec3(0.9, 0.25, 0.15) : vec3(0.1, 0.25, 0.85);
    else if (kind == 12) {
      float k = fract(s.y * 75.0) < 0.22 && abs(s.x + 0.2) < 0.038 && chance(int(floor(s.x * 130.0)), int(floor(s.y * 75.0)), id) > 0.3 ? 0.35 : 0.9;
      c = vec3(k, k, min(0.9, k * 1.25));
    } else if (kind == 16) c = (fract((s.x + 0.1) * 75.0) < 0.84 && fract((s.y - 0.3) * 72.0) < 0.84 ? 0.75 : 0.16) * vec3(1.0, 0.98, pick < 0.5 ? 0.9 : 1.05);
    else if (kind == 9) {
      c = pick < 0.5 ? vec3(0.85, 0.3, 0.25) : vec3(0.8, 0.8, 0.84);
      if (p.y > 0.313 && p.y < 0.36 && length(s - vec2(0.24, 0.36)) < 0.022) {
        if (abs(p.y - 0.329) < 0.0045) c = pick < 0.5 ? vec3(0.9, 0.85, 0.75) : vec3(0.1, 0.35, 0.6);
        if (n.y > 0.7) c = vec3(0.1, 0.05, 0.03);
      }
    }
    else {
      c = vec3(0.05);
      if (s.y < 0.497 && length(vec2(s.x - 0.172, p.y - 0.3895)) < 0.0013) {
        c = vec3(0.3, 1.5, 0.6);
        glow = 1.0;
      } else if (s.y < 0.497 && abs(s.x) < 0.011 && abs(p.y - 0.3895) < 0.0011) c = vec3(0.4);
      if (s.y < 0.497 && abs(s.x) < ${f(WIDE)} && abs(p.y - 0.495) < ${f(HIGH)}) if (rWho > 0) {
        c = cityOn(vec2((s.x / ${f(WIDE)} + 1.0) * 0.5, (1.0 - (p.y - 0.495) / ${f(HIGH)}) * 0.5));
        glow = 1.0;
      } else {
      float a = (s.x + 0.18) / 0.36, v = (0.598 - p.y) * 78.0;
      int row = int(floor(v)), roll = row + int(floor(now * 0.7)) + id * 3;
      float from = 0.05 + 0.06 * floor(3.0 * chance(roll, id, 5)), to = from + 0.15 + 0.6 * chance(roll, id, 6), w = chance(roll, int(floor(a * 11.0)), id);
      glow = 1.0;
      if (luck(19) < 0.2) {
        vec2 g = vec2(a * 17.0, (0.58 - p.y) / 0.02);
        ivec2 j = ivec2(floor(g));
        c = vec3(0.03, 0.05, 0.08);
        if (j.y >= 0 && j.y < 7 && fract(g.x) < 0.78 && fract(g.y) < 0.78) {
          float l = chance(j.x, j.y, id);
          c = vec3(0.06 + 0.1 * l, 0.12 + 1.5 * l * l, 0.12 + 0.5 * l);
        }
      }
      else if (fract(v) < 0.55 && a > from && a < to && chance(int(floor(a * 42.0)), roll, id) > 0.16 && chance(roll, id, 8) > 0.14) c = w < 0.3 ? vec3(1.5, 0.5, 0.9) : w < 0.55 ? vec3(0.35, 1.2, 1.5) : w < 0.8 ? vec3(1.2, 1.25, 1.3) : vec3(0.5, 1.4, 0.6);
      else c = vec3(0.05, 0.09, 0.17);
    } }
  } else if (t == e3.z) {
    float bx = 0.0, by = -1.0, long_ = 0.68;
    int rows = 1;
    c = wall * 0.62;
    float a = (p.x + ${f(SIDE)}) / (wide + ${f(2 * SIDE)}), q = luck(4), skin = luck(25);
    if (skin < 0.35) {
      float v = p.y * 34.0;
      int row = int(floor(v));
      float b = p.x * 13.0 + float(row & 1) * 0.5, k = 0.78 + 0.34 * chance(int(floor(b)), row, id);
      if (fract(v) < 0.13 || fract(b) < 0.05) c *= 1.12;
      else c *= k * vec3(1.0, 0.86, 0.76);
    }
    else if (skin < 0.7) {
      float b = abs(fract(p.x * 9.0) - 0.5);
      c *= p.y < 0.3 ? (b > 0.46 ? 0.62 : 0.8) : abs(p.y - 0.31) < 0.01 ? 1.25 : b < 0.25 ? 0.93 : 1.0;
    }
    if (p.y < 0.035) c *= 0.5;
    else if (q < 0.5) {
      if (a > 0.06 && a < 0.94 && p.y < ${f(0.035 + 5 * ROW + 0.016)}) {
        rows = 5;
        long_ = (wide + ${f(2 * SIDE)}) * 0.88;
        bx = (a - 0.06) * (wide + ${f(2 * SIDE)});
        by = p.y - 0.035;
      }
    }
    else if (q < 0.86) {
      vec2 b = vec2(p.x - wide * (0.3 + 0.4 * luck(20)), p.y - 0.68);
      if (rSt == 0.0 && luck(26) < 0.75) b = vec2(9);
      if (abs(b.x) < 0.2025 && abs(b.y) < 0.15) {
        if (abs(b.x) > 0.1905 || abs(b.y) > 0.1365) c = vec3(0.05);
        else if (q < 0.68) {
          c = vec3(0.08, 0.06, 0.2);
          if (length(b) < 0.062) c = vec3(0.95, 0.55, 0.6) * (0.7 + 0.3 * sin(b.y * 90.0));
          if (abs(length(vec2(b.x * 0.55 + b.y * 0.25, b.y * 1.9 - b.x * 0.5)) - 0.085) < 0.008) c = vec3(0.95, 0.85, 0.7);
        } else {
          vec2 g = (b + vec2(0.2, 0.07)) * 52.0;
          ivec2 j = ivec2(floor(g));
          c = vec3(0.9, 0.9, 0.88);
          if (j.y >= 0 && j.y < 7 && fract(g.x) < 0.75 && fract(g.y) < 0.75) {
            float l = chance(j.x, j.y, id);
            c = vec3(0.75 * (1.0 - l), 0.9 - 0.45 * l, 0.75 * (1.0 - l));
          }
        }
      }
    }
    else {
      float b = abs(p.x - wide * 0.3);
      if (b < 0.17 && p.y < 0.86) {
        c = vec3(0.4, 0.25, 0.15);
        if (b > 0.155 || p.y > 0.845) c = vec3(0.75);
        else if (abs(b - 0.075) < 0.05 && (abs(p.y - 0.62) < 0.15 || abs(p.y - 0.24) < 0.16)) c *= 0.75;
      }
    }
    if (rSt == 0.0 && q >= 0.5 && q < 0.86) {
      float x1 = p.x - rSx, over = luck(26), b = x1 / 0.09 + 50.0, e = fract(b), side = abs(x1); int i = int(floor(b));
      if (over < 0.4) { if (side < 0.34 && p.y > 0.735 && p.y < 0.91) { bx = x1 + 0.34; by = p.y - 0.735; } }
      else if (over < 0.75) {
        float v = (p.y - 0.66) / 0.115, l = fract(v);
        int j = int(floor(v));
        if (side < 0.36 && j >= 0 && j < 3 && chance(i, j, id) > 0.22 && e > 0.1 && e < 0.9 && l > 0.08 && l < 0.94) {
          float k = chance(i, j, id + 1), hill = 0.45 + 0.14 * sin(e * 9.0 + k * 20.0);
          c = vec3(0.86, 0.86, 0.82);
          if (e > 0.17 && e < 0.83 && l > 0.27 && l < 0.87) c = length(vec2(e - 0.3 - 0.4 * k, (l - 0.72) * 1.2)) < 0.07 ? vec3(1.0, 0.85, 0.5) : l < hill ? vec3(0.1 + 0.3 * k, 0.3, 0.25 + 0.2 * k) : vec3(0.35 + 0.5 * k, 0.5, 0.8 - 0.4 * k);
        }
      }
      else if (side < 0.5) {
        float line = 0.86 - 0.05 * abs(sin(x1 * 7.0)), v = x1 * 17.0 + 50.0;
        if (abs(p.y - line) < 0.0025) c = vec3(0.1);
        if (length(vec2(fract(v) - 0.5, (p.y - line + 0.016) * 17.0)) < 0.17) {
          int k = int(floor(v)) % 3;
          c = vec3(k == 1 ? 0.4 : 1.0, k == 2 ? 0.45 : 0.8, k == 1 ? 1.0 : 0.4);
          glow = 1.6;
        }
      }
      if (side > 0.22 && side < 0.36 && p.y > 0.4 && p.y < 0.62) {
        vec2 g = vec2(side / 0.047, p.y / 0.055), l = fract(g);
        float k = chance(int(floor(g.x)), int(floor(g.y)) + (x1 < 0.0 ? 40 : 0), id);
        if (k > 0.45 && l.x > 0.1 && l.x < 0.9 && l.y > 0.1 && l.y < 0.9) c = (l.y > 0.25 && l.y < 0.75 && fract(l.y * 8.0) < 0.35 && l.x > 0.2 && l.x < 0.5 + k * 0.35 ? 0.4 : 1.0) * vec3(k < 0.8 ? 0.95 : 0.5, k < 0.62 ? 0.85 : k < 0.8 ? 0.5 : 0.85, k < 0.62 ? 0.3 : k < 0.8 ? 0.65 : 0.95);
      }
    }
    if (by >= 0.0) {
      shelves(bx, by, long_, rows == 1 ? 1 : max(1, cell(long_ / 0.55 + 0.5)), rows, rows == 1, d.x / d.z, d.y / d.z, id, size + spread * t);
      c = red < 0.0 ? c * 0.72 : vec3(red, green, blue);
    }
  } else if (t == e3.y) {
    if (d.y > 0.0) c = vec3(0.72);
    else {
      int plank = int(floor(p.x * 11.0));
      c = vec3(0.42, 0.27, 0.17) * (0.75 + 0.35 * chance(plank, int(floor(p.z * 2.3 + chance(plank, 1, id) * 3.0)), id));
      c *= 1.0 + 0.3 * clamp(0.002 / (size + spread * t) - 0.3, 0.0, 1.0) * (chance(cell(p.x * 420.0), cell(p.z * 7.0 + float(plank) * 0.37), 75) - 0.5) + 0.05 * sin(p.x * 260.0 + 5.0 * sin(p.z * 5.0 + float(plank)));
      if (fract(p.x * 11.0) < 0.05) c *= 0.5;
      float q = length(vec2((p.x - wide * 0.5) / 0.48, (p.z - 0.6) / 0.4));
      if (q < 1.0 && luck(21) < 0.6) c = tint * 0.5 * (q > 0.9 || (q > 0.55 && q < 0.62) ? 1.5 : 0.8) + 0.05;
    }
  }
  else c = aside(wall * (p.y < 0.035 ? 0.3 : 0.6), (p.z - 0.66) * (d.x > 0.0 ? -1.0 : 1.0), p.y - 0.7);
  vec3 light; if (glow > 0.9) light = c * glow; else {
    vec3 up = vec3(wide * 0.5, ${f(LAMP[0] - 0.05)}, ${f(LAMP[1])}) - p;
    float lamp = (0.3 + 0.7 * max(0.0, dot(n, l))) * 2.1 / (1.0 + 3.2 * dot(up, up));
    vec3 q = vec3(rSx + 0.5 * rSt, 0.495, rSz + 0.5 * rCt) - p;
    float q2 = dot(q, q);
    q /= sqrt(q2 + 1e-4);
    float cool = rWho == 0 ? max(0.0, dot(n, q)) * max(0.0, q.x * rSt + q.z * rCt) * 0.14 / (0.05 + q2) : 0.0;
    light = c * ((0.26 + lamp) * shade * vec3(1.06, 0.96, 0.84) + cool * vec3(0.45, 0.8, 1.15) + glow);
  }
  float k = from > 0.0 ? 0.5 : rCloth;
  if (k < 0.3) {
    float b = min(at.x, 1.0 - at.x);
    if (b < 0.1 + 0.25 * k) light = light * 0.04 + (tint * 0.6 + 0.35) * (0.5 + 0.3 * sin(at.x * wide * 110.0 + 2.0 * sin(at.y * 3.0)));
  } else if (k > 0.9 && at.y > 0.6) {
    float b = fract(at.y * 26.0) < 0.55 ? 1.0 : 0.15;
    light = light * (1.0 - b) + 0.6 * b * (tint * 0.5 + 0.4);
  }
  return light;
}
`;
