// The city in real time. The plan comes from src/scene.js, the same one the picture is made of.
import { LANES, KIND, TAU, IN, OUT, RING, dice, hueOf, sceneOf } from "../src/scene.js";
import { bake } from "../src/clouds.js";
import { heavens } from "../src/sky.js";
import { columnsOf, raysThrough } from "../src/rays.js";
import { cameraOf, FRONT } from "../src/trace.js";
import { tour, indoorsAt } from "../src/flight.js";
import { titles } from "../src/shelf.js";
import * as shaders from "./shaders.js";

const { cos, sin, min, max, PI, hypot, round, floor } = Math,
  SUN = 2048;
export class NoGraphics extends Error {}

// ---- a little arithmetic with 4 x 4 numbers, column after column ----
const times = (a, b) => {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++)
    for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
  return o;
};
function inverse(m) {
  // Gauss and Jordan
  const a = Array.from({ length: 4 }, (_, r) =>
    Array.from({ length: 8 }, (_, c) => (c < 4 ? m[c * 4 + r] : +(c - 4 === r))),
  );
  for (let i = 0; i < 4; i++) {
    let p = i;
    for (let r = i + 1; r < 4; r++) if (Math.abs(a[r][i]) > Math.abs(a[p][i])) p = r;
    [a[i], a[p]] = [a[p], a[i]];
    const d = a[i][i];
    for (let c = 0; c < 8; c++) a[i][c] /= d;
    for (let r = 0; r < 4; r++)
      if (r !== i) {
        const f = a[r][i];
        for (let c = 0; c < 8; c++) a[r][c] -= f * a[i][c];
      }
  }
  return Float32Array.from({ length: 16 }, (_, i) => a[i % 4][4 + floor(i / 4)]);
}
const unit = (v) => {
    const l = hypot(...v) || 1;
    return v.map((x) => x / l);
  },
  cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export function looking(eye, at, lens, ratio, shift, near) {
  // lens: how long it is, compared to half the height of the picture
  const back = unit(eye.map((v, i) => v - at[i])),
    right = unit(cross([0, 0, 1], back));
  return held({ eye, back, right, up: cross(back, right) }, lens, ratio, shift, near);
}
export function held({ eye, back, right, up }, lens, ratio, shift = [0, 0], near = 0.3, far = 6000) {
  const turn = Float32Array.from([
    right[0],
    up[0],
    back[0],
    0,
    right[1],
    up[1],
    back[1],
    0,
    right[2],
    up[2],
    back[2],
    0,
    -dot(right, eye),
    -dot(up, eye),
    -dot(back, eye),
    1,
  ]);
  const flat = Float32Array.from([
    lens / ratio,
    0,
    0,
    0,
    0,
    lens,
    0,
    0,
    -shift[0] * 2,
    shift[1] * 2,
    (far + near) / (near - far),
    -1,
    0,
    0,
    (2 * far * near) / (near - far),
    0,
  ]);
  return { eye, back, right, up, lens, shift, see: times(flat, turn) };
}

// ---- the shapes: each corner says to which face it belongs, the card works out the rest ----
function shape(sides) {
  const p = [];
  for (let i = 0; i < sides; i++) {
    const c = (e, v) => [i, e, v, 0];
    p.push(c(-1, -1), c(1, -1), c(1, 1), c(-1, -1), c(1, 1), c(-1, 1));
    for (const [lid, v] of [
      [1, 1],
      [2, -1],
    ])
      p.push([i, 0, v, lid], [i, lid === 1 ? -1 : 1, v, lid], [i, lid === 1 ? 1 : -1, v, lid]);
  }
  return new Float32Array(p.flat());
}

