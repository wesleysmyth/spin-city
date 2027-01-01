// The books on the walls of the rooms: bindings, titles one can read, the paper one sees from above, and what else collects on a shelf.
// Nothing stands there. It is painted on the wall, but a ray goes a little way into the wall, so that it finds the side and the top of a book as the eye flies by.
// It is measured in heights of a window (about 2.4 m), and written down once for the processor and for graphics cards, like facade.js.
import { SIGNS } from "./details.js";

const { min, max, floor } = Math;
export const ROW = 0.1923,
  BOARD = 0.0165; // from one shelf to the next, and how thick it is
export const TITLES = [
  "REGEX",
  "TABS",
  "SPACES",
  "HOW TO EXIT VIM",
  "IT WAS DNS",
  "UNIX",
  "YAML",
  "TODO",
  "FIXME",
  "ERROR 404",
  "418 TEAPOTS",
  "CACHES",
  "NAMING THINGS",
  "OFF BY 1",
  "BUGS",
  "MORE BUGS",
  "RUBBER DUCKS",
  "CATS",
  "TEA",
  "COFFEE",
  "SLEEP",
  "THE MOON",
  "SATURN",
  "CLOUDS",
  "MAPS",
  "MERGE",
  "REBASE",
  "NULL",
  "UNDEFINED",
  "SEMVER",
  "LEGACY CODE",
  "DEADLINES",
  "MEETINGS",
  "TESTS",
  "FLAKY TESTS",
  "LGTM",
  "SHIP IT",
  "PIXELS",
  "RAYS",
  "CRON",
  "TIME ZONES",
  "LEAP YEARS",
  "UTF 8",
  "FLOATS",
  "0 1 2 3",
  "README",
  "CHANGELOG",
  "GREEN SQUARES",
  "FIRST ISSUE",
  "WORKS ON MINE",
  "RECURSION",
  "SEE RECURSION",
  "BIG O",
  "LISP",
  "SQL",
  "PLAN B",
  "CITIES",
  "WINDOWS",
  "SPIN CITY",
  "LAST COMMIT",
  "NOT A BUG",
  "WONTFIX",
  "STACK OVERFLOW",
  "HEAD DETACHED",
  "GIT BLAME",
  "FORCE PUSH",
  "FRIDAY DEPLOY",
  "ROLLBACK",
  "HOTFIX",
  "SEGFAULT",
  "DEADLOCK",
  "RACES",
  "THREADS",
  "EMACS",
  "NANO",
  "SEMICOLONS",
  "BRACKETS",
  "MONADS",
  "POINTERS",
  "GARBAGE",
  "HEAPS",
  "TREES",
  "GRAPHS",
  "HASH",
  "SALT",
  "KEYS",
  "LOCALHOST",
  "127 0 0 1",
  "PORT 8080",
  "SUDO",
  "CHMOD 777",
  "COPY PASTE",
  "DARK MODE",
  "CSS",
  "CENTER A DIV",
  "Z INDEX 9999",
  "LOREM IPSUM",
  "FONTS",
  "KERNING",
  "NP HARD",
  "HALTING",
  "P VS NP",
  "PRIMES",
  "PI",
  "42",
  "INFINITY",
  "ZERO DAYS",
  "PASSWORDS",
  "BACKUPS",
  "PRINTERS",
  "CABLES",
  "INBOX 0",
  "STANDUPS",
  "TECH DEBT",
  "MVP",
  "V2",
  "FINAL FINAL 2",
  "DOCS",
  "OCEANS",
  "RAIN",
  "DAYS OFF",
  "WEEKENDS",
];
const LONG = 16; // for each title: how many letters, and then the letters
export const titles = Uint8Array.from(
  TITLES.flatMap((t) => [t.length, ...Array.from({ length: LONG - 1 }, (_, i) => SIGNS.indexOf(t[i] ?? " "))]),
);

