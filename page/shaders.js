// The same city as in src/surface.js, src/sky.js and src/clouds.js, in the language of graphics cards.
import { KIND, TAU, STEP, IN, OUT, EDGE, CORE, CLOUDS, HUES } from "../src/scene.js";
import { NEAR, HIGH, WIDE, BOTTOM } from "../src/clouds.js";
import { SIGNS } from "../src/details.js";
import { facade, beam, gable } from "../src/facade.js";
import { room } from "./room.js";
const f = (v) => (Number.isInteger(v) ? v + ".0" : String(v));
const head = `#version 300 es
precision highp float; precision highp int; precision highp sampler3D; precision highp usampler2D;
#define TAU ${f(TAU)}
#define STEP ${f(STEP)}
const vec3 HUES[${HUES.length}] = vec3[${HUES.length}](${HUES.map((h) => `vec3(${h.map(f)})`)});
vec3 hueOf(float t) {
  float x = clamp(t, 0.0, 0.9999) * ${f(HUES.length - 1)};
  int i = int(x);
  return mix(HUES[i], HUES[i + 1], x - float(i));
}
vec3 glowAt(float a) {
  float x = (a + TAU / 4.0 + 3.0 * STEP) / TAU;
  x -= floor(x + 0.5);
  float w = clamp(0.5 + x / 0.26, 0.0, 1.0);
  return mix(hueOf(max(0.0, -x)), hueOf(1.0 - max(0.0, x)), w * w * (3.0 - 2.0 * w));
}
float chance(int x, int y, int s) {
  int h = x * 374761393 + y * 668265263 + s * 1442695041;
  h = (h ^ int(uint(h) >> 13u)) * 1274126177;
  h = (h ^ int(uint(h) >> 16u)) * 739982445;
  return float(uint(h ^ int(uint(h) >> 15u))) / 4294967296.0;
}
`;
const camera = `uniform mat4 uSee; uniform vec3 uEye;
`;

// ---- the city itself ----
export const cityVertex =
  head +
  camera +
  `
layout(location = 0) in vec4 aPoint; // face, which end of it (-1, 1, or 0 for the middle of a lid), height (-1, 1), lid (0 none, 1 top, 2 bottom)
layout(location = 1) in vec4 aPlace;
layout(location = 2) in vec4 aSize;
layout(location = 3) in vec4 aHue;
layout(location = 4) in vec4 aForm;
layout(location = 5) in vec4 aGrid;
layout(location = 6) in vec4 aMore;
uniform int uRound; uniform float uTiny; // what is smaller than this, seen from one unit away, is left out
out vec3 vWorld, vNormal; out vec2 vLocal; out float vHeight;
flat out vec4 vHue, vFace, vGrid, vForm; flat out vec3 vBox; flat out float vSeed, vPick;
const float R2 = 1.41421356;
void main() {
  float taper = aForm.x, cut = aForm.y, lean = taper / 2.0, sides = aMore.z, i = aPoint.x, v = aPoint.z, s = 1.0 - lean - lean * v;
  vec2 n, p; float half_ = 1.0, out_ = 1.0;
  if (uRound > 0) { float a = TAU * (i + 0.5 + aPoint.y * 0.5) / float(uRound); n = vec2(cos(a), sin(a)); p = n; }
  else {
    float a = TAU * i / sides; n = vec2(cos(a), sin(a)); bool odd = sides > 7.0 && mod(i, 2.0) > 0.5;
    if (sides > 7.0) { half_ = odd ? R2 - cut : cut * R2 - 1.0; out_ = odd ? cut : 1.0; }
    p = n * out_ + vec2(-n.y, n.x) * half_ * aPoint.y;
  }
  if (aPoint.w > 0.0 && aPoint.y == 0.0) p = vec2(0);
  p *= s; vec2 q = p * aSize.xy, r = aSize.zw; // r: cos and sin of the way it is turned
  vec3 at = vec3(-r.y * q.x + r.x * q.y, r.x * q.x + r.y * q.y, v * aPlace.w) + aPlace.xyz;
  vec3 g = aPoint.w > 1.5 ? vec3(0, 0, -1) : aPoint.w > 0.5 ? vec3(0, 0, 1) : normalize(vec3(n / aSize.xy, out_ * lean / aPlace.w));
  vNormal = aPoint.w > 0.5 ? g : vec3(-r.y * g.x + r.x * g.y, r.x * g.x + r.y * g.y, g.z);
  vWorld = at; vLocal = p; vHeight = v; vHue = aHue; vForm = vec4(aForm.z, aForm.w, s, sides); vSeed = aMore.y; vPick = aMore.w;
  // which windows belong to this face: those of the faces before it come first in the list
  float first = aMore.x, cols = aGrid.y;
  if (uRound == 0) {
    if (sides < 5.0) {
      cols = mod(i, 2.0) < 0.5 ? aGrid.y : aGrid.w;
      first += aGrid.x * (floor((i + 1.0) / 2.0) * aGrid.y + floor(i / 2.0) * aGrid.w);
    }
    else {
      float m = mod(i, 4.0);
      cols = m == 0.0 ? aGrid.y : m == 2.0 ? aGrid.w : aGrid.z;
      first += aGrid.x * ((i > 4.0 ? 2.0 : i > 0.0 ? 1.0 : 0.0) * aGrid.y + (i > 6.0 ? 2.0 : i > 2.0 ? 1.0 : 0.0) * aGrid.w + floor(i / 2.0) * aGrid.z);
    }
  }
  vGrid = vec4(aGrid.x, cols, first, aPoint.w); vFace = vec4(n, half_, out_);
  vBox = vec3(aSize.xy, aPlace.w); gl_Position = uSee * vec4(at, 1.0);
  if (uTiny > 0.0 && max(max(aSize.x, aSize.y), aPlace.w) < uTiny * distance(aPlace.xyz, uEye)) gl_Position = vec4(0, 0, -2, 1);
}`;

const cityWith = (rooms, over = false) =>
  head +
  camera +
  `
in vec3 vWorld, vNormal; in vec2 vLocal; in float vHeight;
flat in vec4 vHue, vFace, vGrid, vForm; flat in vec3 vBox; flat in float vSeed, vPick;
layout(location = 0) out vec4 oLight;${over ? "" : " layout(location = 1) out vec4 oWay;"}
uniform usampler2D uWindows, uMarks;
uniform sampler2D uMonths, uNames, uGlow, uAtlas;
uniform highp sampler2DShadow uShade;
uniform mat4 uSun;
uniform vec3 uKey;
uniform float uLast, uOffset, uPicked, uTime;
vec3 light; float base, mirror, rough;
float yearAt(float a) { float t = (a + TAU / 4.0 - 4.0 * STEP) / TAU; return 1.0 - fract(t) * TAU / max(uLast * STEP, 1e-3); }
float rect(vec2 p, vec2 lo, vec2 hi, vec2 w) {
  vec2 a = smoothstep(lo - w, lo + w, p) * (1.0 - smoothstep(hi - w, hi + w, p));
  return a.x * a.y;
}
float line(float x, float half_, float w) { return 1.0 - smoothstep(half_ - w * 0.5, half_ + w * 0.5 + 1e-5, abs(x)); }

${
  rooms
    ? room +
      `