export function cityOn(canvas) {
  const gl = canvas.getContext("webgl2", {
    antialias: false,
    alpha: false,
    powerPreference: "high-performance",
    preserveDrawingBuffer: false,
  });
  if (!gl || !["EXT_color_buffer_float", "EXT_color_buffer_half_float"].filter((name) => gl.getExtension(name)).length)
    throw new NoGraphics("This browser shows no WebGL 2."); // light is kept in 16 bits, so either of the two will do: some phones have only the second
  gl.getExtension("OES_texture_float_linear");

  const made = (kind, text) => {
    const s = gl.createShader(kind);
    gl.shaderSource(s, text);
    gl.compileShader(s);
    return s;
  };
  const program = (vertex, pixel) => {
    const p = gl.createProgram();
    gl.attachShader(p, made(gl.VERTEX_SHADER, vertex));
    gl.attachShader(p, made(gl.FRAGMENT_SHADER, pixel));
    gl.linkProgram(p);
    return { p, where: new Map() };
  };
  const all = {
      city: [shaders.cityVertex, shaders.cityPixel],
      shade: [shaders.shadeVertex, shaders.shadePixel],
      cloud: [shaders.screenVertex, shaders.cloudPixel],
      mix: [shaders.screenVertex, shaders.mixPixel],
      blend: [shaders.screenVertex, shaders.blendPixel],
      copy: [shaders.screenVertex, shaders.copyPixel],
      spark: [shaders.sparkVertex, shaders.sparkPixel],
      down: [shaders.screenVertex, shaders.downPixel],
      up: [shaders.screenVertex, shaders.upPixel],
      tone: [shaders.screenVertex, shaders.tonePixel],
    },
    draw = {};
  for (const [name, [v, p]] of Object.entries(all)) draw[name] = program(v, p); // first all of them, so that the card can work on them side by side
  for (const [name, { p }] of Object.entries(draw))
    if (!gl.getProgramParameter(p, gl.LINK_STATUS))
      throw new Error(
        `${name}: ${gl.getProgramInfoLog(p)} ${gl
          .getAttachedShaders(p)
          .map((s) => gl.getShaderInfoLog(s))
          .join(" ")}`,
      );
  // the program that can look into the rooms is made in the background, while the city is already there
  const later = gl.getExtension("KHR_parallel_shader_compile"),
    coming = new Map();
  // Firefox has no background: whoever asks it for a program waits until the program is made, and the whole page with them, on Windows for many seconds.
  // But it says at once whether it has come to a fence behind the program. Until then any other question has to wait, and so has every drawing. So there
  // the rooms are made when somebody goes to them, and the city waits, see turn() in app.js
  const there = (c) =>
      later
        ? gl.getProgramParameter(c.p, later.COMPLETION_STATUS_KHR)
        : gl.getSyncParameter(c.fence, gl.SYNC_STATUS) === gl.SIGNALED || performance.now() - c.began > 60000,
    busy = () => !later && [...coming].some(([name, c]) => draw[name] === undefined && !there(c));
  let frames = 0;
  const ready = (name, vertex, pixel) => {
    if (draw[name] !== undefined) return Boolean(draw[name]);
    if (!coming.has(name)) {
      const c = { ...program(vertex, pixel), began: performance.now() };
      if (!later) {
        c.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
        gl.flush();
      }
      coming.set(name, c);
    }
    const c = coming.get(name),
      { p } = c;
    if (!there(c)) return false;
    draw[name] = gl.getProgramParameter(p, gl.LINK_STATUS) ? c : null;
    if (!draw[name])
      console.warn(`${name}:`, gl.getProgramInfoLog(p), ...gl.getAttachedShaders(p).map((s) => gl.getShaderInfoLog(s)));
    return Boolean(draw[name]);
  };
  // Direct3D wants to know at once how many pictures a program writes to. Browsers on Windows guess one, and if there are two they build it again
  // at the first drawing, and everything stands still for as long as that takes: seconds. So there the rooms are drawn over the city, and write only light
  const named = gl.getParameter(gl.RENDERER),
    card = /ANGLE/.test(named) ? null : gl.getExtension("WEBGL_debug_renderer_info"), // Firefox says it at once, and warns whoever asks like this
    over = /Direct3D/.test(card ? gl.getParameter(card.UNMASKED_RENDERER_WEBGL) : named);
  const room = () => ready("room", shaders.cityVertex, over ? shaders.overPixel : shaders.roomPixel),
    indoorsToo = () => ready("indoor", shaders.screenVertex, shaders.indoorPixel) & room(),
    asked = () => later || coming.size > 0,
    inside = () => asked() && room(),
    // before anybody goes near a window, but not before the city can be seen
    rooms = () => {
      if (!later && frames > 2) indoorsToo();
    };
  let current;
  const use = (name, values) => {
    current = draw[name];
    gl.useProgram(current.p);
    let unit = 0;
    for (const [key, v] of Object.entries(values)) {
      if (!current.where.has(key)) current.where.set(key, gl.getUniformLocation(current.p, key));
      const at = current.where.get(key);
      if (!at) continue;
      if (v?.texture) {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(v.target, v.texture);
        gl.uniform1i(at, unit++);
      } else if (typeof v === "number") gl.uniform1f(at, v);
      else if (v.whole !== undefined) gl.uniform1i(at, v.whole);
      else if (v.length === 16) gl.uniformMatrix4fv(at, false, v);
      else if (v.length === 32) gl.uniform4fv(at, v);
      else gl[`uniform${v.length}fv`](at, v);
    }
  };

  const texture = (
    wide,
    high,
    inner,
    outer,
    type,
    data,
    { smooth = true, small = smooth, loop = false, deep = 0, shade = false } = {},
  ) => {
    const target = deep ? gl.TEXTURE_3D : gl.TEXTURE_2D,
      t = gl.createTexture(),
      set = (k, v) => gl.texParameteri(target, k, v);
    gl.bindTexture(target, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    if (deep) gl.texImage3D(target, 0, inner, wide, high, deep, 0, outer, type, data);
    else gl.texImage2D(target, 0, inner, wide, high, 0, outer, type, data);
    set(gl.TEXTURE_MAG_FILTER, smooth ? gl.LINEAR : gl.NEAREST);
    set(gl.TEXTURE_MIN_FILTER, small === "steps" ? gl.LINEAR_MIPMAP_LINEAR : small ? gl.LINEAR : gl.NEAREST);
    set(gl.TEXTURE_WRAP_S, loop ? gl.REPEAT : gl.CLAMP_TO_EDGE);
    set(gl.TEXTURE_WRAP_T, deep && loop ? gl.REPEAT : gl.CLAMP_TO_EDGE);
    if (deep) set(gl.TEXTURE_WRAP_R, loop ? gl.REPEAT : gl.CLAMP_TO_EDGE);
    if (shade) {
      set(gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
      set(gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
    }
    if (small === "steps" && data) gl.generateMipmap(target);
    return { texture: t, target, wide, high };
  };
  const frame = (colours, depth) => {
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    colours.forEach((c, i) =>
      c.buffer
        ? gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.RENDERBUFFER, c.buffer)
        : gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, c.texture, 0),
    );
    if (depth) {
      if (depth.buffer) gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth.buffer);
      else gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth.texture, 0);
    }
    gl.drawBuffers(colours.length ? colours.map((_, i) => gl.COLOR_ATTACHMENT0 + i) : [gl.NONE]);
    return f;
  };

  const noise = bake(),
    bytes = new Uint8Array(64 ** 3 * 2);
  for (let i = 0; i < 64 ** 3; i++) {
    bytes[i * 2] = noise[i] * 255;
    bytes[i * 2 + 1] = min(1, noise[64 ** 3 + i]) * 255;
  }
  const clouds = texture(64, 64, gl.RG8, gl.RG, gl.UNSIGNED_BYTE, bytes, { deep: 64, loop: true });
  // where the lights and the planet are, and how the far sun sees the city. The sky can be turned around the city, in degrees
  let air = null;
  function under(turned) {
    if (air?.turned === turned) return air;
    const { key, sun, home, pole, px, py, right, R } = heavens(cameraOf(1600, 900, { turn: FRONT + turned })),
      along = unit(cross([0, 0, 1], key)),
      up = cross(key, along),
      w = 1 / 118,
      d = 1 / 260;
    return (air = {
      turned,
      shaded: false,
      key,
      sky: { uKey: key, uSunWay: sun, uHome: home, uPole: pole, uPx: px, uPy: py, uRight: right, uR: R },
      sunSees: Float32Array.from([
        along[0] * w,
        up[0] * w,
        -key[0] * d,
        0,
        along[1] * w,
        up[1] * w,
        -key[1] * d,
        0,
        along[2] * w,
        up[2] * w,
        -key[2] * d,
        0,
        0,
        -up[2] * 20 * w,
        0,
        1,
      ]),
    });
  }
  // the picture the far sun sees, for the shadows
  const shadeMap = texture(SUN, SUN, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null, { shade: true }),
    shadeFrame = frame([], shadeMap);
  function shadows(air) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, shadeFrame);
    gl.viewport(0, 0, SUN, SUN);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(2, 4);
    use("shade", { uSee: air.sunSees, uEye: [0, 0, 0] });
    towers(0);
    gl.disable(gl.POLYGON_OFFSET_FILL);
    air.shaded = true;
  }

  // the picture on the screens of those who have got up: the whole city
  const shown = texture(2048, 2048, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, { small: "steps" });
  let pictured = 0;
  function picture(view, how) {
    // draws it on the canvas, whatever its size, and copies that into the square. The next picture for the visitor covers it
    show(view, { ...how, aside: true });
    const { width, height } = canvas,
      f = frame([shown]);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, f);
    gl.blitFramebuffer(0, 0, width, height, 0, 0, 2048, 2048, gl.COLOR_BUFFER_BIT, gl.LINEAR);
    gl.deleteFramebuffer(f);
    gl.bindTexture(gl.TEXTURE_2D, shown.texture);
    gl.generateMipmap(gl.TEXTURE_2D);
    pictured = width / height;
  }

  // ---- what belongs to one year ----
  let city = null;
  function build(year) {
    const limit = gl.getParameter(gl.MAX_TEXTURE_SIZE),
      scene = sceneOf(year, { dense: min(20, (limit - 1) / (TAU * 100)) }),
      { boxes, windows } = scene;
    if (city) {
      for (const g of city.groups) gl.deleteVertexArray(g.vao);
      gl.deleteVertexArray(city.sparkVao);
      for (const b of city.buffers) gl.deleteBuffer(b);
      for (const [name, t] of Object.entries(city.maps))
        if (name !== "uShade" && name !== "uPicture") gl.deleteTexture(t.texture);
    }
    const buffers = [],
      stored = (data) => {
        const b = gl.createBuffer();
        buffers.push(b);
        gl.bindBuffer(gl.ARRAY_BUFFER, b);
        gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      };
    const long = (list) => {
      const high = max(1, Math.ceil(list.length / 2048)),
        flat = new Uint8Array(high * 2048);
      flat.set(list);
      return texture(2048, high, gl.R8UI, gl.RED_INTEGER, gl.UNSIGNED_BYTE, flat, { smooth: false });
    };
    const number = (b) => {
      const c = b.cols.length ? b.cols : [0, 0, 0],
        grid = b.sides === 4 ? [c[0], 0, c[1]] : b.sides === 8 ? [c[0], c[1], c[2]] : [c[0], 0, 0];
      return [
        b.x,
        b.y,
        b.z,
        b.hz,
        b.hx,
        b.hy,
        b.ca,
        b.sa,
        ...b.hue,
        b.power,
        b.taper,
        b.cut,
        b.kind,
        b.level ?? 0,
        b.rows,
        ...grid,
        b.first,
        b.kind === KIND.sign ? b.first : b.seed,
        b.sides,
        b.day,
      ];
    };
    const point = (from) => {
      for (let i = 0; i < 6; i++) gl.vertexAttribPointer(i + 1, 4, gl.FLOAT, false, 96, from * 96 + i * 16);
    };
    // small things are sorted by place, and there by size: so only those have to be drawn that are larger than a pixel from here. Places twice as small would save 4 corners in 100, and cost three times as many orders to the card
    const length = (b) => max(b.hx, b.hy, b.hz),
      sorted = (list) => {
        const cells = new Map();
        for (const b of list) {
          const key = floor((Math.atan2(b.y, b.x) / TAU + 0.5) * 12) * 32 + floor(hypot(b.x, b.y) / 24);
          if (!cells.has(key)) cells.set(key, []);
          cells.get(key).push(b);
        }
        const all = [],
          parts = [];
        for (const cell of cells.values()) {
          cell.sort((a, b) => length(b) - length(a));
          const mid = ["x", "y", "z"].map((k) => cell.reduce((s, b) => s + b[k], 0) / cell.length);
          parts.push({
            from: all.length,
            mid,
            reach: max(...cell.map((b) => hypot(b.x - mid[0], b.y - mid[1], b.z - mid[2]) + length(b))),
            sizes: cell.map(length),
          });
          all.push(...cell);
        }
        return { all, parts };
      };
    const group = (test, sides, rounds, fine = false, shade = !fine) => {
      let list = boxes.filter(test),
        parts = null;
      if (!list.length) return [];
      if (fine) ({ all: list, parts } = sorted(list));
      const vao = gl.createVertexArray(),
        points = shape(sides);
      gl.bindVertexArray(vao);
      stored(points);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
      stored(new Float32Array(list.flatMap(number)));
      const things = buffers.at(-1);
      for (let i = 1; i < 7; i++) {
        gl.enableVertexAttribArray(i);
        gl.vertexAttribDivisor(i, 1);
      }
      point(0);
      return [{ vao, points: points.length / 4, many: list.length, rounds, parts, things, shade }];
    };
    const big = (b) => !b.fine,
      leaf = (b) => b.kind === KIND.leaf; // the small things have fewer corners, and are left out where they would be smaller than a pixel
    const groups = [
      ...group((b) => big(b) && b.sides === 4, 4, 0),
      ...group((b) => big(b) && b.sides === 8, 8, 0),
      ...group((b) => big(b) && !b.sides && b.hx < 12, 28, 28),
      ...group((b) => big(b) && !b.sides && b.hx >= 12, 180, 180),
      ...group((b) => b.fine && b.sides === 4, 4, 0, true),
      ...group((b) => b.fine && b.sides === 8, 8, 0, true),
      ...group((b) => b.fine && !b.sides && !leaf(b), 10, 10, true),
      ...group((b) => b.fine && leaf(b), 9, 9, true, true),
    ];
    // how bright it is in the streets: the light of all windows, by angle and distance, and blurred
    const W = 256,
      H = 64;
    let glow = new Float32Array(W * H * 3);
    for (const b of boxes)
      if (b.kind === KIND.tower) {
        const a = Math.atan2(b.y, b.x) / TAU,
          r = hypot(b.x, b.y) / 128,
          x = floor((a - floor(a)) * W) % W,
          y = min(H - 1, floor(r * H)),
          k = (b.power * min(14, b.hz * 2) * (b.hx + b.hy)) / max(0.25, r);
        for (let c = 0; c < 3; c++) glow[(y * W + x) * 3 + c] += k * (b.hue[c] * 0.8 + 0.16);
      }
    for (const [dx, dy, far] of [
      [1, 0, 9],
      [0, 1, 4],
      [1, 0, 5],
      [0, 1, 3],
    ]) {
      const next = new Float32Array(glow.length);
      for (let y = 0; y < H; y++)
        for (let x = 0; x < W; x++)
          for (let c = 0; c < 3; c++) {
            let s = 0,
              w = 0;
            for (let k = -far; k <= far; k++) {
              const Y = y + k * dy,
                g = 1 - Math.abs(k) / (far + 1);
              if (Y < 0 || Y >= H) continue;
              s += glow[(Y * W + ((x + k * dx + W) % W)) * 3 + c] * g;
              w += g;
            }
            next[(y * W + x) * 3 + c] = s / w;
          }
      glow = next;
    }
    const light = new Float32Array(W * H * 4);
    for (let i = 0; i < W * H; i++) for (let c = 0; c < 3; c++) light[i * 4 + c] = min(1.6, glow[i * 3 + c] * 0.16);
    const roll = dice(scene.login + " live"),
      sparks = [],
      spark = (...v) => sparks.push(...v),
      lanes = new Float32Array(32);
    LANES.forEach((l, i) => lanes.set([l.r, l.z, l.lean, l.to], i * 4));
    LANES.forEach((l, i) => {
      for (const way of [1, -1]) {
        for (let k = 0; k < l.many; k++)
          spark(0, i, roll(), 0, way, 6 + 3 * i + roll() * 2, 4 + roll() * 6, 1.1 + roll() * 1.3);
        for (let k = 0; k < 240; k++) spark(1, i, k / 240, (k + 1) / 240, way, 0, 0, 0.075);
      }
    });
    for (let k = 0; k < 2600; k++) {
      const c = roll();
      spark(2, 0, roll(), 0, (roll() + roll() + roll() - 1.5) * 1.15, 0.085 + 0.03 * roll(), c, 0.3 + c ** 3 * 2.4);
    }
    for (let k = 0; k < 420; k++)
      spark(3, 0, roll(), roll(), 18 * roll() ** 1.5, 0.02 + roll() * 0.05, 0.5 + roll() * 1.5, 0.4 + roll() * 0.9);
    for (const [x, y, z] of scene.masts) spark(4, 0, roll(), 0, x, y, z, 3.2);
    const sparkVao = gl.createVertexArray();
    gl.bindVertexArray(sparkVao);
    stored(new Float32Array(sparks));
    for (let i = 0; i < 2; i++) {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16);
      gl.vertexAttribDivisor(i, 1);
    }
    gl.bindVertexArray(null);
    const ink = (s) =>
      texture(s.wide, s.high, gl.R8, gl.RED, gl.UNSIGNED_BYTE, s.pixels, { loop: true, small: "steps" });
    const columns = columnsOf(boxes),
      starts = new Map();
    for (const b of boxes) if (b.kind === KIND.tower && !starts.has(b.day)) starts.set(b.day, b.first);
    city = {
      point: (things, from) => {
        gl.bindBuffer(gl.ARRAY_BUFFER, things);
        point(from);
      },
      scene,
      year,
      groups,
      lanes,
      buffers,
      columns,
      starts,
      sparkVao,
      sparks: sparks.length / 8,
      rays: raysThrough(columns),
      maps: {
        uWindows: long(windows),
        uMarks: long(scene.marks),
        uTitles: long(titles),
        uAtlas: texture(scene.atlas.all, scene.atlas.high, gl.R8, gl.RED, gl.UNSIGNED_BYTE, scene.atlas.pixels, {
          small: "steps",
        }),
        uMonths: ink(scene.months),
        uNames: ink(scene.names),
        uGlow: texture(W, H, gl.RGBA16F, gl.RGBA, gl.FLOAT, light, { loop: true }),
        uShade: shadeMap,
        uPicture: shown,
      },
    };
    air = null; // other towers, other shadows
    return scene;
  }
  const towers = (tiny, eye, back) => {
    // without an eye it is for the shadows
    const round_ = gl.getUniformLocation(current.p, "uRound"),
      small = gl.getUniformLocation(current.p, "uTiny");
    for (const g of city.groups) {
      if (!eye && !g.shade) continue;
      gl.uniform1i(round_, g.rounds);
      gl.uniform1f(small, g.parts ? tiny : 0);
      gl.bindVertexArray(g.vao);
      if (!g.parts || !eye) {
        if (g.parts) city.point(g.things, 0);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, g.points, g.many);
        continue;
      }
      for (const { from, mid, reach, sizes } of g.parts) {
        const d = mid.map((v, i) => v - eye[i]),
          least = tiny * max(0, hypot(...d) - reach);
        if (dot(d, back) > reach || sizes[0] < least) continue;
        let lo = 0,
          hi = sizes.length;
        while (lo < hi) {
          const m = (lo + hi) >> 1;
          if (sizes[m] >= least) lo = m + 1;
          else hi = m;
        }
        city.point(g.things, from);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, g.points, lo);
      }
    }
    gl.bindVertexArray(null);
  };

  // ---- the sheets the card draws on, made anew when the size changes ----
  let sheets = null;
  function sized(wide, high, samples) {
    if (sheets && sheets.wide === wide && sheets.high === high && sheets.samples === samples) return sheets;
    if (sheets) {
      for (const t of sheets.textures) gl.deleteTexture(t.texture);
      for (const b of sheets.buffers) gl.deleteRenderbuffer(b);
      for (const f of sheets.frames) gl.deleteFramebuffer(f);
    }
    const light16 = (w, h, o) => texture(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT, null, o),
      light = light16(wide, high, { small: "steps" }),
      way = texture(wide, high, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null, { smooth: false }),
      depth = texture(wide, high, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null, { smooth: false }),
      whole = light16(wide, high),
      pair = [light16(wide, high), light16(wide, high)],
      cw = max(1, round(wide / 2)),
      ch = max(1, round(high / 2)),
      cloud = light16(cw, ch),
      levels = [];
    for (let w = wide >> 1, h = high >> 1; levels.length < 7 && min(w, h) > 8; w >>= 1, h >>= 1)
      levels.push(light16(w, h));
    const buffers = [],
      many = (format) => {
        const b = gl.createRenderbuffer();
        gl.bindRenderbuffer(gl.RENDERBUFFER, b);
        gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, wide, high);
        buffers.push(b);
        return { buffer: b };
      };
    const s = {
      wide,
      high,
      samples,
      light,
      way,
      depth,
      whole,
      cloud,
      levels,
      pair,
      was: null,
      textures: [light, way, depth, whole, cloud, ...pair, ...levels],
      buffers,
      flat: frame([light, way], depth),
      lights: frame([light]),
      ways: frame([way]),
      mixed: frame([whole]),
      pairs: pair.map((p) => frame([p])),
      sparks: frame([whole], depth),
      clouds: frame([cloud]),
      steps: levels.map((l) => frame([l])),
    };
    if (samples > 1) {
      s.sharp = frame([many(gl.RGBA16F), many(gl.RGBA8)], many(gl.DEPTH_COMPONENT24));
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) s.sharp = null;
    }
    s.frames = [
      s.flat,
      s.lights,
      s.ways,
      s.mixed,
      ...s.pairs,
      s.sparks,
      s.clouds,
      ...s.steps,
      ...(s.sharp ? [s.sharp] : []),
    ];
    return (sheets = s);
  }

  const screen = (target, wide, high) => {
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.viewport(0, 0, wide, high);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  let turn = 0;
  const part = (i, base) => {
    let f = 1,
      r = 0;
    for (; i > 0; i = floor(i / base)) {
      f /= base;
      r += f * (i % base);
    }
    return r - 0.5;
  }; // Halton: places that never lie close together
  // keep: how much of the pictures before stays; 0 begins anew. aside: between two others, and the second one doesn't notice
  function show(
    view,
    {
      time = 0,
      wide = canvas.width,
      high = canvas.height,
      samples = 4,
      steps = 90,
      picked = -1,
      dim = 1,
      keep = 0.88,
      aside = false,
    } = {},
  ) {
    if (!city) return;
    const s = sized(wide, high, min(samples, gl.getParameter(gl.MAX_SAMPLES))),
      { scene } = city,
      home = view.indoors;
    if (!aside) turn++;
    if (home) {
      // behind the glass: nothing but the room
      const {
          pane: { right: r, normal: o, like },
          hue,
          id,
          at,
        } = home,
        turned = (v) => [v[0] * r[0] + v[1] * r[1], v[2], -(v[0] * o[0] + v[1] * o[1])];
      gl.disable(gl.BLEND);
      gl.disable(gl.DEPTH_TEST);
      gl.depthMask(false);
      gl.disable(gl.CULL_FACE);
      s.was = null;
      use("indoor", {
        uFrom: at,
        uAlong: turned(view.right),
        uOver: turned(view.up),
        uBehind: turned(view.back),
        uTint: hue,
        uMiddle: [0.5 + view.shift[0], 0.5 - view.shift[1]],
        uLens: [(2 * wide) / high / view.lens, 2 / view.lens],
        uSize: [wide, high],
        uId: { whole: id },
        uHost: { whole: id },
        uLike: like,
        uTime: time,
        uShown: pictured,
        uPicture: shown,
        uAtlas: city.maps.uAtlas,
        uTitles: city.maps.uTitles,
      });
      screen(s.mixed, wide, high);
    } else {
      const air = under(view.sky ?? 0);
      if (!air.shaded) shadows(air);
      const n = (turn % 32) + 1,
        nudge = Float32Array.from([
          1,
          0,
          0,
          0,
          0,
          1,
          0,
          0,
          0,
          0,
          1,
          0,
          (part(n, 2) * 2) / wide,
          (part(n, 3) * 2) / high,
          0,
          1,
        ]),
        see = times(nudge, view.see),
        seen = { uSee: see, uEye: view.eye, uHost: { whole: view.host ?? -1 } },
        back = { uBack: inverse(see), uDepth: s.depth },
        uTurn = (turn * 0.61803398875) % 1;
      gl.bindFramebuffer(gl.FRAMEBUFFER, s.sharp ?? s.flat);
      gl.viewport(0, 0, wide, high);
      gl.disable(gl.BLEND);
      gl.enable(gl.DEPTH_TEST);
      gl.depthMask(true);
      gl.depthFunc(gl.LEQUAL);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.CULL_FACE);
      gl.cullFace(gl.FRONT); // along, outwards and up are a left-handed set, so the corners run the other way round

      frames++;
      const fine = frames > 2 && inside() && ((hypot(...view.eye) - 66) * 2) / (view.lens * high) < 0.3;
      const houses = (name) => {
        use(name, {
          ...seen,
          ...city.maps,
          uSun: air.sunSees,
          uKey: air.key,
          uLast: scene.last,
          uOffset: scene.offset,
          uPicked: picked,
          uTime: time,
          uShown: pictured,
        });
        towers(1.4 / (view.lens * high), view.eye, view.back);
      };
      houses(fine && !over ? "room" : "city");
      if (fine && over) {
        gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.NONE]);
        gl.depthMask(false);
        gl.enable(gl.POLYGON_OFFSET_FILL); // a hair nearer, or some cards would find the same wall behind itself
        gl.polygonOffset(0, -2);
        houses("room");
        gl.disable(gl.POLYGON_OFFSET_FILL);
        gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
      }
      gl.disable(gl.CULL_FACE);
      if (s.sharp) {
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, s.sharp);
        for (const [i, to] of [
          [0, s.lights],
          [1, s.ways],
        ]) {
          gl.readBuffer(gl.COLOR_ATTACHMENT0 + i);
          gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, to);
          gl.blitFramebuffer(0, 0, wide, high, 0, 0, wide, high, gl.COLOR_BUFFER_BIT, gl.NEAREST);
        }
        gl.readBuffer(gl.COLOR_ATTACHMENT0);
        gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, s.flat);
        gl.blitFramebuffer(0, 0, wide, high, 0, 0, wide, high, gl.DEPTH_BUFFER_BIT, gl.NEAREST);
      }
      gl.bindTexture(gl.TEXTURE_2D, s.light.texture);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.disable(gl.DEPTH_TEST);
      gl.depthMask(false);
      use("cloud", { ...seen, ...back, uNoise: clouds, uKey: air.key, uTime: time, uSteps: steps, uTurn });
      screen(s.clouds, s.cloud.wide, s.cloud.high);
      use("mix", {
        ...seen,
        ...back,
        ...air.sky,
        uLight: s.light,
        uWay: s.way,
        uCloud: s.cloud,
        uSize: [wide, high],
        uTime: time,
        uTurn,
        uFine: 2 / (view.lens * high),
      });
      screen(s.mixed, wide, high);
      if (!aside) {
        const [now, old] = turn % 2 ? [0, 1] : [1, 0];
        use("blend", {
          uNow: s.whole,
          uOld: s.pair[old],
          uDepth: s.depth,
          uBack: inverse(view.see),
          uWas: s.was ?? view.see,
          uKeep: s.was ? keep : 0,
        });
        screen(s.pairs[now], wide, high);
        s.was = view.see;
        use("copy", { uFrom: s.pair[now] });
        screen(s.mixed, wide, high);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, s.sparks);
      gl.viewport(0, 0, wide, high);
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE);
      use("spark", { ...seen, uLanes: city.lanes, uTime: time, uSize: [wide, high] });
      gl.bindVertexArray(city.sparkVao);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, city.sparks);
      gl.bindVertexArray(null);
      gl.disable(gl.DEPTH_TEST);
      gl.disable(gl.BLEND);
    }
    let from = s.whole;
    s.levels.forEach((l, i) => {
      use("down", { uFrom: from, uFirst: i ? 0 : 1 });
      screen(s.steps[i], l.wide, l.high);
      from = l;
    });
    const weight = [0.07, 0.055, 0.042, 0.032, 0.025, 0.02, 0.016];
    gl.enable(gl.BLEND);
    for (let i = s.levels.length - 1; i > 0; i--) {
      gl.blendFunc(gl.ONE, gl.ONE);
      use("up", { uFrom: s.levels[i], uWeight: weight[i] / weight[i - 1] });
      screen(s.steps[i - 1], s.levels[i - 1].wide, s.levels[i - 1].high);
    }
    gl.disable(gl.BLEND);
    use("tone", {
      uLight: s.whole,
      uGlow: s.levels[0],
      uTime: time,
      uDim: dim,
      uExact: home ? min(1, home.at[2] * 2) : 0,
    });
    gl.activeTexture(gl.TEXTURE0);
    screen(null, canvas.width, canvas.height);
    gl.depthMask(true);
  }
  // the card finishes a program only when it draws with it for the first time, and that takes as long as ten pictures. So it draws one point, which nobody sees, before anybody falls
  let warm = false;
  function doors() {
    if (draw.room === null || draw.indoor === null) return null;
    if (!warm && asked() && indoorsToo() && sheets) {
      warm = true;
      gl.disable(gl.BLEND);
      gl.disable(gl.DEPTH_TEST);
      use("indoor", {
        uLens: [1, 1],
        uSize: [1, 1],
        uLike: 1.5,
        uPicture: shown,
        uAtlas: city.maps.uAtlas,
        uTitles: city.maps.uTitles,
      });
      screen(sheets.mixed, 1, 1);
    }
    return warm;
  }
  // what stands at this place of the picture: where, which day, and if it is a lit window, which of the lights of that day
  function placeAt(view, x, y) {
    if (!city) return null;
    const k = inverse(view.see),
      to = (z) => {
        const p = [x, y, z, 1],
          o = [0, 0, 0, 0];
        for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[r] += k[c * 4 + r] * p[c];
        return o.slice(0, 3).map((v) => v / o[3]);
      },
      d = unit(to(0.5).map((v, i) => v - view.eye[i]));
    const { rays, columns: c, scene } = city;
    if (!rays.meet(...view.eye, ...d, 3000, false)) return null;
    const { t, who, face } = rays.hit,
      found = { at: view.eye.map((v, i) => v + d[i] * t), t, day: scene.boxes[who].day, nth: 0 };
    if (c.KINDS[who] === KIND.tower && face < 100) {
      const s = rays.place(...found.at, who, face),
        n = c.COLS[c.FACES[who] + face],
        i = floor(((s.u / 0.96 + 1) / 2) * n),
        j = floor(((s.v / 0.975 + 1) / 2) * c.ROWS[who]);
      if (n && i >= 0 && i < n && j >= 0 && j < c.ROWS[who])
        found.nth = rank(c.FIRST[c.FACES[who] + face] + j * n + i, found.day);
    }
    return found;
  }
  const rank = (id, day) => {
    const w = city.scene.windows;
    if (!w[id]) return 0;
    let n = 0;
    for (let i = city.starts.get(day); i <= id; i++) if (w[i]) n++;
    return n;
  };
  // one lit window with nothing between it and the way there. way(light, s) says where the eye is, from far (0) to near (1)
  function oneLight(way, day = -1) {
    const { scene, columns: c, rays } = city,
      towers = scene.boxes.map((b, q) => q).filter((q) => c.KINDS[q] === KIND.tower && (day < 0 || c.DAY[q] === day));
    for (let k = 0; k < 4000 && towers.length; k++) {
      const q = towers[floor(Math.random() * towers.length)],
        b = scene.boxes[q],
        f = floor(Math.random() * max(1, b.sides)),
        n = c.COLS[c.FACES[q] + f];
      if (!n) continue;
      const i = floor(Math.random() * n),
        j = floor(Math.random() * b.rows),
        id = c.FIRST[c.FACES[q] + f] + j * n + i;
      if (!scene.windows[id]) continue;
      const u = (((i + 0.5) / n) * 2 - 1) * 0.96,
        v = (((j + 0.51) / b.rows) * 2 - 1) * 0.975,
        s = 1 - (b.taper / 2) * (1 + v),
        a = b.sides ? (TAU * f) / b.sides : u * PI,
        odd = b.sides === 8 && f & 1,
        half = !b.sides ? 0 : b.sides === 4 ? 1 : odd ? Math.SQRT2 - b.cut : b.cut * Math.SQRT2 - 1,
        out = odd ? b.cut : 1,
        px = (cos(a) * out - sin(a) * half * u) * s * b.hx,
        py = (sin(a) * out + cos(a) * half * u) * s * b.hy;
      const g = unit([cos(a) / b.hx, sin(a) / b.hy, 0]),
        light = {
          at: [b.x - b.sa * px + b.ca * py, b.y + b.ca * px + b.sa * py, b.z + v * b.hz],
          out: [-b.sa * g[0] + b.ca * g[1], b.ca * g[0] + b.sa * g[1], 0],
          high: ((2 * b.hz * 0.975) / b.rows) * 0.74,
          day: b.day,
        };
      let free = true;
      for (let z = 0; z <= 16 && free; z++) {
        const e = way(light, z / 16).eye,
          d = e.map((w, m) => w - light.at[m]),
          l = hypot(...d),
          w = d.map((x) => x / l);
        if (dot(w, light.out) < 0.2) free = false;
        else if (rays.meet(...light.at.map((x, m) => x + light.out[m] * 0.12), ...w, l, false)) free = false;
      }
      if (free) return { ...light, nth: rank(id, b.day) };
    }
    return null;
  }
  // the endless dive, round after round, or nothing as long as the next one is not found
  function* rounds(homeAt, turn) {
    for (const r of tour(city.scene, city.columns, homeAt, turn, Math.random))
      yield r && { ...r, nth: rank(r.id, r.day), inside: (eye) => indoorsAt(r, eye) };
  }
  return {
    gl,
    build,
    show,
    placeAt,
    oneLight,
    rounds,
    picture,
    doors,
    rooms,
    busy,
    cut: () => {
      if (sheets) sheets.was = null;
    },
    get scene() {
      return city?.scene;
    },
  };
}
