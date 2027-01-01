// The outside of a storey, seen from near: frames with their screws, panels, pipes, vents, and the light that falls out of a room onto the edge of its window.
// It is measured in heights of a storey (about 3.2 m). x runs across from one seam to the next, y upwards; the glass is from 0.1 to 0.9 of the width and from 0.14 to 0.88 of the height.
// Written down once for both: it is the language of graphics cards, and as it only has numbers in it, JavaScript can read it after a word or two are changed.
//   wide: of this part of the wall. id: of the window. shaft: a number that all windows above each other share. column, storey: which one on this face. lit: how much light falls out. size: of a pixel, so that nothing smaller than one is drawn
//   it gives back: base, how light the material is; spill, how much of the light of the room lies on it; amber, how much of that paint
export const facade = `
  float gx = max(0.1 * wide - x, x - 0.9 * wide), gy = max(0.14 - y, y - 0.88), d = max(gx, gy), far = hypot(max(gx, 0.0), max(gy, 0.0)), side = min(x, wide - x), pick = chance(id, 3, 64), other = chance(id, 4, 64), strip = 0.1 * wide - 0.028;
  bool left = x < wide * 0.5, pipe = strip > 0.108 && !left && chance(shaft, 5, 66) < 0.3;
  float s3 = clamp(0.003 / size - 0.4, 0.0, 1.0), s8 = clamp(0.008 / size - 0.5, 0.0, 1.0), s20 = clamp(0.02 / size - 0.6, 0.0, 1.0), k = 0.05 * (0.82 + 0.36 * chance(id, 1, 61)), t = 0.0, u = 0.0, v = 0.0;
  k *= 1.0 + 0.1 * s3 * (chance(cell(x * 420.0), cell(y * 7.0), id) - 0.5);
  if (y < 0.14) {
    u = fract(x / 0.123 + 0.5) - 0.5;
    k *= 1.0 - 0.45 * s8 * max(0.0, 1.0 - abs(u) * 30.0) * clamp((y - 0.02) / 0.09, 0.0, 1.0);
  } // where water runs down from the screws of the sill
  if (d < 0.028) { // the frame, with its seal, its screws and its shadow
    if (d < 0.005) k = mix(0.05, 0.006, s3); else if (d < 0.024) {
      k = gy > gx ? (y < 0.14 ? 0.3 : 0.1) : 0.16;
      if (d > 0.02) k *= mix(1.0, y < 0.14 ? 0.5 : 1.7, s3);
      if (gx > 0.0 && gy > 0.0 && abs(gx - gy) < 0.0014) k *= mix(1.0, 0.25, s3);
      u = gx > gy ? y : x;
      t = hypot((fract(u / 0.123) - 0.5) * 0.123, d - 0.0125);
      if (t < 0.0052) k = mix(k, t > 0.0042 ? 0.03 : abs((fract(u / 0.123) - 0.5) * 0.123 + d - 0.0125) < 0.0009 ? 0.02 : 0.42, s8);
    } else k = mix(0.05, 0.008, s3);
  } else if (y < 0.05) { // the joint between two storeys
    t = fract(x / 0.108);
    k = y > 0.044 ? 0.006 : y > 0.014 && y < 0.038 && t < 0.3 ? mix(0.02, hypot((t - 0.15) * 0.108, y - 0.026) < 0.005 ? 0.2 : 0.06, s8) : 0.014;
  } else {
    if (side < 0.0035) k = mix(0.04, 0.006, s3); else if (side < 0.0065 || y < 0.0535) k *= mix(1.0, 2.2, s3);
    else {
      t = hypot((fract(y / 0.094) - 0.5) * 0.094, side - 0.0175);
      if (t < 0.0072) k = mix(k, t > 0.0052 ? 0.015 : 0.1 + 24.0 * (y - 0.094 * (floor(y / 0.094) + 0.5) + 0.0052), s8);
    }
    if (y > 0.908) { // above the window: a groove, and the number of the room on a small plate
      if (abs(y - 0.984) < 0.0025) k = mix(k, 0.008, s3); u = (x - 0.5 * wide) / 0.021 + 2.5; v = (y - 0.931) / 0.034;
      if (u > -0.45 && u < 5.45 && v > -0.28 && v < 1.28) {
        k = mix(k, u < -0.33 || u > 5.33 || v < -0.2 || v > 1.2 ? 0.16 : 0.018, s8);
        if (u > 0.0 && u < 5.0 && v > 0.0 && v < 1.0 && cell(u) != 2) k = mix(k, 0.62, s8 * digit(cell(u) == 0 ? storey / 10 : cell(u) == 1 ? storey : cell(u) == 3 ? column / 10 : column, fract(u), v, size / 0.034));
      }
    } else if (y < 0.112) { // below it: a vent, now and then
      u = abs(x - 0.5 * wide) - 0.21;
      v = abs(y - 0.082) - 0.019;
      if (other < 0.55 && u < 0.0 && v < 0.0) k = u > -0.005 || v > -0.004 ? mix(k, 0.15, s8) : fract(x / 0.0125) < 0.55 ? mix(0.03, 0.006, s8) : 0.11;
      else if (other > 0.8 && u < -0.06 && v < -0.006) {
        amber = (fract((x + y) / 0.05) < 0.5 ? 1.0 : 0.05) * s20 * (0.7 + 0.3 * chance(cell(x * 90.0), cell(y * 90.0), 65));
        k = 0.03;
      }
    } else if (strip > 0.125 && left && pick < 0.3) { // on one side: a box with fuses
      u = abs(x - 0.083) - 0.037;
      v = abs(y - 0.36) - 0.066;
      if (u < 0.0 && v < 0.0) {
        k = max(u, v) > -0.0035 ? mix(k, 0.01, s3) : 0.11 + 0.1 * clamp((y - 0.418) / 0.004, 0.0, 1.0);
        t = hypot(x - 0.109, y - 0.36);
        if (t < 0.0055) k = t < 0.003 ? 0.01 : 0.3;
        v = y - 0.366;
        u = abs(x - 0.08) * 1.8 + v;
        if (v > 0.0 && u < 0.036) amber = v > 0.004 && u < 0.029 && !(abs(x - 0.08) < 0.0022 && v > 0.006 && v < 0.021) ? s8 : 0.1;
      }
      else if (u < 0.006 && v < 0.01 && y < 0.36) k *= 0.45;
    } else if (strip > 0.125 && left && pick < 0.52) { // or slits for the air
      u = abs(x - 0.083) - 0.036;
      v = abs(y - 0.68) - 0.09;
      if (u < 0.0 && v < 0.0) {
        t = fract(y / 0.016);
        k = u > -0.004 || v > -0.004 ? 0.13 : mix(0.06, t < 0.45 ? 0.006 : t < 0.6 ? 0.2 : 0.07, s8);
      }
    } else if (strip > 0.125 && left && pick < 0.8) { // or lines like those on a circuit board, which go round a corner together and end in a dot
      u = x - 0.045 - clamp(y - 0.3 - 0.3 * other, 0.0, 0.028) + clamp(y - 0.62 - 0.2 * other, 0.0, 0.028);
      v = u / 0.0125;
      if (v > 0.0 && v < 5.0) {
        t = 0.2 + 0.05 * chance(cell(v), id, 68);
        float top = 0.86 - 0.05 * chance(cell(v), id, 69);
        if (y > t && y < top && abs(fract(v) - 0.5) < 0.16) k = mix(k, 0.3, s3);
        if (hypot((fract(v) - 0.5) * 0.0125, min(abs(y - t), abs(y - top))) < 0.0048) k = mix(k, 0.34, s3);
      }
    } else if (strip > 0.118 && !left && pick > 0.72) { // or an eye that looks after the wall
      t = hypot(wide - x - 0.083, y - 0.79);
      if (t < 0.03) {
        k = t > 0.024 ? 0.02 : t > 0.014 ? 0.14 + 3.0 * (y - 0.79) : 0.012;
        if (hypot(wide - x - 0.079, y - 0.795) < 0.0028) k = 0.7;
      } else if (abs(wide - x - 0.083) < 0.005 && y < 0.79) k = 0.03 + 0.16 * (1.0 - abs(wide - x - 0.0845) / 0.0065);
    }
  }
  if (pipe) { // and somewhere a pipe runs up the whole house
    t = (wide - x - 0.083) / 0.016;
    if (abs(t) < 1.0) {
      k = 0.025 + 0.19 * max(0.0, 1.0 - 1.4 * (t - 0.3) * (t - 0.3));
      v = fract(y * 2.0 + 0.3);
      if (v < 0.07) k *= v < 0.008 || v > 0.062 ? 0.3 : 1.7;
    } else if (t < 0.0 && t > -1.7) k *= 0.45;
    else if (abs(t) < 1.9 && fract(y * 2.0 + 0.3) < 0.07) k = 0.12;
  }
  spill = lit * (d < 0.005 ? 0.5 : 1.0) * (1.25 * exp(-far / 0.022) + 0.42 * exp(-far / 0.11)) * (y < 0.14 ? 1.35 : 0.85);
  base = k;
  mirror = d < 0.024 ? 0.16 : 0.09;
  rough = 0.16;
`;