float spill, amber;
void outside(float x, float y, float wide, int id, int shaft, int column, int storey, float lit, float size) {
  amber = 0.0;
  ${facade}
}
void strip(float e, float along, float wide, float tone, int id, float size) { ${beam} }
void blank(float x, float y, float wide, int id, float size, float now) { ${gable} }`
    : ""
}
void tower(float u, float v, vec2 dd) {
  vec3 hue = vHue.rgb; float power = vHue.a;
  if (vGrid.w > 0.5) {
    float e = (vForm.w < 1.0 ? length(vLocal) : max(abs(vLocal.x), abs(vLocal.y))) / vForm.z;
    base = 0.05;
    mirror = 0.06;
    rough = 0.25;
    if (e > 0.95) light = hue * 0.55;
    else if (e > 0.9) base = 0.14;
    return;
  }
  float n = vGrid.y, rows = vGrid.x; base = 0.03; mirror = 0.1; rough = 0.08;
  if (n < 0.5) {
    base = 0.1; mirror = 0.22; rough = 0.12;
${
  rooms
    ? `    float high = 2.0 * vBox.z * 0.975 / rows, half_ = (vForm.w < 1.0 ? TAU * 0.5 * vBox.x : vFace.z * length(vec2(vFace.y, vFace.x) * vBox.xy)) * vForm.z / high, size = max(dd.y * 0.5 * rows / 0.975, dd.x * half_), near_ = clamp((0.035 - size) / 0.02, 0.0, 1.0); // as in src/surface.js
    if (near_ > 0.0) {
      blank((1.0 - u) * half_, (v / 0.975 + 1.0) * 0.5 * rows, 2.0 * half_, int(vGrid.z + 0.5), size, uTime);
      base = mix(0.1, base, near_);
      mirror = mix(0.22, mirror, near_);
      light = near_ * (spill * hue + amber * vec3(1.0, 0.66, 0.34));
    }
`
    : ""
}    return;
  }
  vec2 cells = vec2(n, rows), p = (vec2(u / 0.96, v / 0.975) + 1.0) * 0.5 * cells, w = min(dd / vec2(0.96, 0.975) * 0.5 * cells, vec2(4.0)), q = fract(p);
  ivec2 c = ivec2(floor(p));
  bool wall = p.x < 0.0 || p.y < 0.0 || c.x >= int(n) || c.y >= int(rows);
${
  rooms
    ? `  float span = vForm.w < 1.0 ? TAU * 0.5 * vBox.x * vForm.z : vFace.z * vForm.z * length(vec2(vFace.y, vFace.x) * vBox.xy), high = 2.0 * vBox.z * 0.975 / rows, broad = 2.0 * span * 0.96 / n, size = max(w.y, w.x * broad / high), near_ = clamp((0.014 - size) / 0.008, 0.0, 1.0); // as in src/surface.js
  if (wall && near_ > 0.0) {
    bool post = p.x < 0.0 || c.x >= int(n);
    float side = post ? span * 0.04 / high : vBox.z * 0.025 / high;
    strip(post ? (abs(u) - 0.96) / 0.04 * side : (abs(v) - 0.975) / 0.025 * side, post ? p.y : p.x * broad / high, side, 0.085, int(vSeed), size);
    base = mix(0.085, base, near_);
    mirror = 0.14;
    return;
  }
`
    : ""
}  float far = smoothstep(0.35, 1.1, max(w.x, w.y)); vec3 mean = (hue * 0.72 + vec3(0.28, 0.24, 0.2)) * power * 1.02;
  if (wall) { base = 0.085; mirror = 0.14; light = mean * far * 0.5; return; }
  float glass = rect(q, vec2(0.1, 0.14), vec2(0.9, 0.88), max(w * 0.5, vec2(0.004)));
  int at = int(vGrid.z + 0.5) + c.y * int(n) + c.x;
  uint id = texelFetch(uWindows, ivec2(at & 2047, at >> 11), 0).r;
${
  rooms
    ? `  if (near_ > 0.0 && max(abs(q.x - 0.5) - 0.4, abs(q.y - 0.51) - 0.37) > 0.0) {
    outside((1.0 - q.x) * broad / high, q.y, broad / high, at, at - c.y * int(n), int(n) - c.x, c.y + 1, id > 0u ? 1.0 : 0.0, size);
    base = mix(q.y < 0.06 ? 0.014 : abs(q.x - 0.5) > 0.45 ? 0.06 : 0.03, base, near_);
    mirror = mix(0.1, mirror, near_);
    light = near_ * (spill * base * 3.0 * (hue * 0.5 + vec3(0.44, 0.43, 0.44)) + amber * 0.07 * vec3(1.0, 0.5, 0.06)); return;
  }