//   x, y: from the lower left corner. wide: of all of it, in so many bays and rows. bare: no posts and no back, only boards on a wall. sx, sy: how far a ray goes sideways and up on its way into the wall. size: of a pixel
//   it gives back red, green and blue of the material, and red is below zero where one sees the wall
export const shelf = `
  float bay = wide / float(bays), s1 = clamp(0.0012 / size - 0.4, 0.0, 1.0), s3 = clamp(0.003 / size - 0.4, 0.0, 1.0), k = 1.0, dim = 1.0;
  int c = cell(x / bay), j = cell(y / ${ROW});
  float u = x - float(c) * bay, v = y - float(j) * ${ROW}, edge = bare ? 0.0 : 0.011, w = bay - 2.0 * edge;
  bool post = u < edge || u > bay - edge;
  red = -1.0;
  if (j < rows || v < ${BOARD}) {
    if (v < ${BOARD} || post) { // the wood in front
      k = post && v > ${BOARD} ? chance(cell(x * 900.0), cell(y * 9.0), 70) : chance(cell(x * 9.0), cell(y * 900.0), 71);
      k = 0.9 + 0.3 * s1 * (k - 0.5);
      if (v < ${BOARD}) k *= v > 0.0147 ? 1.5 : v < 0.0015 ? 0.45 : 1.0;
      else k *= abs(min(u, bay - u) - edge) < 0.0013 ? 0.55 : 0.92;
      red = 0.33 * k;
      green = 0.185 * k;
      blue = 0.085 * k;
    } else {
      int n = max(1, cell(w / 0.105)); float group = w / float(n), before = 9.0; bool found = false;
      for (int i = 0; i < 4 && !found; i++) { // at the front, and then a little farther in each time
        float z = 0.005 + 0.027 * float(i), a = u - edge + sx * z, b = v - ${BOARD} + sy * z; dim = 1.0 - 6.5 * z;
        if (!bare && (a < 0.0 || a > w || b < 0.0 || b > ${(ROW - BOARD).toFixed(4)})) {
          found = true;
          k = b < 0.0 ? 0.8 : 0.42;
          red = 0.3 * k;
          green = 0.17 * k;
          blue = 0.08 * k;
        }
        else if (a > 0.0 && a < w && b > 0.0) {
          int g = min(n - 1, cell(a / group)), own = g + c * 16 + 1, number = 0, like = 0;
          float e = a - float(g) * group, kind = chance(own, j, id + 90), t = -1.0, f = 0.0, bw = 0.02, len = 0.1, high = 0.0, per = 0.0, p = 0.0, lo = 0.0, hi = 0.0;
          if (kind < 0.72 || kind > 0.9) { // books that stand, some of them as a set. In some places only three, and one that leans on them
            int many = 5 + cell(4.9 * chance(own, j, id + 91));
            bool set = kind < 0.12, loose = kind > 0.9;
            per = group / float(many);
            p = e / per;
            if (loose && p > 3.0) p = max(2.999, p - 0.3 * max(0.0, 0.12 - b) / per);
            int m = min(many - 1, cell(p));
            lo = float(m) + (m > 0 && !set && !loose ? 0.5 * chance(m + own * 32, j, id + 92) - 0.25 : 0.0);
            hi = float(m + 1) + (m + 1 < many && !set && !loose ? 0.5 * chance(m + 1 + own * 32, j, id + 92) - 0.25 : 0.0);
            if (p < lo) {
              m -= 1;
              hi = lo;
              lo = float(m) + (m > 0 ? 0.5 * chance(m + own * 32, j, id + 92) - 0.25 : 0.0);
            } else if (p >= hi) {
              m += 1;
              lo = hi;
              hi = float(m + 1) + (m + 1 < many ? 0.5 * chance(m + 1 + own * 32, j, id + 92) - 0.25 : 0.0);
            }
            number = m + own * 32;
            like = set ? own * 32 : number;
            high = 0.098 + 0.055 * chance(like, j, id + 94);
            if (loose && p > 2.998) high = p < 3.0 ? 0.0 : 0.12;
            if (b < high && m < (loose ? 4 : many) && (set || loose || chance(number, j, id + 93) > 0.04)) {
              t = (p - lo) / (hi - lo);
              bw = (hi - lo) * per;
              f = high - b;
              len = high;
            }
          } else if (kind < 0.81) { // books that lie on each other
            int m = cell(b / 0.0185), many = 3 + cell(3.0 * chance(own, j, id + 91));
            number = m + own * 32;
            like = number;
            lo = 0.016 * chance(number, j, id + 92);
            hi = group - 0.016 * chance(number, j, id + 93);
            high = 0.0185 * float(many);
            if (m < many && e > lo && e < hi) {
              t = fract(b / 0.0185);
              bw = 0.0185;
              f = e - lo;
              len = hi - lo;
            }
          } else if (i == 0) { // or something else
            e -= 0.5 * group; kind = chance(own, j, id + 98); k = chance(own, j, id + 99);
            if (kind < 0.27) { // a planet with a ring
              p = b - 0.07;
              lo = e * 0.94 + p * 0.34;
              hi = p * 0.94 - e * 0.34;
              per = hypot(e, p);
              f = hypot(lo, hi * 3.4);
              if (f > 0.043 && f < 0.056 && (per > 0.033 || hi < 0.0)) {
                k = f < 0.0485 && f > 0.047 ? 0.25 : 0.8;
                red = 0.8 * k;
                green = 0.66 * k;
                blue = 0.5 * k;
              }
              else if (per < 0.033) {
                f = (0.25 + 0.9 * max(0.0, 0.5 * sqrt(1.0 - per * per / 0.0011) + (p - e) * 11.0)) * (0.86 + 0.14 * sin(hi * 420.0 + 2.0 * sin(lo * 90.0)));
                red = (k < 0.5 ? 0.62 : 0.12) * f;
                green = (k < 0.5 ? 0.26 : 0.34) * f;
                blue = (k < 0.5 ? 0.3 : 0.62) * f;
              }
              else if ((abs(e) < 0.0022 && b < 0.04) || (abs(e) < 0.018 && b < 0.005)) { red = 0.1; green = 0.09; blue = 0.1; }
            } else if (kind < 0.52) { // a cactus
              lo = abs(e);
              per = hypot(e, max(0.0, abs(b - 0.066) - 0.03)) - 0.0155;
              p = e > 0.0 ? 0.062 : 0.05;
              hi = min(hypot(max(0.0, lo - 0.024), b - p), hypot(lo - 0.026, max(0.0, abs(b - p - 0.011) - 0.011))) - 0.0066;
              if (b < 0.032) {
                if (lo < 0.0135 + 0.16 * b) {
                  k = b > 0.025 ? 1.15 : 0.9;
                  k *= 1.0 - 900.0 * (e + 0.004) * (e + 0.004);
                  red = 0.56 * k;
                  green = 0.21 * k;
                  blue = 0.1 * k;
                }
              }
              else if (hypot(e - 0.004, b - 0.113) < 0.0058) { red = 0.85; green = 0.16; blue = 0.4; }
              else if (min(per, hi) < 0.0) {
                k = (0.62 + 0.38 * abs(sin(e * 420.0))) * (per < 0.0 ? 1.0 - 1400.0 * (e + 0.003) * (e + 0.003) : 0.85);
                if (fract(b * 130.0 + 0.5 * float(cell(e * 134.0))) < 0.16 && abs(sin(e * 420.0)) > 0.85) k = mix(k, 2.4, s1);
                red = 0.07 * k;
                green = 0.28 * k;
                blue = 0.1 * k;
              }
            } else if (kind < 0.74) { // a cup, for whatever it was
              lo = abs(e);
              per = b < 0.016 ? 0.021 : b < 0.021 ? 0.012 : b < 0.042 ? 0.0038 : b < 0.096 ? 0.008 + 0.021 * sqrt((b - 0.042) / 0.054) : b < 0.0995 ? 0.0315 : -1.0;
              hi = abs(hypot(lo - 0.031, b - 0.074) - 0.0125);
              if (lo < per) {
                p = e / per;
                k = b < 0.016 ? 0.12 : 0.3 + 0.75 * max(0.0, 1.0 - 2.2 * (p + 0.35) * (p + 0.35)) + 0.35 * max(0.0, 1.0 - 30.0 * (p - 0.62) * (p - 0.62));
                if (b < 0.016) {
                  red = 0.14;
                  green = 0.07;
                  blue = 0.05;
                  if (lo < 0.011 && abs(b - 0.008) < 0.0042) {
                    red = 0.7;
                    green = 0.52;
                    blue = 0.2;
                  }
                } else {
                  red = 0.86 * k;
                  green = 0.56 * k;
                  blue = 0.14 * k;
                }
              } else if (hi < 0.0022) {
                red = 0.55;
                green = 0.34;
                blue = 0.08;
              }
            } else if (abs(e) < 0.037 && b < 0.092) { // a picture in a frame: five by five squares, the same on both sides, in one colour
              lo = e / 0.0104 + 2.5;
              hi = (b - 0.02) / 0.0104;
              red = green = blue = 0.8;
              if (max(abs(e) - 0.033, abs(b - 0.046) - 0.042) > 0.0) {
                k = abs(e) > 0.0358 || b > 0.0908 ? 1.6 : 1.0;
                red = 0.16 * k;
                green = 0.1 * k;
                blue = 0.06 * k;
              }
              else if (lo > 0.0 && lo < 5.0 && hi > 0.0 && hi < 5.0 && chance(cell(abs(lo - 2.5) + 0.5), cell(hi), own + id) > 0.48) {
                red = 0.1 + 0.65 * chance(own, 1, id + 99);
                green = 0.12 + 0.5 * chance(own, 2, id + 99);
                blue = 0.15 + 0.6 * chance(own, 3, id + 99);
              }
            }
            found = red >= 0.0;
          }
          if (t >= 0.0) {
            found = true;
            p = chance(like, j, id + 95);
            red = p < 0.1 ? 0.33 : p < 0.2 ? 0.025 : p < 0.31 ? 0.025 : p < 0.4 ? 0.66 : p < 0.5 ? 0.66 : p < 0.59 ? 0.04 : p < 0.68 ? 0.02 : p < 0.76 ? 0.62 : p < 0.84 ? 0.18 : p < 0.92 ? 0.74 : 0.14;
            green = p < 0.1 ? 0.035 : p < 0.2 ? 0.055 : p < 0.31 ? 0.15 : p < 0.4 ? 0.36 : p < 0.5 ? 0.58 : p < 0.59 ? 0.04 : p < 0.68 ? 0.26 : p < 0.76 ? 0.16 : p < 0.84 ? 0.03 : p < 0.92 ? 0.74 : 0.36;
            blue = p < 0.1 ? 0.035 : p < 0.2 ? 0.22 : p < 0.31 ? 0.08 : p < 0.4 ? 0.04 : p < 0.5 ? 0.4 : p < 0.59 ? 0.052 : p < 0.68 ? 0.28 : p < 0.76 ? 0.035 : p < 0.84 ? 0.2 : p < 0.92 ? 0.72 : 0.62;
            if (i > 0) { // not the spine: from above the paper between two covers, from the side the cover
              if (before >= high && t > 0.1 && t < 0.9) {
                k = 0.82 + 0.3 * s1 * (chance(cell(e * 1500.0), number, 72) - 0.5);
                red = 0.74 * k;
                green = 0.68 * k;
                blue = 0.52 * k;
              } else {
                red *= 0.6;
                green *= 0.6;
                blue *= 0.6;
              }
            } else {
              p = chance(like, j, id + 96); float g1 = f / len, bright = 0.0, ink = 0.0, ir = 0.84, ig = 0.58, ib = 0.2; k = 1.0;
              if (p > 0.84 && g1 > 0.17 && g1 < 0.83) {
                red = 0.72;
                green = 0.66;
                blue = 0.5;
                if (abs(abs(g1 - 0.5) - 0.315) * len < 0.0007) k = mix(1.0, 0.3, s1);
              } // a label
              else if (p > 0.62 && p < 0.84 && g1 < 0.17) {
                bright = chance(like, j, id + 89);
                red = 0.75 - 0.6 * bright;
                green = 0.2 + 0.4 * bright;
                blue = 0.12 + 0.55 * bright;
              } // a soft cover in two colours
              bright = red * 0.3 + green * 0.6 + blue * 0.1;
              if (bright > 0.27) {
                ir = 0.05;
                ig = 0.035;
                ib = 0.04;
              } else if (p > 0.45) {
                ir = 0.8;
                ig = 0.78;
                ib = 0.72;
              }
              if (p < 0.34) { // leather, with ridges and lines of gold
                hi = min(min(abs(g1 - 0.12), abs(g1 - 0.27)), min(abs(g1 - 0.73), abs(g1 - 0.88))) * len;
                if (hi < 0.0024) k = mix(1.0, hi < 0.0012 ? 1.9 : 0.55, s3);
                else if (abs(hi - 0.0042) < 0.0006) ink = s1;
              } else if (p < 0.62) {
                hi = abs(abs(g1 - 0.5) - 0.44) * len;
                if (hi < 0.0006 || abs(hi - 0.0022) < 0.0004) ink = s1;
                if (abs(g1 - 0.86) < 0.022 && abs(t - 0.5) < 0.27) ink = 0.8 * s1 * (fract(g1 * len * 420.0) < 0.6 ? 1.0 : 0.0);
              } // linen, with the name of whoever wrote it, too small to read
              else if (p < 0.84) {
                hi = hypot((g1 - 0.91) * len, (t - 0.5) * bw);
                if (like == number && hi < 0.0042 && (hi > 0.0031 || hi < 0.0015)) ink = s1;
              } // the mark of a house
              int word = cell(chance(like, j, id + 97) * ${TITLES.length}.0), letters = title(word, 0);
              lo = min(0.56 * bw, 0.5 * len / (0.9 * float(letters)));
              hi = (f - 0.5 * len) / (0.9 * lo) + 0.5 * float(letters);
              int at = cell(hi);
              per = ((t - 0.5) * bw / lo * 42.0 + 30.0) / 60.0;
              if (at >= 0 && at < letters && per > 0.02 && per < 0.98) ink = max(ink, clamp(0.25 * lo / size - 0.4, 0.0, 1.0) * glyph(title(word, at + 1), 0.5 + 0.79 * (fract(hi) - 0.5), per, size / lo));
              else if (like != number && abs(g1 - 0.88) * len < 0.006) ink = max(ink, clamp(0.0025 / size - 0.4, 0.0, 1.0) * glyph(number - like + 28, 0.5 + (t - 0.5) * bw / 0.0092, 0.5 - (g1 - 0.88) * len / 0.0118, size / 0.008)); // a set is numbered
              k *= 1.0 + 0.22 * s1 * (chance(cell(x * 1100.0), cell(y * 1100.0), 73) - 0.5);
              red = mix(red, ir, ink) * k;
              green = mix(green, ig, ink) * k;
              blue = mix(blue, ib, ink) * k;
              hi = 2.0 * t - 0.92;
              k = (0.7 + 0.42 * chance(like, j, id + 88)) * (t < 0.045 || t > 0.955 ? 0.3 : 0.42 + 0.68 * sqrt(max(0.0, 1.0 - 0.86 * hi * hi)));
              if (g1 * len < 0.0011) k *= 1.5;
              red *= k;
              green *= k;
              blue *= k;
            }
          }
          before = b;
        }
      }
      if (!found && !bare) { red = 0.13; green = 0.07; blue = 0.036; dim = 0.5; }
      if (!bare) dim *= 0.66 + 0.34 * clamp((${ROW} - v) / 0.07, 0.0, 1.0);
      red *= dim;
      green *= dim;
      blue *= dim; // the next board throws its shadow
    }
  }
`;

