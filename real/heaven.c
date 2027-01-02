// The sky of the hero picture: dusk above a sea of clouds, a planet with rings seen through the air, and a city that lights the clouds around it.
// gcc -O3 -march=native -ffast-math -fopenmp heaven.c -o heaven -lm
// heaven NUMBERS.txt OUTFOLDER        NUMBERS.txt is made by heaven.py; with depth.raw in OUTFOLDER only what is really seen is worked out
// Lengths are those of the city: 1 is 2.9 m. Light: a lit window is about 1.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define PI 3.14159265358979f
typedef struct { float x, y, z; } V;
static inline V v3(float x, float y, float z) { V r = {x, y, z}; return r; }
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V mul(V a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V by(V a, V b) { return v3(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline V unit(V a) { return mul(a, 1 / sqrtf(dot(a, a) + 1e-20f)); }
static inline V mix(V a, V b, float t) { return add(mul(a, 1 - t), mul(b, t)); }
static inline float clamp(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static inline float step_(float a, float b, float v) { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
static inline uint32_t mess(uint32_t h) { h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; return h ^ (h >> 16); }
static inline float chance(int x, int y, int z, int s) { return mess((uint32_t)x * 73856093u ^ (uint32_t)y * 19349663u ^ (uint32_t)z * 83492791u ^ (uint32_t)s * 2654435761u) * (1.0f / 4294967296.0f); }

// ---- noise that repeats: gradients for soft forms, cells for heaps ----
static inline int wrap(int a, int n) { a %= n; return a < 0 ? a + n : a; }
static float lean(int x, int y, int z, int s, float u, float v, float w) {
  float a = chance(x, y, z, s) * 2 * PI, c = chance(x, y, z, s + 7) * 2 - 1, r = sqrtf(1 - c * c);
  return r * cosf(a) * u + r * sinf(a) * v + c * w;
}
static float soft3(float x, float y, float z, int n, int s) {
  x *= n; y *= n; z *= n; int i = floorf(x), j = floorf(y), k = floorf(z); float u = x - i, v = y - j, w = z - k, e[8];
  for (int c = 0; c < 8; c++) { int a = c & 1, b = c >> 1 & 1, d = c >> 2; e[c] = lean(wrap(i + a, n), wrap(j + b, n), wrap(k + d, n), s, u - a, v - b, w - d); }
#define E(t) (t * t * t * (t * (t * 6 - 15) + 10))
  float p = E(u), q = E(v), r = E(w);
#define L(a, b, t) ((a) + ((b) - (a)) * (t))
  return L(L(L(e[0], e[1], p), L(e[2], e[3], p), q), L(L(e[4], e[5], p), L(e[6], e[7], p), q), r);
}
static float heaps(float x, float y, float z, int n, int s) {
  x *= n; y *= n; z *= n; int i = floorf(x), j = floorf(y), k = floorf(z); float best = 9;
  for (int c = -1; c < 2; c++) for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) {
    int p = wrap(i + a, n), q = wrap(j + b, n), r = wrap(k + c, n);
    float dx = i + a + chance(p, q, r, s) - x, dy = j + b + chance(p, q, r, s + 1) - y, dz = k + c + chance(p, q, r, s + 2) - z, d = dx * dx + dy * dy + dz * dz;
    if (d < best) best = d;
  }
  return 1 - sqrtf(best);
}
#define BIG 128
#define SMALL 64
static float *form, *rough;
static void bake(void) {
  form = malloc(sizeof(float) * BIG * BIG * BIG); rough = malloc(sizeof(float) * SMALL * SMALL * SMALL);
#pragma omp parallel for schedule(dynamic)
  for (int k = 0; k < BIG; k++) for (int j = 0; j < BIG; j++) for (int i = 0; i < BIG; i++) {
    float x = (i + .5f) / BIG, y = (j + .5f) / BIG, z = (k + .5f) / BIG, p = 0, a = 1, all = 0;
    for (int o = 0, n = 4; o < 5; o++, n *= 2, a *= .5f) { p += a * soft3(x, y, z, n, 100 + o * 11); all += a; }
    p = clamp(p / all * 1.5f + .5f, 0, 1);
    float h = .625f * heaps(x, y, z, 5, 3) + .25f * heaps(x, y, z, 11, 13) + .125f * heaps(x, y, z, 23, 23);
    form[(k * BIG + j) * BIG + i] = clamp((p - (1 - clamp(h, 0, 1)) * .62f) / (1 - .30f) + .12f, 0, 1);
  }
#pragma omp parallel for schedule(dynamic)
  for (int k = 0; k < SMALL; k++) for (int j = 0; j < SMALL; j++) for (int i = 0; i < SMALL; i++) {
    float x = (i + .5f) / SMALL, y = (j + .5f) / SMALL, z = (k + .5f) / SMALL;
    rough[(k * SMALL + j) * SMALL + i] = clamp(.55f * heaps(x, y, z, 4, 51) + .28f * heaps(x, y, z, 9, 61) + .17f * heaps(x, y, z, 19, 71), 0, 1);
  }
}
static inline float read3(const float *b, int n, float x, float y, float z) {
  x = x * n - .5f; y = y * n - .5f; z = z * n - .5f; float fx = floorf(x), fy = floorf(y), fz = floorf(z); int i = (int)fx & (n - 1), j = (int)fy & (n - 1), k = (int)fz & (n - 1), i1 = (i + 1) & (n - 1), j1 = (j + 1) & (n - 1), k1 = (k + 1) & (n - 1);
  float u = x - fx, v = y - fy, w = z - fz; const float *a = b + (k * n + j) * n, *c = b + (k * n + j1) * n, *d = b + (k1 * n + j) * n, *e = b + (k1 * n + j1) * n;
  return L(L(L(a[i], a[i1], u), L(c[i], c[i1], u), v), L(L(d[i], d[i1], u), L(e[i], e[i1], u), v), w);
}

// ---- what the numbers say ----
static int W, H, SPP, LAMPS; static V eye, back, rightv, over, sun, home, pole; static float kpx, cx, cy, R, hull = 101, foggy = 1.0f / 2600;
static struct { V at, light; } lamp[64];
static V dusk, zenith_, belt, shade_, air_;

// ---- the clouds ----
#define TOP 150.0f
#define FLOOR_ -96.0f
// how thick: 0 outside. fine: with all the small things, which only matter close by
static float cloud(V p, int fine) {
  float r = sqrtf(p.x * p.x + p.y * p.y);
  if (p.z > TOP || p.z < FLOOR_) return 0;
  // where the sea is high and where it is low; it keeps away from the hull a little and is torn there
  float swell = read3(form, BIG, p.x / 1150 + .31f, p.y / 1150 + .62f, .37f), bay = read3(form, BIG, p.x / 430 + .11f, p.y / 430 + .27f, .71f), dish = expf(-powf(r / 138, 4));
  float top = -50 + 92 * (swell - .28f) + 30 * (bay - .3f) - 20 * dish, tall = 34 + 40 * step_(.25f, .6f, swell);
  if (r > 520) { float far = read3(form, BIG, p.x / 2700 + .17f, p.y / 2700 + .43f, .83f), up = step_(.34f, .74f, far) * step_(520, 1500, r); top += 118 * up; tall += 74 * up; } // towers on the horizon
  float h = (p.z - (top - tall)) / tall; // 0 at the foot of the heaps, 1 at their heads
  if (h > 1.02f) return 0;
  float round_ = h > 0 ? 1 - h * h * h : 1, cover = clamp(.80f * round_ - .20f * dish * step_(-.6f, 1, h), 0, 1);
  float base = .72f * read3(form, BIG, p.x / 262, p.y / 262, p.z / 170) + .28f * read3(form, BIG, p.x / 97 + .3f, p.y / 97, p.z / 97);
  float d = base - (1 - cover);
  if (h < -.35f) d += .5f * step_(-.35f, -1.4f, h) * (1 - .55f * dish); // further down it is thick everywhere
  if (d <= 0) return 0;
  d = clamp(d / (cover + .02f), 0, 1);
  if (!fine) return d * .82f;
  // small heaps bite into the edge, and smaller ones into them
  float a = 1 - read3(rough, SMALL, p.x / 37, p.y / 37, p.z / 37 + .2f), edge = 1 - step_(.06f, .90f, d);
  a = .64f * a + .36f * (1 - read3(rough, SMALL, p.x / 91 + .7f, p.y / 91 + .1f, p.z / 91)); d -= edge * 0.52f * a;
  if (d > 0 && fine > 1) d -= edge * .26f * (1 - read3(rough, SMALL, p.x / 9.7f + .4f, p.y / 9.7f, p.z / 9.7f));
  return d > 0 ? clamp(d * 3.2f, 0, 1) : 0; // the border of a heap is sharp
}
#define THICK .30f // of the light a cloud takes on the way of 1

static V air(V d) { // the light of the air from one side: dark blue above, the shadow of the world at the horizon with the rose belt over it, and the last of the day where the sun went down
  float e = asinf(clamp(d.z, -1, 1)) * 57.2958f, flat = 1 / sqrtf(d.x * d.x + d.y * d.y + 1e-9f), s = 1 / sqrtf(sun.x * sun.x + sun.y * sun.y), toward = (d.x * sun.x + d.y * sun.y) * flat * s, up = e > 0 ? e : 0;
  V c = add(mul(zenith_, 1), mul(air_, expf(-up / 17) * .9f));
  c = add(c, mul(belt, (.62f - .38f * toward) * expf(-(up - 11) * (up - 11) / 62)));
  c = add(c, mul(shade_, expf(-up / 4.2f)));
  float day = .5f + .5f * toward; day = day * day * day * day;
  return add(c, mul(dusk, day * (expf(-up / 7.5f) + .25f * expf(-up / 24))));
}

static float ringnoise(float r, int s) { float x = r * 260; int i = floorf(x); float t = x - i; return L(chance(i, 0, 0, s), chance(i + 1, 0, 0, s), t * t * (3 - 2 * t)); }
// one number along a line, flat in the middle of a stripe and quick at its border: that is how ringlets and belts lie next to each other
static float stripe(float x, int s, float quick) { int i = floorf(x); float t = clamp((x - i - .5f) * quick + .5f, 0, 1); return L(chance(i, 1, 0, s), chance(i + 1, 1, 0, s), t * t * (3 - 2 * t)); }
static void rings(float r, float *tau, float *pale) { // radius in those of the planet: C, B, the gap, A with its two thin gaps, and a thin one far out
  *tau = 0; *pale = .4f; float fine = .5f * stripe(r * 190, 1, 1.6f) + .3f * ringnoise(r * 2.1f, 2) + .2f * stripe(r * 71, 3, 2.2f), wide_ = stripe(r * 27, 4, 2.6f);
  if (r > 1.239f && r < 1.526f) { float plateau = stripe(r * 62, 5, 5) > .66f ? 1 : 0; *tau = (.04f + .10f * (r - 1.239f) / .287f + .22f * plateau) * (.5f + fine); *pale = .22f; }
  else if (r >= 1.526f && r < 1.95f) { float in = step_(1.60f, 1.66f, r); *tau = L(.55f + .5f * fine, .9f + 2.6f * fine * (.35f + wide_), in) * (r > 1.90f ? .8f : 1); *pale = .44f + .20f * fine + .07f * wide_; }
  else if (r >= 1.95f && r < 2.03f) { *tau = .035f + .11f * step_(.45f, .7f, fine) * step_(1.955f, 1.968f, r); *pale = .26f; }
  else if (r >= 2.03f && r < 2.27f) { *tau = fabsf(r - 2.214f) < .0034f || fabsf(r - 2.263f) < .0012f ? .01f : .42f + .34f * fine + .16f * step_(2.06f, 2.03f, r); *pale = .42f + .14f * fine; }
  else if (fabsf(r - 2.32f) < .003f) *tau = .09f;
}
// belts and zones: where on the ball, how bright (0 to 1) and how warm
static void belts(float lat, float lon, float *g, float *warm) {
  float w1 = read3(form, BIG, lon * .55f, lat * 2.3f, .3f) - .35f, w2 = read3(form, BIG, lon * 1.9f, lat * 7.1f, .6f) - .35f, w3 = read3(form, BIG, lon * 5.3f, lat * 23, .1f) - .35f, jet = stripe(lat * 9, 90, 2), a = lat + (.010f * w1 + .006f * w2 + .0032f * w3) * (.3f + 1.3f * jet);
  float broad = stripe(a * 6.5f + .2f, 91, 2.4f), mid = stripe(a * 17, 92, 2.8f), thin = stripe(a * 46, 93, 2.2f), hair = stripe(a * 118, 94, 1.6f);
  *g = clamp(.40f * broad + .30f * mid + .19f * thin + .11f * hair + .10f * w2 + .06f * w3 + .04f, 0, 1);
  *warm = clamp(.5f * stripe(a * 8.3f + .4f, 95, 1.8f) + .32f * stripe(a * 29, 96, 2) + .18f * stripe(a * 77, 97, 1.7f), 0, 1);
}

// everything behind the clouds: air, stars, rings, planet. The planet hangs behind the air, so its dark side can never be darker than the sky next to it
static V beyond(V d, int star) {
  if (d.z < 0) { // through the gaps one sees the next floor of clouds, far below and already in the shadow of the world
    V low = mul(add(mul(zenith_, .30f), mul(air_, .22f)), 1); float t = (-760 - eye.z) / (d.z - 1e-6f); V p = add(eye, mul(d, t)); float n = .56f * read3(form, BIG, p.x / 1900 + .2f, p.y / 1900, .21f) + .28f * read3(form, BIG, p.x / 560, p.y / 560 + .6f, .55f) + .16f * read3(form, BIG, p.x / 170, p.y / 170, .8f), m = step_(.26f, .62f, n) * expf(-t / 5200);
    low = mix(low, add(mul(low, 1.9f), mul(belt, .16f)), m); return mix(air(d), low, step_(0, .10f, -d.z)); }
  V c = air(d); float e = clamp(d.z, 0, 1), clear = .80f * (1 - expf(-e * 9)) , c0 = dot(d, home), open = 1; V far = v3(0, 0, 0);
  float q = c0 * c0 - 1 + R * R, t = c0 > 0 && q > 0 ? c0 - sqrtf(q) : 9, n = dot(d, pole), s = dot(home, pole) / (fabsf(n) > 1e-9f ? n : 1e-9f), sp = dot(sun, pole);
  if (s > 0 && s < 4) {
    V p = add(mul(d, s), mul(home, -1)); float r = sqrtf(dot(p, p)) / R, tau, pale;
    if (r > 1.2f && r < 2.4f && s < t) {
      rings(r, &tau, &pale); float mu = fabsf(n) + .02f, m0 = fabsf(sp) + .02f, b = dot(p, sun), off = sqrtf(dot(add(p, mul(sun, -b)), add(p, mul(sun, -b)))) / R, lit = b < 0 ? clamp((off - .985f) * 40, .015f, 1) : 1;
      far = mul(mix(v3(.90f, .74f, .58f), v3(1, .91f, .80f), step_(.25f, .62f, pale)), .62f * pale * lit * m0 / (mu + m0) * (1 - expf(-tau * (1 / mu + 1 / m0)))); open = expf(-tau / mu);
    }
  }
  // how near the ray passes to the middle of the planet, for the thin haze over its edge
  float miss = c0 > 0 ? sqrtf(fmaxf(0, 1 - c0 * c0)) / R : 9;
  if (t < 9) {
    V p = mul(add(mul(d, t), mul(home, -1)), 1 / R); float m0 = dot(p, sun), mu = clamp(-dot(d, p), .004f, 1), lat = asinf(clamp(dot(p, pole), -1, 1)); V a = unit(cross(pole, home)), b = cross(pole, a); float lon = atan2f(dot(p, b), dot(p, a));
    // a ball of haze: darker towards its edge, a soft end of the day, a little light that leaks around it
    float lit = step_(-.10f, .16f, m0) * powf(clamp(m0, .003f, 1), .86f) * (.34f + .66f * powf(mu, .42f)), k = -dot(p, pole) / (fabsf(sp) > 1e-6f ? sp : 1e-6f), tau, pale; V u = add(p, mul(sun, k)); float r = sqrtf(dot(u, u));
    if (k > 0 && r > 1.2f && r < 2.4f) { rings(r, &tau, &pale); lit *= .10f + .90f * expf(-tau / (fabsf(sp) + .05f)); }
    float g, warm; belts(lat, lon, &g, &warm); V skin = mix(mix(v3(.50f, .33f, .235f), v3(.60f, .33f, .19f), warm), mix(v3(1.0f, .90f, .76f), v3(1.0f, .80f, .56f), warm), step_(.10f, .80f, g)); skin = mix(skin, v3(.52f, .60f, .68f), .55f * step_(.85f, 1.35f, lat));
    far = add(far, mul(skin, open * .285f * lit)); open = 0;
  } else if (miss > 1 && miss < 1.02f) { V p = unit(add(mul(d, c0), mul(home, -1))); float m0 = dot(p, sun); far = add(far, mul(v3(.95f, .78f, .62f), open * .10f * step_(-.1f, .25f, m0) * powf(clamp(m0, .003f, 1), .7f) * expf(-(miss - 1) / .0026f))); }
  if (star && open > .2f) { // small and few: it is not night yet
    float a = atan2f(d.y, d.x), el = asinf(clamp(d.z, -1, 1)), cell = .034f, x = a * cosf(el) / cell, y = el / cell; int i = floorf(x), j = floorf(y); float h = chance(i, j, 1, 5);
    if (h < .30f) { float sx = i + .15f + .7f * chance(i, j, 2, 5), sy = j + .15f + .7f * chance(i, j, 3, 5), px = cell * kpx, rr = ((x - sx) * (x - sx) + (y - sy) * (y - sy)) * px * px, m = powf(chance(i, j, 4, 5), 7), w = W / 1920.0f; w = (w < .5f ? .5f : w) * (.75f + .5f * m); float b = (.012f + .55f * m) * expf(-rr / (w * w)) * step_(.05f, .45f, d.z); far = add(far, mul(mix(v3(1, .86f, .72f), v3(.78f, .88f, 1), chance(i, j, 6, 5)), b * open)); }
  }
  return add(c, mul(far, clear));
}

static inline float hg(float c, float g) { float q = 1 + g * g - 2 * g * c; return (1 - g * g) / (4 * PI * q * sqrtf(q)); }
// light that a cloud sends to the eye from t0 to t1; left is how much comes through from behind
static V march(V o, V d, float t1, float luck, float *left) {
  V sum = v3(0, 0, 0); *left = 1; float t0 = 0, top = TOP; if (o.z > top && d.z >= 0) return sum;
  // near the city nothing is above -2, so a ray may begin there
  float a = d.x * d.x + d.y * d.y, b = o.x * d.x + o.y * d.y, q = b * b - a * (o.x * o.x + o.y * o.y - 520 * 520), leave = q > 0 ? (-b + sqrtf(q)) / a : 0; if (o.x * o.x + o.y * o.y > 520 * 520) leave = 0;
  if (o.z > 6) t0 = d.z < -1e-5f ? fminf((6 - o.z) / d.z, leave) : leave;
  if (d.z > 1e-5f) t1 = fminf(t1, (top - o.z) / d.z); if (d.z < -1e-5f) t1 = fminf(t1, (FLOOR_ - o.z) / d.z);
  t1 = fminf(t1, 7000); if (t0 >= t1) return sum;
  float ph[5], g = .78f; float cs = dot(d, sun); for (int i = 0; i < 5; i++, g *= .55f) ph[i] = .5f * hg(cs, g) + .5f * hg(cs, -.25f * g);
  // veil_: far away a cloud takes the colour of the sky right above the horizon, so there is no line between them
  V above = air(v3(0, 0, 1)), low_ = air(unit(v3(d.x, d.y, .06f))), veil_ = air(unit(v3(d.x, d.y, .002f))); float t = t0; int empty = 9; t += (1.2f + t * .004f) * luck;
  for (int n = 0; n < 900 && t < t1 && *left > .012f; n++) {
    float st = .85f + t * .0042f; V p = add(o, mul(d, t)); int fine = t < 800 ? 2 : t < 2400 ? 1 : 0;
    if (empty > 4) { if (cloud(p, 0) <= 0) { t += st * 3; continue; } t -= st * 2; if (t < t0) t = t0 + .01f; empty = 0; p = add(o, mul(d, t)); }
    float den = cloud(p, fine);
    if (den <= .003f) { empty++; t += st; continue; } empty = 0;
    // how much cloud lies towards the last daylight, towards the sky and towards the city
    float ts = 0, last = 0; for (int i = 0; i < 6; i++) { float far = .9f * (float)(1 << i) * .85f, mid = (last + far) * .5f; ts += cloud(add(p, mul(sun, mid)), i < 2 && t < 900) * (far - last) * THICK; last = far; }
    float tu = (cloud(add(p, v3(0, 0, 3)), 0) * 6 + cloud(add(p, v3(1, 1, 11)), 0) * 12) * THICK, r = sqrtf(p.x * p.x + p.y * p.y) + .01f;
    float direct = 0, e = 1, f = 1; for (int i = 0; i < 5; i++, e *= .55f, f *= .42f) direct += e * ph[i] * expf(-ts * f);
    float sky_ = .72f * expf(-tu * .62f) + .26f * expf(-tu * .15f) + .03f;
    // the heads of the small heaps stand in the light, the furrows between them see little of the sky
    float head = t < 2600 ? (.66f * read3(rough, SMALL, p.x / 37, p.y / 37, p.z / 37 + .2f) + .34f * read3(rough, SMALL, p.x / 9.7f + .4f, p.y / 9.7f, p.z / 9.7f)) : .5f, furrow = 0.395f + 1.1f * head; sky_ *= furrow; direct *= furrow;
    V light = add(mul(dusk, direct * 5.2f), mul(above, sky_ * 1.25f));
    light = add(light, mul(low_, .16f * expf(-tu * .2f)));
    if (r < 620) { // the city: lamps around its edge; the disc hides them from what lies under it
      V in = unit(v3(-p.x, -p.y, clamp(-p.z, 0, 60) + r * .22f)); float tc = (cloud(add(p, mul(in, 3)), 0) * 5 + cloud(add(p, mul(in, 10)), 0) * 9 + cloud(add(p, mul(in, 26)), 0) * 18) * THICK, pass = .55f * expf(-tc * .8f) + .28f * expf(-tc * .25f) + .05f; V c = v3(0, 0, 0);
      for (int i = 0; i < LAMPS; i++) { V l = add(lamp[i].at, mul(p, -1)); float d2 = dot(l, l) + 260, hid = 1; if (r < hull) hid = .10f; else { float k = -p.z / (lamp[i].at.z - p.z), x = p.x + (lamp[i].at.x - p.x) * k, y = p.y + (lamp[i].at.y - p.y) * k; hid = .10f + .90f * step_(-6, 7, sqrtf(x * x + y * y) - hull + 9); } c = add(c, mul(lamp[i].light, hid / d2)); }
      light = add(light, mul(c, pass));
    }
    float through = expf(-den * THICK * st), fade = expf(-t * foggy), w = *left * (1 - through);
    sum = add(sum, mul(add(mul(light, fade), mul(veil_, 1 - fade)), w)); *left *= through; t += st;
  }
  if (*left < .013f) *left = 0;
  return sum;
}

int main(int argc, char **argv) {
  if (argc < 3) return 1;
  FILE *f = fopen(argv[1], "r"); if (!f) return 2; float k; char word[32]; int envw = 0;
#define GET(v) if (fscanf(f, "%f %f %f", &v.x, &v.y, &v.z) != 3) return 3
  while (fscanf(f, "%31s", word) == 1) {
    if (!strcmp(word, "size")) { if (fscanf(f, "%d %d %d", &W, &H, &SPP) != 3) return 3; }
    else if (!strcmp(word, "lens")) { if (fscanf(f, "%f %f %f", &kpx, &cx, &cy) != 3) return 3; }
    else if (!strcmp(word, "around")) { if (fscanf(f, "%d", &envw) != 1) return 3; }
    else if (!strcmp(word, "planet")) { GET(home); GET(pole); if (fscanf(f, "%f", &R) != 1) return 3; }
    else if (!strcmp(word, "fog")) { if (fscanf(f, "%f", &k) != 1) return 3; foggy = k; }
    else if (!strcmp(word, "lamp")) { if (LAMPS > 63) return 4; GET(lamp[LAMPS].at); GET(lamp[LAMPS].light); LAMPS++; }
    else { V *to = !strcmp(word, "eye") ? &eye : !strcmp(word, "back") ? &back : !strcmp(word, "right") ? &rightv : !strcmp(word, "over") ? &over : !strcmp(word, "sun") ? &sun : !strcmp(word, "dusk") ? &dusk : !strcmp(word, "zenith") ? &zenith_ : !strcmp(word, "belt") ? &belt : !strcmp(word, "shade") ? &shade_ : !strcmp(word, "air") ? &air_ : 0; if (!to) return 5; GET((*to)); }
  }
  fclose(f);
  if (W < 16 || W > 7680 || H < 16 || H > 4320 || SPP < 1 || SPP > 256 || envw < 0 || envw > 4096) return 6;
  bake(); char name[600];
  if (envw) { // everything around as one picture, for the light in the city: the first row is straight down
    int w = envw, h = envw / 2; float *out = calloc((size_t)w * h * 3, 4);
#pragma omp parallel for schedule(dynamic)
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { float p = -((i + .5f) / w - .5f) * 2 * PI, q = ((j + .5f) / h - .5f) * PI, left; V d = v3(cosf(p) * cosf(q), sinf(p) * cosf(q), sinf(q)), c = march(v3(0, 0, 30), d, 1e9f, .5f, &left), s = beyond(d, 0); c = add(c, mul(s, left)); float *o = out + (j * w + i) * 3; o[0] = c.x; o[1] = c.y; o[2] = c.z; }
    snprintf(name, 600, "%s/around.raw", argv[2]); f = fopen(name, "wb"); if (!f) return 7; fwrite(out, 4, (size_t)w * h * 3, f); fclose(f); free(out);
  }
  size_t n = (size_t)W * H; uint8_t *open = 0; float *depth = 0, *behind = calloc(n * 3, 4), *front = calloc(n * 4, 4);
  snprintf(name, 600, "%s/depth.raw", argv[2]); f = fopen(name, "rb"); if (f) { depth = malloc(n * 4); if (fread(depth, 4, n, f) != n) return 8; fclose(f); }
  snprintf(name, 600, "%s/open.raw", argv[2]); f = fopen(name, "rb"); if (f) { open = malloc(n); if (fread(open, 1, n, f) != n) return 8; fclose(f); } // pixels that are not covered all over: one sees the sky through them
#pragma omp parallel for schedule(dynamic, 2)
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    size_t p = (size_t)y * W + x; float far = depth ? depth[p] : 1e9f; V sumb = v3(0, 0, 0), sumf = v3(0, 0, 0); float keep = 0; int edge = 0;
    if (open) edge = open[p]; else if (depth) for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) { int X = x + a, Y = y + b; if (X >= 0 && Y >= 0 && X < W && Y < H && (depth[(size_t)Y * W + X] < 1e8f) != (far < 1e8f)) edge = 1; }
    int solid = far < 1e8f, many = SPP;
    for (int s = 0; s < many; s++) {
      float jx = (s + .5f) / many, jy = chance(x, y, s, 77), luck = chance(x, y, s, 99); float u = (x + jx - cx) / kpx, v = -(y + jy - cy) / kpx; V d = unit(add(add(mul(rightv, u), mul(over, v)), mul(back, -1)));
      if (!solid || edge) { float left; V c = march(eye, d, 1e9f, luck, &left); if (left > 0) { V b = v3(0, 0, 0); for (int g = 0; g < 6; g++) { float gx = fmodf(jx + g * .6180340f, 1), gy = fmodf(jy + (g + .5f) / 6, 1), gu = (x + gx - cx) / kpx, gv = -(y + gy - cy) / kpx; b = add(b, beyond(unit(add(add(mul(rightv, gu), mul(over, gv)), mul(back, -1))), 1)); } c = add(c, mul(b, left / 6)); } sumb = add(sumb, c); } // the thin rings need more looks than the clouds
      if (solid) { float left = 1; V c = v3(0, 0, 0); if (eye.z + d.z * far < 6) c = march(eye, d, far, luck, &left); sumf = add(sumf, c); keep += left; }
    }
    float i = 1.0f / many; behind[p * 3] = sumb.x * i; behind[p * 3 + 1] = sumb.y * i; behind[p * 3 + 2] = sumb.z * i; front[p * 4] = sumf.x * i; front[p * 4 + 1] = sumf.y * i; front[p * 4 + 2] = sumf.z * i; front[p * 4 + 3] = solid ? keep * i : 1;
  }
  snprintf(name, 600, "%s/behind.raw", argv[2]); f = fopen(name, "wb"); if (!f) return 7; fwrite(behind, 4, n * 3, f); fclose(f);
  snprintf(name, 600, "%s/front.raw", argv[2]); f = fopen(name, "wb"); if (!f) return 7; fwrite(front, 4, n * 4, f); fclose(f);
  printf("sky %d x %d, %d rays a pixel, %d lamps\n", W, H, SPP, LAMPS); return 0;
}