`
    : ""
}  vec3 shown = vec3(0); float inside = 0.008;
  if (id > 0u) {
    float white = id % 5u == 0u ? 0.62 : id % 5u == 1u ? 0.3 : 0.1, k = float(id & 31u) / 31.0, strong = (0.9 + k * k * 2.1) * (0.55 + 0.6 * q.y) * (id % 7u == 0u && q.y > 0.55 ? 0.4 : 1.0) * (0.82 + 0.18 * (1.0 - abs(q.x * 2.0 - 1.0)));
    vec3 tint = mix(hue, vec3(1.0, 0.86, 0.74), white);
    shown = tint * strong; inside = 0.02;
${
  rooms
    ? `    float close = 1.0 - smoothstep(0.17, 0.28, w.x); if (close > 0.0) { // near enough to look inside. Seen from outside, u runs from right to left
      vec3 e = vWorld - uEye;
      float far_ = length(e);
      e /= far_;
      vec3 out_ = normalize(vec3(vNormal.xy, 0));
      float tall = high * 0.74, wide = broad * 0.8;
      float clear = smoothstep(0.05, 0.8, dot(uEye - vWorld, out_) / tall); // whoever stands right at the glass sees no light on it, so nothing changes when they are through
      inside *= clear;
      mirror *= clear;
      shown = mix(shown, 1.25 * roomAt(at, clamp(vec2(0.9 - q.x, q.y - 0.14) / vec2(0.8, 0.74), 0.0, 1.0), vec3(e.y * out_.x - e.x * out_.y, e.z, -dot(e, out_)), wide / tall, hue, uTime, 0.0, size / 0.74, size / 0.74 * tall / far_), close);
    }`
    : ""
}
  } else { // nobody there: dark glass, drawn curtains, or a blind
    shown = hue * 0.01;
    mirror = mix(0.1, 0.2, glass);
    if (max(w.x, w.y) > 0.014 || glass > 0.0) rough = 0.0; // not the frame, if one can see it
    float k = chance(at, 1, 31), low = 0.14 + 0.74 * (0.65 - 0.65 * chance(at, 2, 31)), sharp = 1.0 - smoothstep(0.01, 0.03, max(w.x, w.y));
    if (k < 0.3) {
      inside = 0.045 + sharp * (0.035 * sin(q.x * 70.0 + 0.5 * sin(q.y * 4.0 + k * 40.0)) - (abs(q.x - 0.5) < 0.012 ? 0.03 : 0.0));
      mirror = 0.07;
    } else if (k < 0.65 && q.y > low) {
      inside = mix(0.05, fract(q.y * 34.0) < 0.62 ? 0.075 : 0.012, sharp);
      mirror = 0.07;
    }
  }
  light = mix(shown * glass, mean, far); base = mix(0.03, inside, glass); if (w.x < 0.3 && abs(q.x - 0.5) > 0.45) base = 0.06;
}

void terrace(float r, float a, float z, float w) {
  float t = yearAt(a), k = vForm.y, edge = ${f(OUT)} - ${f(8)} * k; bool gap = t < 0.0 || t > 1.0; vec3 hue = hueOf(t);
  if (vGrid.w < 0.5) {
    float down = 3.0 * (k + 1.0) - z;
    base = 0.06;
    mirror = 0.16;
    rough = 0.12;
    light = hue * 1.7 * line(down, 0.28, fwidth(down));
    float c = fract(a * edge / 1.7);
    if (c < 0.05 && w < 0.5) base = 0.016;
    return;
  }
  base = 0.03;
  mirror = 0.16;
  rough = 0.035;
  float out_ = edge - r, fw = max(fwidth(out_), 1e-4);
  light = hue * 1.5 * line(out_, 0.16, fw);
  if (gap) { base = 0.024; mirror = 0.3; return; }
  float day = 6.0 - k, week = 7.0 * STEP, shift = mod(mod(day - uOffset, 7.0) - 7.0, 7.0);
  shift = shift > 0.0 ? shift - 7.0 : 0.0;
  float p = (a - (-TAU / 4.0 + 4.0 * STEP - shift * STEP)) / week, c = floor(p), road = (p - c - 0.5) * week * r, rw = max(w, 1e-4);
  float s = out_ * 0.9 + chance(int(c), int(k), 9) * 9.0;
  light += hue * line(road, 0.05, rw) * (w > 0.5 ? 0.8 : chance(int(floor(s)), int(c), int(k)) > 0.5 ? 1.35 : 0.25) * min(1.0, 0.1 / rw);
  light += hue * 0.6 * line(out_ - 0.755, 0.035, fw) * min(1.0, 0.07 / fw);
  float half_ = 3.5 * STEP * r, q = half_ * 0.8 - abs(road), v = 2.9 - abs(out_ - 4.15); // the building plot of each day: a quiet one stays empty, but it is there
  if (q > -0.1 && v > -0.1) light += hue * 0.3 * line(min(q, v), 0.03, max(rw, fw)) * min(1.0, 0.06 / max(rw, fw));
  else if (w < 0.4 && chance(int(c) * 5 + int(floor(road * 2.0)), int(floor(out_ * 2.0)), int(k)) > 0.978) light += hue * 0.6;
}

void road(float r, float a, float z, float w) {
  if (vGrid.w < 0.5) {
    float up = z + 5.0, c = a * ${f(EDGE)} / 6.5;
    base = 0.05 + 0.03 * chance(int(floor(c)), 3, 1);
    mirror = 0.2;
    rough = 0.1;
    float ink = texture(uNames, vec2(a / TAU, (up - 0.1) / 5.0)).r;
    light = vec3(0.35, 0.85, 1.0) * 2.1 * line(-z, 0.16, fwidth(z)) + vec3(1.0, 0.3, 0.12) * 1.5 * line(up, 0.12, fwidth(z));
    light = mix(light, vec3(0.8, 0.95, 1.0) * 2.3, ink);
    if (fract(c) < 0.014 && w < 0.3) base = 0.012;
    return;
  }
  float t = yearAt(a), fw = max(fwidth(r), 1e-4); vec3 hue = hueOf(t); base = 0.03; mirror = 0.22; rough = 0.03;
  float y = 13.2 - (r - ${f(OUT)}), ink = y > 0.0 && y < 4.0 ? texture(uMonths, vec2(a / TAU, y / 4.0)).r : 0.0, l = (r - ${f(OUT)} - 0.6) / 1.25;
  light = vec3(0.35, 0.85, 1.0) * 1.6 * line(${f(EDGE)} - r, 0.35, fw) + hue * line(r - ${f(EDGE - 5.84)}, 0.06, fw) * min(1.0, 0.14 / fw);
  if (l > 0.0 && l < 6.0) light += vec3(0.3, 0.65, 1.0) * 0.16 * line(fract(l + 0.5) - 0.5, 0.02, fw) * min(1.0, 0.05 / fw);
  light = mix(light, (hue * 0.55 + 0.45) * 2.0, ink);
}

void plateau(float r, float a) {
  base = 0.04;
  mirror = 0.2;
  rough = 0.05;
  float fw = max(fwidth(r), 1e-4), s = a / TAU * 48.0, d = (fract(s) - 0.5) * TAU / 48.0 * r;
  light = vec3(0.25, 0.85, 1.0) * 2.0 * (line(r - 27.6, 0.16, fw) + line(r - 16.4, 0.12, fw));
  if (mod(r, 4.5) < 0.06) base = 0.012;
  if (r > 5.0 && r < 16.0) light += vec3(0.2, 0.75, 1.0) * line(d, 0.07, fw) * (1.5 * exp(-(r - 5.0) / 7.0) + 0.3);
  if (r < 5.0) light += vec3(0.45, 0.9, 1.0) * 3.2 * exp(-r * r / 9.0);
}

vec2 onFace() {
  return vGrid.w > 0.5 ? vLocal * vBox.xy : vec2(vForm.w < 1.0 ? atan(vLocal.y, vLocal.x) * vBox.x : dot(vLocal, vec2(-vFace.y, vFace.x)) * length(vec2(vFace.y, vFace.x) * vBox.xy), vHeight * vBox.z);
}

void plates() { // on larger metal parts, seen from near
  vec2 p = onFace();
  float w = length(fwidth(p)), see = 1.0 - smoothstep(0.02, 0.06, w); if (min(vBox.x, min(vBox.y, vBox.z)) < 0.12) {
${
  rooms
    ? `    float half_ = vForm.w < 1.0 ? TAU * 0.5 * vBox.x : length(vec2(vFace.y, vFace.x) * vBox.xy), wide = 2.0 * min(vBox.z, half_), near_ = clamp((0.01 - w) / 0.005, 0.0, 1.0), was = base; if (vGrid.w > 0.5 || wide < 0.04 || near_ <= 0.0) return; // a beam, lying or standing
    bool lies = vBox.z < half_;
    strip((lies ? p.y + vBox.z : p.x + half_) / 0.68, (lies ? p.x : p.y) / 0.68, wide / 0.68, was, int(vSeed), w / 0.68);
    base = mix(was, base, near_);
