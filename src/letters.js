// Letters made of strokes, on a field 4 wide and 6 high. "x,y x,y x,y / x,y x,y": lines that go from point to point
const FORMS = {
  A: "0,0 2,6 4,0/.8,2 3.2,2",
  B: "0,0 0,6 3,6 3.9,4.6 3,3.2 0,3.2/3,3.2 4,1.6 3,0 0,0",
  C: "4,5 3,6 1,6 0,5 0,1 1,0 3,0 4,1",
  D: "0,0 0,6 2.5,6 4,4.4 4,1.6 2.5,0 0,0",
  E: "4,6 0,6 0,0 4,0/0,3 3,3",
  F: "4,6 0,6 0,0/0,3 3,3",
  G: "4,5 3,6 1,6 0,5 0,1 1,0 4,0 4,2.8 2.4,2.8",
  H: "0,0 0,6/4,0 4,6/0,3 4,3",
  I: "0,0 0,6",
  J: "3,6 3,1 2,0 1,0 0,1",
  K: "0,0 0,6/4,6 0,2.4/1.5,3.7 4,0",
  L: "0,6 0,0 3.6,0",
  M: "0,0 0,6 2.5,2 5,6 5,0",
  N: "0,0 0,6 4,0 4,6",
  O: "1,0 0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0",
  P: "0,0 0,6 3,6 4,4.4 3,2.8 0,2.8",
  Q: "1,0 0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0/2.4,1.8 4.4,-.6",
  R: "0,0 0,6 3,6 4,4.5 3,3 0,3/1.8,3 4,0",
  S: "4,5 3,6 1,6 0,4.6 1,3.2 3,2.8 4,1.4 3,0 1,0 0,1",
  T: "0,6 4,6/2,6 2,0",
  U: "0,6 0,1 1,0 3,0 4,1 4,6",
  V: "0,6 2,0 4,6",
  W: "0,6 1.2,0 2.6,4.4 4,0 5.2,6",
  X: "0,0 4,6/0,6 4,0",
  Y: "0,6 2,3 4,6/2,3 2,0",
  Z: "0,6 4,6 0,0 4,0",
  0: "1,0 0,1 0,5 1,6 2.6,6 3.6,5 3.6,1 2.6,0 1,0",
  1: "0,4.8 1.3,6 1.3,0",
  2: "0,5 1,6 3,6 4,5 4,4 0,0 4,0",
  3: "0,6 4,6 2,3.5 3.2,3.3 4,2 3,0 1,0 0,1",
  4: "3,0 3,6 0,1.8 4,1.8",
  5: "4,6 .3,6 0,3.3 3,3.5 4,2 3,0 1,0 0,1",
  6: "3.6,6 1.4,5.4 0,3 0,1 1,0 3,0 4,1 4,2.4 3,3.4 0,3",
  7: "0,6 4,6 1.4,0",
  8: "1,3.2 .2,4.6 1,6 3,6 3.8,4.6 3,3.2 1,3.2 0,1.6 1,0 3,0 4,1.6 3,3.2",
  9: ".4,0 2.6,.6 4,3 4,5 3,6 1,6 0,5 0,3.6 1,2.6 4,3",
  "-": ".4,2.8 2.8,2.8",
  ".": "0,0 0,.9",
  _: "0,-.4 4,-.4",
  "·": "0,2.6 0,3.6",
  "+": ".2,3 3,3/1.6,1.6 1.6,4.4",
  ",": ".6,.8 0,-.9",
  "'": "0,6 0,4.4",
  "/": "0,-.4 2.6,6",
  "…": "0,0 0,.9/1.8,0 1.8,.9/3.6,0 3.6,.9",
  "&": "4,0 .6,4.6 1.6,6 2.8,4.8 0,1.4 1,0 2.4,0 4,2",
};
// for small writing: the same with square corners, which takes a third less
const SMALL = {
  B: "0,0 0,6 3.4,6 3.4,3/0,3 4,3 4,0 0,0",
  C: "4,6 0,6 0,0 4,0",
  D: "0,0 0,6 2.8,6 4,4 4,2 2.8,0 0,0",
  G: "4,6 0,6 0,0 4,0 4,2.8 2.2,2.8",
  J: "3.4,6 3.4,0 0,0 0,1.6",
  O: "0,0 0,6 4,6 4,0 0,0",
  P: "0,0 0,6 4,6 4,2.8 0,2.8",
  Q: "0,0 0,6 4,6 4,0 0,0/2.4,1.8 4.6,-.8",
  R: "0,0 0,6 4,6 4,3 0,3/1.8,3 4,0",
  S: "4,6 0,6 0,3.2 4,2.8 4,0 0,0",
  U: "0,6 0,0 4,0 4,6",
  0: "0,0 0,6 3.6,6 3.6,0 0,0",
  2: "0,6 4,6 4,3.4 0,2.6 0,0 4,0",
  3: "0,6 4,6 4,0 0,0/1.2,3.1 4,3.1",
  5: "4,6 0,6 0,3.3 4,3.3 4,0 0,0",
  6: "4,6 0,6 0,0 4,0 4,3.1 0,3.1",
  8: "0,0 0,6 4,6 4,0 0,0/0,3.1 4,3.1",
  9: "4,2.9 0,2.9 0,6 4,6 4,0 0,0",
};
const read = (forms) =>
    new Map(
      Object.entries(forms).map(([mark, how]) => {
        const strokes = how.split("/").map((s) => s.split(" ").map((p) => p.split(",").map(Number)));
        return [mark, { strokes, wide: Math.max(...strokes.flat().map((p) => p[0])) }];
      }),
    ),
  KNOWN = read(FORMS),
  LITTLE = read({ ...FORMS, ...SMALL });
