// A smaller copy of a picture: every new pixel is the mean of the area it covers.
export function smaller({ rgb, wide, high }, to) {
  if (to >= wide) return { rgb, wide, high };
  const tall = Math.round((high * to) / wide),
    weights = (from, into) =>
      Array.from({ length: into }, (_, i) => {
        const a = (i * from) / into,
          b = ((i + 1) * from) / into,
          list = [];
        for (let k = Math.floor(a); k < Math.min(from, Math.ceil(b)); k++)
          list.push([k, (Math.min(b, k + 1) - Math.max(a, k)) / (b - a)]);
        return list;
      });
  const across = weights(wide, to),
    down = weights(high, tall),
    half = new Float32Array(to * high * 3),
    out = new Uint8Array(to * tall * 3);
  for (let y = 0; y < high; y++)
    for (let x = 0; x < to; x++)
      for (const [k, w] of across[x])
        for (let c = 0; c < 3; c++) half[(y * to + x) * 3 + c] += rgb[(y * wide + k) * 3 + c] * w;
  for (let y = 0; y < tall; y++)
    for (let x = 0; x < to; x++)
      for (let c = 0; c < 3; c++) {
        let v = 0;
        for (const [k, w] of down[y]) v += half[(k * to + x) * 3 + c] * w;
        out[(y * to + x) * 3 + c] = v + 0.5;
      }
  return { rgb: out, wide: to, high: tall };
}