`
    : ""
}    return;
  }
  if (see <= 0.0) return;
  int s = int(vSeed), j = int(floor(p.y * 2.9));
  float x = p.x * 1.7 + chance(j, s, 5), d = fract(p.y * 2.9), e = fract(x);
  int i = int(floor(x));
  float k = e < 0.03 || d < 0.045 ? 0.3 : 0.75 + 0.55 * chance(i, j, s);
  if (chance(i, j, s + 9) > 0.93 && e > 0.3 && e < 0.7 && d > 0.3 && d < 0.6) k *= 0.35;
  base *= mix(1.0, k, see);
}

float panes() { // strips of light are made of panes, seen from near
  vec2 p = onFace();
  float w = length(fwidth(p)), see = 1.0 - smoothstep(0.015, 0.04, w), s = p.x / 0.62, e = fract(s), edge = vGrid.w > 0.5 ? 0.0 : abs(vHeight);
  if (see <= 0.0) return 1.0;
  return mix(1.0, e < 0.04 ? 0.25 : (0.78 + 0.3 * chance(int(floor(s)), int(vSeed), 41)) * (1.0 - 0.45 * edge * edge * edge * edge), see);
}

void plaque(float u, float w) { // the date on a tower, from top to bottom; or one letter of a name on a wall
  bool name = vForm.y > 0.5;
  base = 0.03;
  if (vGrid.w > 0.5 || (abs(vFace.y) > 0.5) != name) {
    if (!name) light = vHue.rgb * 0.8;
    return;
  }
  float y = (1.0 - vHeight) * 0.5 * vGrid.x, j = min(vGrid.x - 1.0, floor(y));
  int at = int(vSeed + j);
  float c = float(texelFetch(uMarks, ivec2(at & 2047, at >> 11), 0).r), lod = max(0.0, log2(max(1e-4, w * 60.0 * vGrid.x / (2.0 * vBox.z))));
  float ink = textureLod(uAtlas, vec2((c + clamp((1.0 - u) * 0.5, 0.02, 0.98)) / ${f(SIGNS.length)}, 1.0 - (y - j)), min(lod, 5.0)).r, edge = max(step(0.93, abs(u)), step(1.0 - 0.125 / vGrid.x, abs(vHeight)));
  light = (vHue.rgb * 0.6 + 0.4) * ink * (name ? 1.9 : 2.6) + (name ? 0.0 : mix(0.05, 1.1, edge)) * vHue.rgb;
}

void hull(float r, float a) {
  float level = vForm.y, v = (vHeight + 1.0) * 0.5; base = 0.03; mirror = 0.18; rough = 0.14;
  if (level < 0.5) { if (vGrid.w < 1.5) light = vec3(0.12, 0.6, 1.0); return; }
  if (vGrid.w > 0.5) return;
  float plates = level < 1.5 ? 72.0 : level < 2.5 ? 48.0 : level < 3.5 ? 36.0 : level < 4.5 ? 18.0 : 6.0, c = a / TAU * plates, i = floor(c), e = (c - i) * TAU * r / plates, rows = level < 1.5 ? 2.0 : 3.0, j = floor(v * rows), d = v * rows - j;
  base = 0.035 + 0.05 * chance(int(i), int(j), int(level) + 20);
  if (e < 0.1 || d < 0.035) {
    base = 0.008;
    mirror = 0.05;
  } else if (v > 0.975) light = vec3(1.0, 0.34, 0.08) * 1.1;
  else if (mod(i, 6.0) < 0.5 && e > 0.5 && e < 0.68) light = vec3(0.2, 0.72, 1.0) * (1.4 * v * v + 0.1);
  else if (chance(int(i) * 7 + int(e * 1.7), int(v * rows * 6.0), int(level)) > 0.9) base *= 1.9;
}

void pad() {
  base = 0.05;
  mirror = 0.14;
  rough = 0.1;
  if (vGrid.w < 0.5) {
    light = vec3(0.25, 0.75, 1.0) * 0.9;
    return;
  }
  if (vGrid.w > 1.5) return;
  float r = length(vLocal), e = fract(atan(vLocal.y, vLocal.x) / TAU * 24.0), fw = fwidth(r); vec2 p = abs(vLocal);
  light = vec3(1.0, 0.62, 0.2) * 1.5 * line(r - 0.92, 0.02, fw) + vec3(0.9, 0.95, 1.0) * 1.1 * line(r - 0.54, 0.02, fw);
  if (r > 0.66 && r < 0.84 && e < 0.12) light += vec3(0.25, 0.8, 1.0) * 1.3;
  if (p.y < 0.26 && (abs(p.x - 0.16) < 0.035 || (p.y < 0.03 && p.x < 0.16))) light += vec3(0.9, 0.95, 1.0) * 1.3;
}

void main() {
  vec3 n = normalize(vNormal);
  float r = length(vWorld.xy), a = atan(vWorld.y, vWorld.x), kind = vForm.x;
  light = vec3(0);
  base = 0.04;
  mirror = 0.1;
  rough = 0.15;
  float u = vForm.w < 1.0 ? atan(vLocal.y, vLocal.x) / (TAU / 2.0) : dot(vLocal, vec2(-vFace.y, vFace.x)) / (vFace.z * vForm.z);
  vec2 dd = max(vec2(vForm.w < 1.0 ? length(fwidth(vLocal)) / (TAU / 2.0) : fwidth(u), fwidth(vHeight)), vec2(1e-5));
  float w = length(fwidth(vWorld));
  if (kind == ${f(KIND.tower)}) tower(u, vHeight, dd);
  else if (kind == ${f(KIND.light)}) {
    base = 0.08;
    mirror = 0.02;
    light = (vHue.rgb * 0.85 + 0.15) * vHue.a * panes();
  } else if (kind == ${f(KIND.metal)}) {
    base = 0.07 + 0.06 * chance(int(vSeed), 1, 1);
    mirror = 0.16;
    rough = 0.16;
    plates();
  }
  else if (kind == ${f(KIND.leaf)}) {
    ivec3 g = ivec3(floor(vWorld * 11.0));
    float c = mix(chance(g.x, g.y, g.z), 0.5, smoothstep(0.05, 0.2, w));
    base = 0.03 + 0.05 * c;
    mirror = 0.0;
    light = vHue.rgb * (0.05 + 0.3 * c * c);
  }
  else if (kind == ${f(KIND.folk)}) { base = 0.1; mirror = 0.0; light = vHue.rgb * 0.09; }
  else if (kind == ${f(KIND.lawn)}) {
    float c = mix(chance(int(floor(vWorld.x * 7.0)), int(floor(vWorld.y * 7.0)), 3), 0.5, smoothstep(0.08, 0.3, w));
    base = 0.03 + 0.03 * c;
    mirror = 0.01;
    light = vec3(vHue.r, vHue.g * 0.8 + 0.2, vHue.b) * (0.02 + 0.05 * c * c);
  }
  else if (kind == ${f(KIND.water)}) { base = 0.006; mirror = 0.5; rough = 0.02; light = vHue.rgb * 0.05; }
  else if (kind == ${f(KIND.sign)}) plaque(u, w);
  else if (kind == ${f(KIND.pad)}) pad();
  else if (kind == ${f(KIND.terrace)}) terrace(r, a, vWorld.z, w);
  else if (kind == ${f(KIND.road)}) road(r, a, vWorld.z, w);
  else if (kind == ${f(KIND.plateau)}) plateau(r, a);
  else hull(r, a);
  // the far sun with its shadows, and the soft light of all the windows around
  vec4 s = uSun * vec4(vWorld + n * 0.12, 1.0);
  float sun = max(0.0, dot(n, uKey)), open = 0.0;
  if (sun > 0.0) {
    for (int i = 0; i < 4; i++) open += texture(uShade, s.xyz * 0.5 + 0.5 + vec3(vec2(i & 1, i >> 1) - 0.5, 0) / 2048.0);
    open *= 0.25;
  }
  vec3 glow;
  if (r < ${f(OUT + 14)}) {
    vec3 g = texture(uGlow, vec2(a / TAU, r / 128.0)).rgb;
    float over = vWorld.z - max(0.0, ceil((${f(OUT)} - r) / 8.0)) * 3.0;
    glow = g * exp(-max(0.0, over) / 16.0) * (n.z > 0.5 ? 1.0 : 0.75);
  } else glow = glowAt(a) * 0.1;
  if (vWorld.z < -0.5) glow = glowAt(a) * (0.2 * (0.6 - 0.4 * n.z)) + vec3(0.01, 0.012, 0.03);
  vec3 sky = vec3(0.03, 0.028, 0.075) * (0.6 + 0.4 * n.z);
  light += base * vec3(0.9, 1.0, 1.24) * (sun * open * 3.4 * vec3(0.55, 0.62, 0.8) + (glow + sky) * 3.3);
  if (uPicked >= 0.0 && vPick == uPicked) {
    float e = 1.0 - abs(dot(n, normalize(uEye - vWorld)));
    light += (vHue.rgb * 0.5 + 0.5) * (0.12 + 0.5 * e * e * e);
  }
  oLight = vec4(min(light, vec3(12.0)), mirror);${over ? "" : " oWay = vec4(n * 0.5 + 0.5, rough);"}
}`;

