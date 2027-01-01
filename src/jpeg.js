// A small JPEG writer (baseline, every pixel with its own colour, for thin neon lines lose theirs otherwise). Takes 8 bit RGB.
const ZIG = [
  0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
  35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47,
  55, 62, 63,
];
const LUMA = [
  16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51,
  87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101,
  72, 92, 95, 98, 112, 100, 103, 99,
];
const CHROMA = [
  17,
  18,
  24,
  47,
  99,
  99,
  99,
  99,
  18,
  21,
  26,
  66,
  99,
  99,
  99,
  99,
  24,
  26,
  56,
  99,
  99,
  99,
  99,
  99,
  47,
  66,
  99,
  99,
  99,
  99,
  99,
  99,
  ...Array(32).fill(99),
];

// the shortest codes for what really occurs (Annex K.2 of the standard): a second pass over the numbers, a tenth less in the file
function huffman(freq) {
  const f = Float64Array.from([...freq, 1]),
    size = new Uint8Array(257),
    next = new Int16Array(257).fill(-1); // the extra one keeps the code of all ones free
  for (;;) {
    let a = -1,
      b = -1;
    for (let i = 0; i <= 256; i++) if (f[i] && (a < 0 || f[i] <= f[a])) a = i;
    for (let i = 0; i <= 256; i++) if (f[i] && i !== a && (b < 0 || f[i] <= f[b])) b = i;
    if (b < 0) break;
    f[a] += f[b];
    f[b] = 0;
    for (size[a]++; next[a] >= 0;) {
      a = next[a];
      size[a]++;
    }
    next[a] = b;
    for (size[b]++; next[b] >= 0;) {
      b = next[b];
      size[b]++;
    }
  }
  const bits = new Int32Array(64);
  for (const s of size) if (s) bits[s]++;
  for (let i = 63; i > 16; i--)
    while (bits[i] > 0) {
      let j = i - 2;
      while (!bits[j]) j--;
      bits[i] -= 2;
      bits[i - 1]++;
      bits[j + 1] += 2;
      bits[j]--;
    }
  let top = 16;
  while (!bits[top]) top--;
  bits[top]--;
  const values = [];
  for (let s = 1; s < 64; s++) for (let i = 0; i < 256; i++) if (size[i] === s) values.push(i);
  const code = new Uint16Array(256),
    long = new Uint8Array(256);
  let c = 0,
    k = 0;
  for (let s = 1; s <= 16; s++) {
    for (let i = 0; i < bits[s]; i++) {
      code[values[k]] = c++;
      long[values[k++]] = s;
    }
    c <<= 1;
  }
  return { bits: [...bits.slice(1, 17)], values, code, long };
}