// A strip of metal with a seam, rivets and worn edges: corners, ledges, beams. e runs across it, along: along it; tone: how light the material is
export const beam = `
  float s3 = clamp(0.003 / size - 0.4, 0.0, 1.0), s8 = clamp(0.008 / size - 0.5, 0.0, 1.0), v = fract(along / 0.94) * 0.94, edge = min(e, wide - e), k = tone * (0.85 + 0.3 * s8 * chance(cell(along / 0.94), id, 67)), t = 0.0;
  k *= 1.0 + 0.1 * s3 * (chance(cell(e * 420.0), cell(along * 7.0), id) - 0.5);
  if (v < 0.005) k *= mix(1.0, 0.12, s3); else if (edge < 0.007) k *= mix(1.0, e > wide * 0.5 ? 2.3 : 0.35, s3); else {
    if (v < 0.009) k *= mix(1.0, 1.8, s3);
    if (wide > 0.13) { // wide ones have a groove with round ends in the middle
      t = hypot(max(0.0, abs(v - 0.47) - 0.36), e - 0.5 * wide) - wide * 0.14;
      if (t < 0.0) k *= mix(1.0, t > -0.005 ? (e > wide * 0.5 ? 0.2 : 2.0) : 0.6, s8);
    }
    t = hypot((fract(along / 0.094) - 0.5) * 0.094, wide > 0.13 ? edge - 0.022 : e - 0.5 * wide);
    if (wide > 0.03 && t < 0.0072) k = mix(k, t > 0.0052 ? 0.015 : tone + 0.12, s8);
  }
  base = k;
`;

// chance(a, b, c): from 0 to 1. digit(n, u, v): how much ink the last digit of n has there
const inWords = (text) =>
    text.replace(/\b(?:float|int|bool) (?=\w+ = )/g, "let ").replace(/(storey|column) \/ 10/g, "floor($1 / 10)"),
  tools = `const { abs, min, max, floor, hypot, exp } = Math, cell = floor, fract = (v) => v - floor(v), clamp = (v, a, b) => min(b, max(a, v)), mix = (a, b, t) => a + (b - a) * t;`;
export const facadeWith = Function(
  "chance",
  "digit",
  `${tools} return (o, x, y, wide, id, shaft, column, storey, lit, size) => { let base = 0, mirror = 0, rough = 0, spill = 0, amber = 0; ${inWords(facade)} o.base = base; o.mirror = mirror; o.rough = rough; o.spill = spill; o.amber = amber; };`,
);
export const beamWith = Function(
  "chance",
  `${tools} return (e, along, wide, tone, id, size) => { let base = 0; ${inWords(beam)} return base; };`,
);