export const cityPixel = cityWith(false),
  roomPixel = cityWith(true), // the second one takes longer to get ready, so it comes later
  overPixel = cityWith(true, true); // the same, only with the light: for what is drawn over the city, see page/live.js

// when the eye has come through the glass there is only the room. uMiddle and uLens: from a place in the picture to a way to look
export const indoorPixel =
  head +
  "uniform sampler2D uAtlas;" +
  room +
  `
uniform vec3 uFrom, uAlong, uOver, uBehind, uTint;
uniform vec2 uMiddle, uLens, uSize;
uniform int uId;
uniform float uLike, uTime;
in vec2 vAt;
out vec4 o;
void main() {
  vec3 sum = vec3(0);
  float lit = 0.0;
  for (int i = 0; i < 2; i++) {
    rLit = 0.0;
    vec2 p = (vAt + (i == 0 ? vec2(-0.25, 0.2) : vec2(0.25, -0.2)) / uSize - uMiddle) * uLens;
    sum += roomAt(uId, vec2(uFrom.x / uLike, uFrom.y), uAlong * p.x + uOver * p.y - uBehind, uLike, uTint, uTime, uFrom.z, 0.0, uLens.y / uSize.y);
    lit += rLit * 0.5;
  }
  o = vec4(0.625 * sum, lit);
}`;

export const shadeVertex = cityVertex,
  shadePixel = `#version 300 es
precision mediump float; void main() {}`;

export const screenVertex = `#version 300 es
out vec2 vAt; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 1.0; vAt = p * 0.5 + 0.5; gl_Position = vec4(p, 0, 1); }`;

const place = `uniform sampler2D uDepth; uniform mat4 uBack; in vec2 vAt;
vec3 worldAt(vec2 at, float d) { vec4 p = uBack * vec4(vec3(at, d) * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
`;

// ---- the clouds, at a lower resolution ----
export const cloudPixel =
  head +
  camera +
  place +
  `
uniform sampler3D uNoise; uniform vec3 uKey; uniform float uTime, uSteps, uTurn; out vec4 oCloud;
float big(vec3 p) { return texture(uNoise, p).r; }
float density(vec3 p, bool fine) {
  float r = length(p.xy);
  p.xy += uTime * vec2(0.9, 0.35);
  float swell = big(vec3(p.xy / 760.0 + vec2(0.3, 0.7), 0.37)), dish = exp(-pow(r / 125.0, 4.0)), tower = r > ${f(WIDE)} ? min(1.0, (r - ${f(WIDE)}) / 500.0) * 84.0 * (1.0 - exp(-5.0 * max(0.0, big(vec3(p.xy / 3100.0 + vec2(0.1, 0.45), 0.81)) - 0.5))) : 0.0;
  float top = ${f(CLOUDS - 8)} + 36.0 * swell * (1.0 - dish) - 7.0 * dish + tower, h = (p.z - top) / (24.0 + tower * 0.5);
  if (h > 0.5) return 0.0;
  float need = h > -1.0 ? max(0.0, 0.4 + 0.66 * h) : 0.0, d = big(vec3(p.xy / (tower > 0.0 ? 210.0 : 165.0), p.z / 140.0)) * 1.3 - need;
  if (d <= 0.0) return 0.0;
  return fine ? max(0.0, d - (0.62 - texture(uNoise, p / 41.0).g) * 0.62 * max(0.0, 1.0 - d * 1.3)) : d;
}
void main() {
  float depth = texture(uDepth, vAt).r;
  vec3 o = uEye, d = normalize(worldAt(vAt, 0.9) - o);
  float most = depth < 1.0 ? length(worldAt(vAt, depth) - o) : 1e9, t, end = most;
  oCloud = vec4(0, 0, 0, 1);
  float a = dot(d.xy, d.xy), b = dot(o.xy, d.xy), c = b * b - a * (dot(o.xy, o.xy) - ${f(WIDE * WIDE)}), leave = (-b + sqrt(max(0.0, c))) / a;
  if (o.z < ${f(NEAR)}) t = 0.0;
  else t = d.z < -1e-5 ? min((${f(NEAR)} - o.z) / d.z, leave) : leave;
  if (o.z + d.z * t > ${f(HIGH)} && d.z >= 0.0) return;
  if (d.z > 1e-5) end = min(end, (${f(HIGH)} - o.z) / d.z);
  else if (d.z < -1e-5) end = min(end, (${f(BOTTOM)} - o.z) / d.z);
  if (t >= end) return;
  end = min(end, t + 3200.0);
  float left = 1.0, empty = 0.0, k = 110.0 / uSteps, jump = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uTurn);
  t += (1.6 + t * 0.008) * k * jump;
  vec3 sum = vec3(0);
  for (float n = 0.0; n < uSteps; n++) {
    if (t >= end || left < 0.015) break; vec3 p = o + d * t; float s = (1.6 + t * 0.008) * k, e = density(p, t < 900.0);
    if (e <= 0.002) { empty++; t += s * (empty > 3.0 ? 2.2 : 1.0); continue; } empty = 0.0;
    float r = length(p.xy) + 1e-3, in1 = (60.0 - r) / 60.0, sun = density(p + uKey * 9.0, false) + 0.6 * density(p + uKey * 24.0, false), home = density(p + normalize(vec3(p.xy / r * in1, 0.9)) * 8.0, false);
    float moon = 0.34 * exp(-sun * 5.5) + 0.045 * exp(-sun * 1.2), far = max(0.0, r - 88.0), deep = max(0.0, ${f(CLOUDS + 4)} - p.z), city = (0.95 * exp(-far / 42.0) + 0.12 * exp(-far / 190.0)) * exp(-home * 2.6) * exp(-deep / 30.0), core = 1.7 * exp(-r / 20.0) * exp(-deep / 60.0), low = exp(-deep / 26.0) * 0.5 + 0.5, haze = 1.0 - exp(-pow(t / 1500.0, 1.5)), thick = 1.0 - exp(-e * s * 0.16);
    vec3 l = moon * vec3(0.34, 0.38, 0.72) + low * vec3(0.007, 0.0075, 0.028) + city * (glowAt(atan(p.y, p.x)) * 0.55 + vec3(0.06, 0.06, 0.1)) + core * vec3(0.25, 0.75, 1.0);
    sum += left * thick * mix(l, vec3(0.05, 0.041, 0.15), haze); left *= 1.0 - thick; t += s;
  }
  oCloud = vec4(sum, left < 0.02 ? 0.0 : left);
}`;