export function jpegOf(rgb, wide, high, quality = 88) {
  const scale = quality < 50 ? 5000 / quality : 200 - quality * 2,
    tables = [LUMA, CHROMA].map((t) => t.map((v) => Math.max(1, Math.min(255, Math.floor((v * scale + 50) / 100)))));
  const cosine = new Float64Array(64);
  for (let u = 0; u < 8; u++)
    for (let x = 0; x < 8; x++)
      cosine[u * 8 + x] = Math.cos(((2 * x + 1) * u * Math.PI) / 16) * (u ? 0.5 : Math.SQRT1_2 / 2);
  const bw = Math.ceil(wide / 8),
    bh = Math.ceil(high / 8),
    all = new Int16Array(bw * bh * 3 * 64),
    block = [0, 1, 2].map(() => new Float64Array(64)),
    half = new Float64Array(64);
  let at = 0;
  for (let by = 0; by < bh; by++)
    for (let bx = 0; bx < bw; bx++) {
      for (let y = 0; y < 8; y++)
        for (let x = 0; x < 8; x++) {
          const p = (Math.min(high - 1, by * 8 + y) * wide + Math.min(wide - 1, bx * 8 + x)) * 3,
            r = rgb[p],
            g = rgb[p + 1],
            b = rgb[p + 2],
            i = y * 8 + x;
          block[0][i] = 0.299 * r + 0.587 * g + 0.114 * b - 128;
          block[1][i] = -0.168736 * r - 0.331264 * g + 0.5 * b;
          block[2][i] = 0.5 * r - 0.418688 * g - 0.081312 * b;
        }
      for (let c = 0; c < 3; c++, at += 64) {
        const s = block[c],
          q = tables[c ? 1 : 0];
        for (let y = 0; y < 8; y++)
          for (let u = 0; u < 8; u++) {
            let v = 0;
            for (let x = 0; x < 8; x++) v += s[y * 8 + x] * cosine[u * 8 + x];
            half[y * 8 + u] = v;
          }
        for (let z = 0; z < 64; z++) {
          const i = ZIG[z],
            u = i & 7,
            w = i >> 3;
          let v = 0;
          for (let y = 0; y < 8; y++) v += half[y * 8 + u] * cosine[w * 8 + y];
          all[at + z] = Math.round(v / q[i]);
        }
      }
    }
  const bitsOf = (v) => 32 - Math.clz32(v < 0 ? -v : v),
    before = [0, 0, 0];
  const walk = (dc, ac) => {
    before.fill(0);
    for (let b = 0, o = 0; o < all.length; b = (b + 1) % 3, o += 64) {
      const t = b ? 1 : 0,
        d = all[o] - before[b];
      before[b] = all[o];
      dc(t, bitsOf(d), d);
      let run = 0;
      for (let z = 1; z < 64; z++) {
        const v = all[o + z];
        if (!v) {
          run++;
          continue;
        }
        for (; run > 15; run -= 16) ac(t, 0xf0, 0, 0);
        const n = bitsOf(v);
        ac(t, (run << 4) | n, n, v);
        run = 0;
      }
      if (run) ac(t, 0, 0, 0);
    }
  };
  const many = [0, 1, 2, 3].map(() => new Float64Array(256));
  walk(
    (t, n) => many[t][n]++,
    (t, s) => many[2 + t][s]++,
  );
  const codes = many.map(huffman);
  let out = Buffer.allocUnsafe(Math.max(65536, all.length >> 2)),
    n = 0,
    hold = 0,
    held = 0;
  const byte = (v) => {
      if (n + 2 > out.length) out = Buffer.concat([out, Buffer.allocUnsafe(out.length)]);
      out[n++] = v;
    },
    word = (v) => {
      byte(v >> 8);
      byte(v & 255);
    },
    push = (v, long) => {
      for (let i = long; i > 0;) {
        const take = Math.min(i, 8 - held);
        hold = (hold << take) | ((v >> (i - take)) & ((1 << take) - 1));
        held += take;
        i -= take;
        if (held === 8) {
          byte(hold);
          if (hold === 255) byte(0);
          hold = 0;
          held = 0;
        }
      }
    };
  const mark = (kind, data) => {
    byte(255);
    byte(kind);
    word(data.length + 2);
    data.forEach(byte);
  };
  byte(255);
  byte(0xd8);
  mark(0xe0, [74, 70, 73, 70, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0]);
  tables.forEach((t, i) => mark(0xdb, [i, ...ZIG.map((z) => t[z])]));
  mark(0xc0, [8, high >> 8, high & 255, wide >> 8, wide & 255, 3, 1, 0x11, 0, 2, 0x11, 1, 3, 0x11, 1]);
  codes.forEach((h, i) => mark(0xc4, [((i >> 1) << 4) | (i & 1), ...h.bits, ...h.values]));
  mark(0xda, [3, 1, 0, 2, 0x11, 3, 0x11, 0, 63, 0]);
  const rest = (v, long) => {
    if (long) push((v < 0 ? v - 1 : v) & ((1 << long) - 1), long);
  };
  walk(
    (t, long, v) => {
      push(codes[t].code[long], codes[t].long[long]);
      rest(v, long);
    },
    (t, s, long, v) => {
      push(codes[2 + t].code[s], codes[2 + t].long[s]);
      rest(v, long);
    },
  );
  if (held) push((1 << (8 - held)) - 1, 8 - held);
  byte(255);
  byte(0xd9);
  return out.subarray(0, n);
}
