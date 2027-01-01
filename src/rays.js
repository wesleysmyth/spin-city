// What does a ray meet first? All prisms of the scene lie in a tree of boxes, so that a ray has to try only a few of them.
const { abs, min, max, floor, sqrt, cos, sin, PI, SQRT2, hypot } = Math,
  FAR = 1e9;
export const TOP = 100,
  FOOT = 101; // the faces that lie flat; the others are counted around, from the one that looks along the ring

// The prisms as columns of numbers, and the tree over them: once for all threads
export function columnsOf(boxes) {
  const N = boxes.length,
    shared = typeof SharedArrayBuffer === "undefined" ? ArrayBuffer : SharedArrayBuffer,
    of = (Kind, list) => {
      const c = new Kind(new shared(max(1, list.length) * Kind.BYTES_PER_ELEMENT));
      c.set(list);
      return c;
    };
  const column = (key) =>
      of(
        Float64Array,
        boxes.map((b) => b[key]),
      ),
    whole = (key) =>
      of(
        Int32Array,
        boxes.map((b) => b[key] ?? 0),
      );
  const X = column("x"),
    Y = column("y"),
    Z = column("z"),
    HX = column("hx"),
    HY = column("hy"),
    HZ = column("hz"),
    CA = column("ca"),
    SA = column("sa"),
    CUT = column("cut"),
    TAPER = column("taper"),
    POWER = column("power"),
    SIDES = whole("sides"),
    KINDS = whole("kind"),
    LEVEL = whole("level"),
    ROWS = whole("rows"),
    DAY = whole("day"),
    SIGN = whole("first"),
    HUE = of(
      Float64Array,
      boxes.flatMap((b) => b.hue),
    );
  // for every face of a tower how many windows stand side by side, and where in the long list they begin
  const many = [],
    starts = [],
    FACES = of(
      Int32Array,
      boxes.map((b) => {
        const at = many.length;
        let sum = b.first;
        for (const c of b.cols) {
          many.push(c);
          starts.push(sum);
          sum += c * b.rows;
        }
        return at;
      }),
    ),
    COLS = of(Int32Array, many),
    FIRST = of(Int32Array, starts);
  const wide = (b) => max(1, 1 - b.taper),
    EX = boxes.map((b) => (abs(b.sa) * b.hx + abs(b.ca) * b.hy) * wide(b)),
    EY = boxes.map((b) => (abs(b.ca) * b.hx + abs(b.sa) * b.hy) * wide(b)),
    EZ = HZ;

  // the tree: each knot has the room its branches need, the first branch follows right after it. A knot is divided where a ray
  // will have the least to do: the chance to meet a branch grows with its surface, the work in it with the number of prisms
  const order = Int32Array.from({ length: N }, (_, i) => i),
    other = new Int32Array(N),
    rooms = [],
    second = [],
    count = [],
    axis = [],
    BINS = 14,
    E = [EX, EY, EZ],
    C = [X, Y, Z];
  const surface = (b, o) => {
      const x = b[o + 3] - b[o],
        y = b[o + 4] - b[o + 1],
        z = b[o + 5] - b[o + 2];
      return x < 0 ? 0 : x * y + y * z + z * x;
    },
    empty = [FAR, FAR, FAR, -FAR, -FAR, -FAR],
    bins = new Float64Array(BINS * 6),
    inside = new Int32Array(BINS),
    cost = new Float64Array(BINS),
    all = new Float64Array(6);
  const grow = (from, to, deep) => {
    const at = second.length,
      room = empty.slice(),
      mid = empty.slice();
    for (let i = from; i < to; i++) {
      const b = order[i];
      for (let k = 0; k < 3; k++) {
        const c = C[k][b],
          e = E[k][b];
        if (c - e < room[k]) room[k] = c - e;
        if (c + e > room[k + 3]) room[k + 3] = c + e;
        if (c < mid[k]) mid[k] = c;
        if (c > mid[k + 3]) mid[k + 3] = c;
      }
    }
    rooms.push(...room);
    second.push(0);
    count.push(0);
    axis.push(0);
    if (to - from <= 2) {
      second[at] = from;
      count[at] = to - from;
      return at;
    }
    let best = Infinity,
      by = -1,
      cut = 0;
    for (let k = 0; k < 3 && deep < 56; k++) {
      const low = mid[k],
        wide = mid[k + 3] - low;
      if (wide < 1e-9) continue;
      const scale = (BINS * 0.999999) / wide;
      inside.fill(0);
      for (let n = 0; n < BINS; n++) bins.set(empty, n * 6);
      for (let i = from; i < to; i++) {
        const b = order[i],
          n = floor((C[k][b] - low) * scale),
          o = n * 6;
        inside[n]++;
        for (let q = 0; q < 3; q++) {
          const c = C[q][b],
            e = E[q][b];
          if (c - e < bins[o + q]) bins[o + q] = c - e;
          if (c + e > bins[o + q + 3]) bins[o + q + 3] = c + e;
        }
      }
      const join = (o) => {
        for (let q = 0; q < 3; q++) {
          if (bins[o + q] < all[q]) all[q] = bins[o + q];
          if (bins[o + q + 3] > all[q + 3]) all[q + 3] = bins[o + q + 3];
        }
      };
      all.set(empty);
      for (let n = 0, sum = 0; n < BINS - 1; n++) {
        join(n * 6);
        sum += inside[n];
        cost[n] = sum ? surface(all, 0) * sum : Infinity;
      }
      all.set(empty);
      for (let n = BINS - 1, sum = 0; n > 0; n--) {
        join(n * 6);
        sum += inside[n];
        const c = sum ? cost[n - 1] + surface(all, 0) * sum : Infinity;
        if (c < best) {
          best = c;
          by = k;
          cut = n;
        }
      }
    }
    let half = from;
    if (by >= 0) {
      const low = mid[by],
        scale = (BINS * 0.999999) / (mid[by + 3] - low);
      let up = 0;
      for (let i = from; i < to; i++) {
        const b = order[i];
        if (floor((C[by][b] - low) * scale) < cut) order[half++] = b;
        else other[up++] = b;
      }
      for (let i = 0; i < up; i++) order[half + i] = other[i];
    } else {
      by = 0;
      half = (from + to) >> 1;
    } // all in one place, or too deep
    axis[at] = by;
    grow(from, half, deep + 1);
    second[at] = grow(half, to, deep + 1);
    return at;
  };
  if (N) grow(0, N, 0);
  return {
    N,
    X,
    Y,
    Z,
    HX,
    HY,
    HZ,
    CA,
    SA,
    CUT,
    TAPER,
    POWER,
    SIDES,
    KINDS,
    LEVEL,
    ROWS,
    DAY,
    SIGN,
    HUE,
    FACES,
    COLS,
    FIRST,
    ORDER: of(Int32Array, order),
    B: of(Float64Array, rooms),
    NEXT: of(Int32Array, second),
    MANY: of(Int32Array, count),
    BY: of(Int32Array, axis),
  };
}