// ---- sky, mirrors, clouds and glowing air come together ----
const sky = `uniform vec3 uSunWay, uHome, uPole, uPx, uPy, uRight; uniform float uR, uFine;
float soft(vec2 p, int s) {
  ivec2 i = ivec2(floor(p));
  vec2 f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(chance(i.x, i.y, s), chance(i.x + 1, i.y, s), u.x), mix(chance(i.x, i.y + 1, s), chance(i.x + 1, i.y + 1, s), u.x), u.y);
}
float dust(float x, float y, int s) {
  return 0.5 * soft(vec2(x, y), s) + 0.25 * soft(vec2(x * 2.03 + 17.0, y * 2.03), s) + 0.125 * soft(vec2(x * 4.1, y * 4.1 + 31.0), s) + 0.0625 * soft(vec2(x * 8.3 + 5.0, y * 8.3), s) + 0.04 * soft(vec2(x * 16.7, y * 16.7 + 3.0), s);
}
vec3 heaven(vec3 d, bool fine) {
  float up = max(0.0, d.z), low = exp(-up * 7.0), mid = exp(-up * 2.2), c0 = dot(d, uHome);
  vec3 sky = vec3(0.0022, 0.003, 0.0095) + low * vec3(0.034, 0.028, 0.1) + mid * vec3(0.008, 0.007, 0.03) + exp((c0 - 1.0) * 7.0) * vec3(0.02, 0.016, 0.05);
  if (!fine) return sky + exp((c0 - 1.0) * 26.0) * vec3(0.16, 0.13, 0.3);
  float q = c0 * c0 - 1.0 + uR * uR, t = c0 > 0.0 && q > 0.0 ? c0 - sqrt(q) : 9.0, s = dot(uHome, uPole) / dot(d, uPole), open = 1.0;
  vec3 ring = vec3(0);
  if (s > 0.0 && s < 4.0 && s < t) { vec3 p = d * s - uHome; float rad = length(p) / uR; if (rad > 1.32 && rad < 2.45) {
    float wide = uFine / uR * 1.2, band = 0.35 + 0.65 * soft(vec2(rad * 34.0, 2.5), 5) * (0.55 + 0.45 * soft(vec2(rad * 140.0, 7.5), 6)), gap = rad > 1.93 && rad < 2.02 ? 0.07 : 1.0, edge = min(1.0, min((rad - 1.32) / (0.06 + wide), (2.45 - rad) / (0.1 + wide))), b = dot(p, uSunWay), off = length(p - b * uSunWay), dark = b < 0.0 ? clamp((off / uR - 0.96) * 14.0, 0.03, 1.0) : 1.0, a = band * gap * edge * 0.8;
    open = 1.0 - a;
    ring = a * dark * vec3(0.42, 0.36, 0.5);
    }
    }
  if (t < 9.0) {
    vec3 n = (d * t - uHome) / uR;
    float lit = dot(n, uSunWay), day = pow(max(0.0, lit + 0.06), 0.85), lat = asin(clamp(dot(n, uPole), -1.0, 1.0)), lon = atan(dot(n, uPy), dot(n, uPx)), swirl = dust(lon * 2.6 + 4.0, lat * 9.0, 8), belt = dust(lat * 7.0 + swirl * 1.15, lon * 0.5 + swirl * 0.4, 9), thin = dust(lat * 26.0 + swirl * 1.4, lon * 1.4, 12), tone = 0.35 + 0.95 * belt + 0.35 * (thin - 0.45), warm = clamp((belt - 0.36) * 3.4, 0.0, 1.0), face = max(0.0, -dot(d, n)), rim = pow(1.0 - face, 3.2);
    float k = -dot(n, uPole) / dot(uSunWay, uPole), far = length(n + uSunWay * k), veil = k > 0.0 && far > 1.32 && far < 2.45 ? 0.5 + 0.35 * soft(vec2(far * 34.0, 2.5), 5) : 1.0, l = day * veil * (0.25 + 0.75 * pow(face, 0.4));
    sky = l * tone * mix(vec3(0.2, 0.17, 0.42), vec3(0.54, 0.33, 0.48), warm) + rim * max(0.0, lit + 0.25) * vec3(0.3, 0.46, 1.15) + vec3(0.0022, 0.003, 0.0095) + low * vec3(0.03, 0.024, 0.09);
  } else {
    float off = acos(min(1.0, c0)) - asin(uR), edge = exp(-off * 34.0) * 0.2 * max(0.0, 0.3 + dot(d - uHome, uSunWay) * 2.6);
    sky += edge * vec3(0.3, 0.55, 1.3);
    float a = atan(d.y, d.x), e = asin(d.z), way = d.z * 0.8 - dot(d.xy, uRight.xy) * 0.62 - 0.22, veil = exp(-way * way * 16.0), m = dust(a * 5.0 + 3.0, e * 5.0, 3), thin = dust(a * 11.0 + m * 3.0, e * 11.0 + m * 2.0, 4);
    sky += veil * max(0.0, m * 1.5 - 0.35) * (0.35 + thin) * vec3(0.07, 0.035, 0.125);
    for (int i = 0; i < 2; i++) {
      float size = i == 0 ? 0.011 : 0.06, many = i == 0 ? 0.2 + veil * 0.45 : 0.22, dim = i == 0 ? 0.3 : 1.1;
      int s2 = i * 7 + 7;
      vec2 p = vec2(a * cos(e), e) / size;
      ivec2 c = ivec2(floor(p));
      if (chance(c.x, c.y, s2) > many) continue;
      vec2 at = vec2(c) + 0.2 + 0.6 * vec2(chance(c.x, c.y, s2 + 1), chance(c.x, c.y, s2 + 2));
      float b = dim * pow(chance(c.x, c.y, s2 + 3), 9.0) + 0.03 * dim, big = 0.5 + b * 0.55, g = b * exp(-dot(p - at, p - at) * (size / uFine) * (size / uFine) / (big * big)) * 2.2;
      sky += g * (chance(c.x, c.y, s2 + 4) > 0.6 ? vec3(1.0, 0.86, 0.74) : vec3(0.72, 0.86, 1.1));
    }
  }
  float clear = 1.0 - exp(-max(0.0, d.z - 0.004) * 13.0); return mix(vec3(0.05, 0.041, 0.15), sky * open + ring, clear);
}
`;
export const mixPixel =
  head +
  camera +
  place +
  sky +
  `
uniform sampler2D uLight, uWay, uCloud; uniform vec2 uSize; uniform float uTime, uTurn; out vec4 oLight;
vec3 under(vec3 o, vec3 d) {
  if (d.z > -0.02) return heaven(d, false);
  float t = (o.z + 46.0) / -d.z;
  vec2 p = o.xy + d.xy * t;
  return vec3(0.02, 0.022, 0.055) + 0.34 * exp(-max(0.0, length(p) - 80.0) / 55.0) * glowAt(atan(p.y, p.x));
}
vec3 mirrored(vec3 o, vec3 n, vec3 d, float rough) { // walks along the mirrored ray through what is already in the picture
  vec3 r = reflect(d, n), p = o + n * 0.05;
  float s = 0.25 + length(o - uEye) * 0.002, jump = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + uTurn), t = s * jump;
  vec3 sky = under(o, r);
  for (int i = 0; i < 44; i++) {
    t += s;
    s *= 1.13;
    if (t > 90.0) break;
    vec4 q = uSee * vec4(p + r * t, 1.0);
    if (q.w < 0.1) break;
    vec2 at = q.xy / q.w * 0.5 + 0.5;
    if (at.x < 0.0 || at.y < 0.0 || at.x > 1.0 || at.y > 1.0) break;
    float there = texture(uDepth, at).r, here = q.z / q.w * 0.5 + 0.5; if (there >= 1.0 || here <= there) continue;
    vec3 w = worldAt(at, there); if (length(w - uEye) < length(p + r * t - uEye) - s * 2.4 - 1.0) continue;
    float lo = t - s, hi = t;
    for (int k = 0; k < 4; k++) {
      float m = (lo + hi) * 0.5;
      q = uSee * vec4(p + r * m, 1.0);
      vec2 b = q.xy / q.w * 0.5 + 0.5;
      if (q.z / q.w * 0.5 + 0.5 > texture(uDepth, b).r) {
        hi = m;
        at = b;
      } else lo = m;
    }
    vec2 e = smoothstep(vec2(0), vec2(0.06), at) * (1.0 - smoothstep(vec2(0.94), vec2(1), at));
    return mix(sky, min(textureLod(uLight, at, clamp(log2(1.0 + rough * t * 9.0), 0.0, 5.0)).rgb, vec3(5.0)), e.x * e.y);
  }
  return sky;
}
void main() {
  float depth = texture(uDepth, vAt).r; vec3 d = normalize(worldAt(vAt, 0.9) - uEye), c; float t = 1e9;
  if (depth >= 1.0) c = heaven(d, true);
  else {
    vec3 p = worldAt(vAt, depth);
    t = length(p - uEye);
    vec4 l = texture(uLight, vAt), w = texture(uWay, vAt);
    vec3 n = normalize(w.xyz * 2.0 - 1.0);
    c = l.rgb;
    float shine = l.a + (1.0 - l.a) * pow(1.0 - min(1.0, abs(dot(d, n))), 5.0) * 0.8;
    if (shine > 0.03 && dot(c, vec3(1)) < 2.5) c += mirrored(p, n, d, w.a) * shine;
  }
  // clouds come from a smaller picture: take the neighbour that lies at the same distance
  vec4 cloud = texture(uCloud, vAt);
  if (depth < 1.0) {
    vec2 px = 1.0 / vec2(textureSize(uCloud, 0));
    float best = 1e9;
    vec4 pick = cloud;
    for (int i = 0; i < 5; i++) {
      vec2 q = vAt + (i == 0 ? vec2(0) : i == 1 ? vec2(px.x, 0) : i == 2 ? vec2(-px.x, 0) : i == 3 ? vec2(0, px.y) : vec2(0, -px.y));
      float e = abs(texture(uDepth, q).r - depth);
      if (e < best) {
        best = e;
        pick = texture(uCloud, q);
      }
    }
    cloud = pick;
  }
  c = c * cloud.a + cloud.rgb;
  float mid = -dot(uEye - vec3(0, 0, 20), d), end = min(t, mid + 150.0);
  vec3 off = uEye + d * mid - vec3(0, 0, 20);
  float air = 0.05 * exp(-dot(off, off) / 4600.0) * (0.5 + 0.5 * tanh(clamp((end - mid) / 42.0, -8.0, 8.0)));
  if (length(uEye - vec3(0, 0, 20)) < 60.0) air *= 0.6;
  vec3 q = uEye + d * min(t, max(mid, 1.0));
  c += air * (glowAt(atan(q.y, q.x)) * 0.75 + vec3(0.1, 0.1, 0.3));
  float near = -dot(uEye.xy, d.xy) / dot(d.xy, d.xy), h = uEye.z + d.z * near;
  if (near > 0.0 && near < t && h > ${f(CORE)}) {
    vec2 b = uEye.xy + d.xy * near;
    float d2 = dot(b, b), wave = 1.0 + 0.35 * sin(h * 0.22 - uTime * 5.0) * exp(-(h - ${f(CORE)}) / 60.0);
    c += exp(-(h - ${f(CORE)}) / 110.0) * wave * (2.4 * exp(-d2 / 0.35) + 0.42 * exp(-d2 / 7.0) + 0.035 * exp(-d2 / 240.0)) * vec3(0.4, 0.84, 1.0);
  }
  oLight = vec4(c, 1);
}`;