// glyph(c, u, v, size): how much ink the letter c has there, u from left to right and v from below. title(n, k): letter k of a title, and with k = 0 how many it has
const inWords = (text) => text.replace(/\b(?:float|int|bool) (?=\w+ = )/g, "let ");
export const title = (n, k) => titles[n * LONG + k];
export const shelvesWith = Function(
  "chance",
  "glyph",
  "title",
  `const { abs, min, max, floor, hypot, sqrt, sin } = Math, cell = floor, float = (v) => v, fract = (v) => v - floor(v), clamp = (v, a, b) => min(b, max(a, v)), mix = (a, b, t) => a + (b - a) * t;
  return (o, x, y, wide, bays, rows, bare, sx, sy, id, size) => { let red = -1, green = 0, blue = 0; ${inWords(shelf)} o.red = red; o.green = green; o.blue = blue; };`,
);

// a letter from the plate with all letters, smooth between its pixels. digit: the last one of a number
export function lettersOf(atlas) {
  const at = (c, i, j) =>
    atlas.pixels[min(atlas.high - 1, max(0, j)) * atlas.all + c * atlas.wide + min(atlas.wide - 1, max(0, i))];
  const glyph = (c, u, v) => {
    if (u < 0 || u > 1 || v < 0 || v > 1) return 0;
    const x = u * atlas.wide - 0.5,
      y = v * atlas.high - 0.5,
      i = floor(x),
      j = floor(y),
      a = x - i,
      b = y - j;
    return (
      ((at(c, i, j) * (1 - a) + at(c, i + 1, j) * a) * (1 - b) +
        (at(c, i, j + 1) * (1 - a) + at(c, i + 1, j + 1) * a) * b) /
      255
    );
  };
  return { glyph, digit: (n, u, v) => glyph(27 + (n % 10), u, v) };
}