export function raysThrough({ N, X, Y, Z, HX, HY, HZ, CA, SA, CUT, TAPER, SIDES, ORDER: order, B, NEXT, MANY, BY }) {
  const IX = HX.map((v) => 1 / v),
    IY = HY.map((v) => 1 / v),
    IZ = HZ.map((v) => 1 / v),
    stack = new Int32Array(128);
  const hit = { t: FAR, who: -1, face: 0 };
  let near = 0,
    away = 0,
    face = 0; // where a ray enters and leaves one prism
  const plane = (a, b, f) => {
    const t = -a / (b || 1e-12);
    if (b < 0) {
      if (t > near) {
        near = t;
        face = f;
      }
    } else if (t < away) away = t;
  };
  function corners(q, lx, ly, lz, ux, uy, uz) {
    // four or eight sides, leaning inwards
    const n = SIDES[q],
      lean = TAPER[q] / 2,
      step = n === 4 ? 2 : 1;
    for (let k = 0; k < 8; k += step) {
      const odd = k & 1,
        d = odd ? CUT[q] : 1,
        c = odd ? SQRT2 / 2 : 1,
        nx = k === 0 || k === 1 || k === 7 ? c : k >= 3 && k <= 5 ? -c : 0,
        ny = k >= 1 && k <= 3 ? c : k >= 5 ? -c : 0;
      plane(nx * lx + ny * ly + d * lean * lz - d * (1 - lean), nx * ux + ny * uy + d * lean * uz, k / step);
      if (near > away) return;
    }
  }
  function round(q, lx, ly, lz, ux, uy, uz) {
    const lean = TAPER[q] / 2,
      e = 1 - lean - lean * lz,
      g = -lean * uz,
      a = ux * ux + uy * uy - g * g,
      b = lx * ux + ly * uy - e * g,
      c = lx * lx + ly * ly - e * e,
      d = b * b - a * c;
    if (a > 1e-12) {
      if (d <= 0) {
        away = -1;
        return;
      }
      const r = sqrt(d),
        t0 = (-b - r) / a,
        t1 = (-b + r) / a;
      if (t0 > near) {
        near = t0;
        face = 0;
      }
      if (t1 < away) away = t1;
    } else if (d > 0) {
      // steeper than the wall itself
      const r = sqrt(d),
        t0 = (-b - r) / (a || -1e-12),
        t1 = (-b + r) / (a || -1e-12),
        t = e + g * t0 > 0 ? t0 : t1;
      if (g > 0) {
        if (t > near) {
          near = t;
          face = 0;
        }
      } else if (t < away) away = t;
    } else if (c > 0) away = -1;
  }

  // the first thing nearer than `most`; with `any` it is enough that there is one
  function meet(ox, oy, oz, dx, dy, dz, most, any) {
    let best = most,
      who = -1,
      side = 0,
      top = 0;
    const ix = 1 / (dx || 1e-12),
      iy = 1 / (dy || 1e-12),
      iz = 1 / (dz || 1e-12);
    if (N) stack[top++] = 0;
    while (top) {
      const n = stack[--top],
        o = n * 6;
      let a = (B[o] - ox) * ix,
        b = (B[o + 3] - ox) * ix,
        t0 = a < b ? a : b,
        t1 = a < b ? b : a;
      a = (B[o + 1] - oy) * iy;
      b = (B[o + 4] - oy) * iy;
      if (a > b) {
        const s = a;
        a = b;
        b = s;
      }
      if (a > t0) t0 = a;
      if (b < t1) t1 = b;
      a = (B[o + 2] - oz) * iz;
      b = (B[o + 5] - oz) * iz;
      if (a > b) {
        const s = a;
        a = b;
        b = s;
      }
      if (a > t0) t0 = a;
      if (b < t1) t1 = b;
      if (t0 > t1 || t1 < 0 || t0 > best) continue;
      if (!MANY[n]) {
        const back = (BY[n] === 0 ? dx : BY[n] === 1 ? dy : dz) < 0;
        stack[top++] = back ? n + 1 : NEXT[n];
        stack[top++] = back ? NEXT[n] : n + 1;
        continue;
      }
      for (let i = NEXT[n], end = i + MANY[n]; i < end; i++) {
        const q = order[i],
          px = ox - X[q],
          py = oy - Y[q],
          ca = CA[q],
          sa = SA[q];
        const lz = (oz - Z[q]) * IZ[q],
          uz = dz * IZ[q],
          kz = 1 / (uz || 1e-12),
          az = abs(kz);
        near = -lz * kz - az;
        away = -lz * kz + az;
        face = uz > 0 ? FOOT : TOP;
        if (near >= best || away < 0) continue;
        const lx = (py * ca - px * sa) * IX[q],
          ly = (px * ca + py * sa) * IY[q],
          ux = (dy * ca - dx * sa) * IX[q],
          uy = (dx * ca + dy * sa) * IY[q];
        if (SIDES[q] === 4 && TAPER[q] === 0) {
          const kx = 1 / (ux || 1e-12),
            ky = 1 / (uy || 1e-12),
            ax = abs(kx),
            ay = abs(ky);
          let n0 = -lx * kx - ax;
          if (n0 > near) {
            near = n0;
            face = ux > 0 ? 2 : 0;
          }
          n0 = -ly * ky - ay;
          if (n0 > near) {
            near = n0;
            face = uy > 0 ? 3 : 1;
          }
          away = min(away, -lx * kx + ax, -ly * ky + ay);
        } else if (SIDES[q]) corners(q, lx, ly, lz, ux, uy, uz);
        else round(q, lx, ly, lz, ux, uy, uz);
        if (near > away || near <= 1e-3 || near >= best) continue;
        best = near;
        who = q;
        side = face;
        if (any) {
          hit.t = best;
          hit.who = who;
          hit.face = side;
          return true;
        }
      }
    }
    hit.t = best;
    hit.who = who;
    hit.face = side;
    return who >= 0;
  }

  // the place in the unit prism and the way its surface looks there
  const spot = { u: 0, v: 0, w: 0, nx: 0, ny: 0, nz: 1 };
  function place(x, y, z, q, f) {
    // u: -1 to 1 along the face (around, for a round one), v: -1 to 1 upwards, w: how wide it is here compared to the foot
    const ca = CA[q],
      sa = SA[q],
      px = x - X[q],
      py = y - Y[q],
      lx = (py * ca - px * sa) * IX[q],
      ly = (px * ca + py * sa) * IY[q],
      lz = (z - Z[q]) * IZ[q],
      lean = TAPER[q] / 2;
    spot.v = lz;
    spot.w = 1 - lean - lean * lz;
    if (f >= TOP) {
      spot.nx = spot.ny = 0;
      spot.nz = f === TOP ? 1 : -1;
      spot.u = lx;
      spot.v = ly;
      return spot;
    }
    let ax,
      ay,
      out = 1;
    if (!SIDES[q]) {
      const l = hypot(lx, ly) || 1;
      ax = lx / l;
      ay = ly / l;
      out = 1;
      spot.u = Math.atan2(ly, lx) / PI;
    } else {
      const a = (f / SIDES[q]) * 2 * PI,
        odd = SIDES[q] === 8 && f & 1,
        half = SIDES[q] === 4 ? 1 : odd ? SQRT2 - CUT[q] : CUT[q] * SQRT2 - 1;
      ax = cos(a);
      ay = sin(a);
      out = odd ? CUT[q] : 1;
      spot.u = (-ay * lx + ax * ly) / (half * spot.w);
    }
    const gx = ax * IX[q],
      gy = ay * IY[q],
      gz = out * lean * IZ[q],
      l = 1 / hypot(gx, gy, gz);
    spot.nx = (-sa * gx + ca * gy) * l;
    spot.ny = (ca * gx + sa * gy) * l;
    spot.nz = gz * l;
    return spot;
  }
  return { meet, hit, place };
}