// ---- each picture is shifted by a part of a pixel and mixed with the ones before it: finer lines, and no grain ----
export const blendPixel = `#version 300 es
precision highp float;
uniform sampler2D uNow, uOld, uDepth;
uniform mat4 uBack, uWas;
uniform float uKeep;
in vec2 vAt;
out vec4 o;
vec3 tame(vec3 c) {
  return c / (1.0 + max(c.r, max(c.g, c.b)));
}
vec3 wild(vec3 c) {
  return c / max(1e-4, 1.0 - max(c.r, max(c.g, c.b)));
}
void main() {
  vec3 now = tame(texture(uNow, vAt).rgb), lo = now, hi = now, mean = vec3(0), two = vec3(0);
  ivec2 at = ivec2(gl_FragCoord.xy), most = textureSize(uNow, 0) - 1;
  float near = 1.0;
  for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) {
    ivec2 q = clamp(at + ivec2(i, j), ivec2(0), most);
    vec3 c = tame(texelFetch(uNow, q, 0).rgb);
    mean += c;
    two += c * c;
    near = min(near, texelFetch(uDepth, q, 0).r);
  }
  mean /= 9.0; vec3 wide = sqrt(max(vec3(0), two / 9.0 - mean * mean)) * 1.4; lo = mean - wide; hi = mean + wide;
  vec4 p = uBack * vec4(vec3(vAt, min(near, 0.99999)) * 2.0 - 1.0, 1.0), q = uWas * vec4(p.xyz / p.w, 1.0);
  vec2 was = q.xy / q.w * 0.5 + 0.5;
  if (uKeep <= 0.0 || q.w <= 0.0 || was.x < 0.0 || was.y < 0.0 || was.x > 1.0 || was.y > 1.0) { o = vec4(wild(now), 1); return; }
  vec3 old = tame(texture(uOld, was).rgb); if (uKeep < 0.94) old = clamp(old, lo, hi); o = vec4(wild(mix(now, old, uKeep)), 1);
}`;
export const copyPixel = `#version 300 es
precision highp float; uniform sampler2D uFrom; in vec2 vAt; out vec4 o; void main() { o = texture(uFrom, vAt); }`;