const GAP = 1.9,
  BLANK = 3.2,
  of = (mark, small) => (small ? LITTLE : KNOWN).get(mark) ?? KNOWN.get(mark.normalize("NFD")[0]);
export const plain = (text) =>
  Array.from(text.toUpperCase())
    .filter((m) => m === " " || of(m))
    .join("");
export const widthOf = (text, high) =>
  (Array.from(plain(text)).reduce((w, m) => w + (m === " " ? BLANK : of(m).wide + GAP), -GAP) * high) / 6;
// quads [[x, y] x 4] of the text, its left end at 0,0, the capitals `high`, the strokes `thick`
export function strokes(text, high, thick, small = false) {
  const k = high / 6,
    out = [];
  let x = 0;
  for (const mark of plain(text)) {
    if (mark === " ") {
      x += BLANK * k;
      continue;
    }
    const { strokes: lines } = of(mark, small),
      { wide } = of(mark);
    for (const line of lines)
      for (let i = 0; i + 1 < line.length; i++) {
        const a = [x + line[i][0] * k, line[i][1] * k],
          b = [x + line[i + 1][0] * k, line[i + 1][1] * k],
          l = Math.hypot(b[0] - a[0], b[1] - a[1]),
          dx = (((b[0] - a[0]) / l) * thick) / 2,
          dy = (((b[1] - a[1]) / l) * thick) / 2;
        out.push([
          [a[0] - dx + dy, a[1] - dy - dx],
          [b[0] + dx + dy, b[1] + dy - dx],
          [b[0] + dx - dy, b[1] + dy + dx],
          [a[0] - dx - dy, a[1] - dy + dx],
        ]);
      }
    x += (wide + GAP) * k;
  }
  return out;
}
// one stroke as ink with round ends: where it lies, and how much of the pixel at x, y it covers
export function inkOf([p, q, r, s]) {
  const half = Math.hypot(p[0] - s[0], p[1] - s[1]) / 2,
    l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1,
    ux = (q[0] - p[0]) / l,
    uy = (q[1] - p[1]) / l,
    long = Math.max(0, l - 2 * half),
    ax = (p[0] + s[0]) / 2 + ux * half,
    ay = (p[1] + s[1]) / 2 + uy * half,
    xs = [p[0], q[0], r[0], s[0]],
    ys = [p[1], q[1], r[1], s[1]];
  return {
    x0: Math.floor(Math.min(...xs)),
    x1: Math.ceil(Math.max(...xs)),
    y0: Math.floor(Math.min(...ys)),
    y1: Math.ceil(Math.max(...ys)),
    cover(x, y) {
      const dx = x + 0.5 - ax,
        dy = y + 0.5 - ay,
        t = Math.max(0, Math.min(long, dx * ux + dy * uy));
      return Math.max(0, Math.min(1, half + 0.5 - Math.hypot(dx - ux * t, dy - uy * t)));
    },
  };
}