// ---- everything that flies, falls or blinks: short strokes of light ----
export const sparkVertex =
  head +
  camera +
  `
layout(location = 0) in vec4 aWhat;
layout(location = 1) in vec4 aHow; // what: kind, lane or place, chance, chance; how: three numbers of its own, and its strength
uniform vec4 uLanes[8]; uniform float uTime; uniform vec2 uSize; out vec3 vLight; out vec2 vEnd;
vec3 lane(int i, float a, float way) {
  vec4 l = uLanes[i];
  return vec3(cos(a) * (l.x + way * 0.9), sin(a) * (l.x + way * 0.9), l.y + l.z * sin(a - l.w) + way * 0.25);
}
float level(float r) { return (r > ${f(OUT)} ? 0.0 : ceil((${f(OUT)} - r) / 8.0) * 3.0) + 0.22; }
vec3 flow(float r, float side) {
  float g = -TAU / 4.0 - 3.0 * STEP;
  return vec3(cos(g) * r - sin(g) * side, sin(g) * r + cos(g) * side, 0);
}
vec3 drop(float s, float side) {
  if (s < 1.0) {
    float r = 27.0 + ${f(EDGE - 27)} * s;
    return flow(r, side) + vec3(0, 0, level(r));
  }
  float d = (s - 1.0) / 0.35;
  return flow(${f(EDGE)} + 0.4 + 2.4 * pow(d, 0.6), side * (1.0 + d * 0.5)) - vec3(0, 0, 64.0 * pow(d, 1.4));
}
void main() {
  float end = float(gl_VertexID & 1), side = float(gl_VertexID >> 1) * 2.0 - 1.0, kind = aWhat.x, thick = 1.0, strong = aHow.w;
  vec3 p, q;
  vec3 hue = vec3(0.3, 0.85, 1.0);
  if (kind < 0.5) {
    int i = int(aWhat.y);
    float way = aHow.x, a = aWhat.z * TAU + way * uTime * aHow.y / uLanes[i].x, tail = aHow.z / uLanes[i].x * way;
    p = lane(i, a - tail, way);
    q = lane(i, a, way);
    hue = way > 0.0 ? vec3(1.0, 0.2, 0.12) : vec3(0.7, 0.9, 1.0);
    thick = 1.5;
  }
  else if (kind < 1.5) {
    float way = aHow.x;
    p = lane(int(aWhat.y), aWhat.z * TAU, way);
    q = lane(int(aWhat.y), aWhat.w * TAU, way);
    hue = way > 0.0 ? vec3(1.0, 0.2, 0.12) : vec3(0.7, 0.9, 1.0);
    vEnd = vec2(1);
  }
  else if (kind < 2.5) {
    float s = fract(aWhat.z + uTime * aHow.y) * 1.35, d = max(0.0, (s - 1.0) / 0.35);
    q = drop(s, aHow.x);
    p = drop(max(0.0, s - 0.014 - d * 0.05), aHow.x);
    hue = vec3(0.22 + 0.5 * aHow.z * aHow.z, 0.8, 1.0);
    strong *= 1.0 - d * 0.75;
  }
  else if (kind < 3.5) {
    float h = fract(aWhat.z + uTime * aHow.y);
    p = vec3(aHow.x * cos(aWhat.w * TAU), aHow.x * sin(aWhat.w * TAU), ${f(CORE)} + 75.0 * h);
    q = p + vec3(0, 0, aHow.z);
    strong *= 1.0 - h;
  }
  else {
    p = aHow.xyz;
    q = p + vec3(0, 0, 0.25);
    hue = vec3(1.0, 0.2, 0.12);
    thick = 2.4;
    strong *= 0.25 + 0.75 * pow(0.5 + 0.5 * sin(uTime * 1.7 + aWhat.z * TAU), 3.0);
  }
  vec4 a = uSee * vec4(p, 1.0), b = uSee * vec4(q, 1.0);
  float close_ = uSize.y / 1080.0;
  if (a.w < 0.5 || b.w < 0.5) {
    gl_Position = vec4(2, 2, 2, 1);
    return;
  }
  vec2 v = (b.xy / b.w - a.xy / a.w) * uSize;
  float l = length(v);
  vec2 u = l > 1e-4 ? v / l : vec2(0, 1), n = vec2(-u.y, u.x);
  vec4 c = end < 0.5 ? a : b;
  float wide = max(1.0, thick * close_ * clamp(160.0 / c.w, 0.8, 7.0)), pad = wide * 0.7;
  c.xy += (n * side * wide + u * (end * 2.0 - 1.0) * pad) / uSize * c.w;
  gl_Position = c;
  vEnd = vec2(kind > 0.5 && kind < 1.5 ? 1.0 : end, side);
  vLight = hue * strong;
}`;
export const sparkPixel = `#version 300 es
precision highp float; in vec3 vLight; in vec2 vEnd; out vec4 oLight; void main() { float e = 1.0 - vEnd.y * vEnd.y; oLight = vec4(vLight * e * (0.06 + 0.94 * vEnd.x * vEnd.x), 0); }`;

// ---- glow, and from light to picture ----
export const downPixel = `#version 300 es
precision highp float; uniform sampler2D uFrom; uniform float uFirst; in vec2 vAt; out vec4 o;
void main() { vec2 p = 1.0 / vec2(textureSize(uFrom, 0)); vec3 s = vec3(0); float w = 0.0;
  for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { vec3 c = texture(uFrom, vAt + vec2(i, j) * p * 1.5).rgb; if (uFirst > 0.5) c = min(c, vec3(9.0)); float k = (i == 0 ? 2.0 : 1.0) * (j == 0 ? 2.0 : 1.0); s += c * k; w += k; } o = vec4(s / w, 1); }`;
export const upPixel = `#version 300 es
precision highp float; uniform sampler2D uFrom; uniform float uWeight; in vec2 vAt; out vec4 o;
void main() { vec2 p = 1.0 / vec2(textureSize(uFrom, 0)); vec3 s = vec3(0); for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) s += texture(uFrom, vAt + vec2(i, j) * p).rgb * (i == 0 ? 2.0 : 1.0) * (j == 0 ? 2.0 : 1.0) / 16.0; o = vec4(s * uWeight, 1); }`;
export const tonePixel = `#version 300 es
precision highp float;
uniform sampler2D uLight, uGlow;
uniform float uTime, uDim, uExact;
in vec2 vAt;
out vec4 o; // uExact: how much the picture on a screen stays as it was
void main() {
  vec2 v = (vAt - 0.5) * 1.1;
  vec3 c = (texture(uLight, vAt).rgb + texture(uGlow, vAt).rgb * 0.07) * 0.95 * (1.0 - 0.55 * dot(v, v)) * uDim;
  c += max(0.0, max(c.r, max(c.g, c.b)) - 1.1) * 0.16;
  c = c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14);
  c = mix(12.92 * c, 1.055 * pow(max(c, vec3(0)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  if (uExact > 0.0) {
    vec4 s = texture(uLight, vAt);
    c = mix(c, pow(max(s.rgb / 0.75, vec3(0)), vec3(1.0 / 2.2)) * uDim, s.a * uExact);
  }
  o = vec4(c + (fract(52.9829189 * fract(dot(gl_FragCoord.xy + fract(uTime) * 60.0, vec2(0.06711056, 0.00583715)))) - 0.5) / 210.0, 1); }`;
