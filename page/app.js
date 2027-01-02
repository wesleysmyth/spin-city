// What one can do on the page: look around, fly, ask for somebody else, pick a day, take a picture.
import { cityOn, looking, held, NoGraphics } from "./live.js";
import { paceOf } from "./pace.js";
import { cameraFrom, FRONT } from "../src/trace.js";
import { askYear, askYears, nameOf, quiet, Trouble } from "../src/years.js";
import { grouped, hueOf, TAU } from "../src/scene.js";
import { strokes, widthOf } from "../src/letters.js";
import * as panel from "./panel.js";

const $ = (id) => document.getElementById(id),
  { cos, sin, min, max, PI, hypot, exp } = Math,
  PLACE = "wesleysmyth.github.io/spin-city";
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches,
  asked = new URLSearchParams(location.search),
  clamp = (v, a, b) => min(b, max(a, v)),
  ease = (t) => t * t * t * (t * (t * 6 - 15) + 10);

// ---- the same letters as in the picture, drawn as lines ----
function lettering(text, high, thick) {
  const lines = strokes(text, high, high * thick).map(([p, q, r, s]) => {
    const l = hypot(q[0] - p[0], q[1] - p[1]) || 1,
      h = min(l / 2, (high * thick) / 2),
      ux = ((q[0] - p[0]) / l) * h,
      uy = ((q[1] - p[1]) / l) * h;
    return [(p[0] + s[0]) / 2 + ux, (p[1] + s[1]) / 2 + uy, (q[0] + r[0]) / 2 - ux, (q[1] + r[1]) / 2 - uy];
  });
  return {
    d: lines
      .map(([a, b, c, d]) => `M${a.toFixed(1)} ${(high - b).toFixed(1)}L${c.toFixed(1)} ${(high - d).toFixed(1)}`)
      .join(""),
    wide: widthOf(text, high),
    high,
    thick: high * thick,
  };
}
function write(box, text, high, thick) {
  const { d, wide, thick: w } = lettering(text, high, thick),
    pad = high * 0.25;
  box.innerHTML = `<svg viewBox="${-pad} ${-pad} ${(wide + 2 * pad).toFixed(1)} ${high + 2 * pad}" preserveAspectRatio="xMinYMid" style="height:${(high + 2 * pad) / 16}em;margin:${-pad / 16}em" aria-hidden="true"><path d="${d}" stroke-width="${w}"/></svg><span class="said"></span>`;
  box.lastChild.textContent = text;
}

// ---- the camera: a place on a globe around the city, and a flight back through the year ----
const fly = (t) => {
  flight = t;
  dive = fall = null;
  document.body.classList.remove("diving");
  document.body.classList.toggle("flying", t >= 0);
  $("fly").textContent = t >= 0 ? "Land" : "Fly through the year";
  $("tip").hidden = true;
  picked = -1;
};
const HERO = { turn: FRONT, up: 10.5, far: 222, x: 0, y: 0, aim: 15 },
  LENS = 2.12,
  NEAR = 0.7,
  WIDE = 520,
  LONG = 10,
  eye = { ...HERO },
  want = { ...HERO };
let falls = false,
  flight = -1,
  dive = null,
  fall = null,
  idle = 0,
  intro = calm || asked.has("still") ? 1 : 0;
const polar = (a, r, z) => [cos((a * PI) / 180) * r, sin((a * PI) / 180) * r, z];
const WAY = [
  // second; angle, distance and height of the eye; and of what it looks at. Today is at -90, and the year runs backwards from there
  [0, -81, 218, 55.5, 0, 0, 15],
  [4.5, -80, 132, 17, -76, 50, 15],
  [8, -66, 94, 5.2, -46, 88, 9],
  [13, -12, 92.5, 4.6, 12, 88, 9],
  [18, 42, 92.5, 6.5, 66, 84, 11],
  [23, 92, 95, 15, 116, 62, 20],
  [28, 142, 86, 34, 168, 38, 30],
  [33, 192, 62, 58, 218, 18, 44],
  [38, 236, 46, 94, 262, 2, 40],
  [42.5, 262, 118, 104, 0, 0, 22],
  [48, 279, 218, 55.5, 0, 0, 15],
];
function flown(t) {
  let i = 0;
  while (i < WAY.length - 2 && t >= WAY[i + 1][0]) i++;
  const at = (k) => WAY[clamp(k, 0, WAY.length - 1)],
    a = at(i - 1),
    b = at(i),
    c = at(i + 1),
    d = at(i + 2),
    u = clamp((t - b[0]) / (c[0] - b[0]), 0, 1);
  const curve = (f) => {
    const p0 = f(a),
      p1 = f(b),
      p2 = f(c),
      p3 = f(d),
      long = c[0] - b[0],
      m1 = b === a ? 0 : ((p2 - p0) / (c[0] - a[0])) * long,
      m2 = d === c ? 0 : ((p3 - p1) / (d[0] - b[0])) * long;
    return (
      (2 * u ** 3 - 3 * u * u + 1) * p1 +
      (u ** 3 - 2 * u * u + u) * m1 +
      (3 * u * u - 2 * u ** 3) * p2 +
      (u ** 3 - u * u) * m2
    );
  };
  return {
    eye: polar(
      curve((w) => w[1]),
      curve((w) => w[2]),
      curve((w) => w[3]),
    ),
    at: [0, 1, 2].map((k) => curve((w) => polar(w[4], w[5], w[6])[k])),
  };
}
// how the picture is cut out: how long the lens is, and how far the middle of the city lies from the middle of the picture
const cutOut = (ratio) => {
  const wide = ratio > 1.25;
  return {
    wide,
    lens: LENS * (wide ? 1 : clamp(ratio / 1.25, 0.42, 1) ** 0.55),
    shift: wide ? [0.045, 0.01] : [0, -0.03],
  };
};
// what somebody sees from a place on that globe
function standing(at, ratio) {
  const { wide, lens, shift } = cutOut(ratio),
    a = ((at.turn - 90) * PI) / 180,
    e = (at.up * PI) / 180,
    far = at.far * (wide ? 1 : 1 + 0.5 * (1.25 - min(ratio, 1.25)) * clamp(at.far / 200, 0, 1)),
    calmer = clamp(at.far / 60, 0, 1);
  return looking(
    [at.x + cos(a) * cos(e) * far, at.y + sin(a) * cos(e) * far, at.aim + sin(e) * far],
    [at.x, at.y, at.aim],
    lens,
    ratio,
    shift.map((v) => v * calmer),
    clamp(at.far * 0.08, 0.02, 0.3),
  );
}
// one moment of a round of the endless dive
function momentOf(round, time, ratio) {
  const c = round.moment(time / ROUND),
    { lens, shift } = cutOut(ratio),
    far = hypot(...c.eye.map((v, i) => v - round.aim[i]));
  return {
    ...held({ ...c, up: c.over }, lens, ratio, shift, clamp(far * 0.02, 0.003, 0.3)),
    indoors: round.inside(c.eye),
    host: round.id,
    sky: round.sky,
  };
}
function viewOf(ratio) {
  const { lens, shift } = cutOut(ratio);
  if (fall?.round) return momentOf(fall.round, fall.time, ratio);
  if (flight >= 0) {
    const f = flown(flight),
      k = ease(clamp(min(flight, 48 - flight) / 5, 0, 1));
    return {
      ...looking(
        f.eye,
        f.at,
        lens * (1 - 0.42 * k),
        ratio,
        shift.map((s) => s * (1 - k)),
        0.15,
      ),
      lens,
    };
  }
  if (dive) {
    const s = clamp(dive.time / LONG, 0, 1),
      { eye: from, at, far } = approach(dive, dive.light, s),
      calmer = clamp(far / 60, 0, 1);
    return {
      ...looking(
        from,
        at,
        lens,
        ratio,
        shift.map((v) => v * calmer),
        clamp(far * 0.08, 0.02, 0.3),
      ),
      lens,
    };
  }
  const k = 1 - ease(clamp(intro, 0, 1));
  return standing({ ...eye, turn: eye.turn - 70 * k, up: eye.up + 16 * k, far: eye.far + 420 * k }, ratio);
}
// from wherever one is, straight to one window: each second the same part of the way that is left
function approach({ from, at }, light, s) {
  const d0 = from.map((v, i) => v - light.at[i]),
    D0 = hypot(...d0),
    D1 = light.high * 1.7,
    t = s * s * (3 - 2 * s),
    far = D0 * (D1 / D0) ** t,
    side = [-light.out[1], light.out[0], 0],
    last = light.out.map((v, i) => v + side[i] * 0.16 + (i === 2 ? 0.12 : 0)),
    L = hypot(...last),
    way = d0.map((v, i) => (v / D0) * (1 - t) + (last[i] / L) * t),
    W = hypot(...way),
    k = clamp((far - D1) / (D0 - D1), 0, 1) ** 1.5;
  return { eye: light.at.map((v, i) => v + (way[i] / W) * far), at: light.at.map((v, i) => v + (at[i] - v) * k), far };
}
// The endless dive: through a window, and onto the screen behind it. That screen shows the city as it looks from the side on
// which the next round begins, so the end of every round is the beginning of another one
const ROUND = 12,
  LOOK = 2;
const sides = (ratio) => (turn) => {
  // the camera on that side of the city. Its picture is one high, so this fits whatever size the page draws
  const { eye, back, right, up, lens, shift } = standing({ ...HERO, turn }, ratio);
  return cameraFrom({
    wide: ratio,
    high: 1,
    k: lens / 2,
    cx: ratio * (0.5 + shift[0]),
    cy: 0.5 + shift[1],
    eye,
    back,
    right,
    over: up,
  });
};
// looks for the next two rounds, but no longer than so many milliseconds. False: there is nowhere to fly to
function lookAhead(ms) {
  const { rounds, coming } = fall,
    until = performance.now() + ms;
  while (coming.length < 2 && performance.now() < until) {
    const { value, done } = rounds.next();
    if (done) return false;
    if (value) coming.push({ ...value, sky: fall.round || coming.length ? value.turn - HERO.turn : 0 });
  }
  return true;
}
function begin() {
  lookAhead(Infinity); // has long been found, unless the computer is very slow
  Object.assign(fall, { round: fall.coming.shift(), fresh: true });
}
function plunge() {
  if (!city.scene || fall) return;
  if (!city.scene.total) {
    nobody();
    return;
  }
  if (flight >= 0) land();
  dive = null;
  intro = 1;
  picked = -1;
  $("tip").hidden = true;
  Object.assign(want, HERO, { turn: want.turn });
  fall = { time: 0, ratio: 0, round: null, coming: [] };
  if (!city.doors()) say(OPENING);
}
function stop() {
  const elsewhere = fall?.time > ROUND * 0.35 || fall?.round?.sky;
  fall = null;
  say("");
  $("tip").hidden = true;
  document.body.classList.remove("diving", "falling");
  if (elsewhere) {
    dim = 0;
    city.cut();
  }
  idle = 0;
}
function falling(long) {
  const ratio = canvas.width / canvas.height,
    other = Math.abs(ratio - fall.ratio) > 0.01;
  if (!fall.round) {
    // the eye has to be out there, the rooms have to be ready, and a way has to be found
    if (other) Object.assign(fall, { ratio, coming: [], rounds: city.rounds(sides(ratio), want.turn) });
    const open = city.doors();
    if (open === null || !lookAhead(LOOK * 4)) {
      stop();
      visitLight();
      return;
    }
    const [first, second] = fall.coming;
    if (first) want.turn += ((first.turn - want.turn + 540) % 360) - 180; // nowhere to go on this side: so to another one
    let far = 0;
    for (const key of ["turn", "up", "far", "x", "y", "aim"]) {
      eye[key] += (want[key] - eye[key]) * (1 - exp(-long * 4));
      far = max(far, Math.abs(want[key] - eye[key]));
    }
    if (!open || !second || far > 0.05 || dim < 1) return;
    say("");
    Object.assign(eye, want);
    document.body.classList.add("diving", "falling");
    begin();
    return;
  }
  if (other) {
    stop();
    return;
  }
  fall.time += long;
  if (fall.time >= ROUND) {
    fall.time -= ROUND;
    begin();
  }
  lookAhead(LOOK);
  const t = fall.time / ROUND,
    { day, nth } = fall.round;
  if (t > 0.5 && t < 0.8) {
    if ($("tip").hidden) tag({ day, nth }, innerWidth / 2 - 130, innerHeight * 0.1);
  } else $("tip").hidden = true;
}
function visitLight(day = -1) {
  if (!city.scene) return;
  if (!city.scene.total) {
    nobody();
    return;
  }
  intro = 1;
  const v = view,
    flat = v.back.map((b, i) => v.eye[i] - b * hypot(v.eye[0] - eye.x, v.eye[1] - eye.y, v.eye[2] - eye.aim));
  let from = { from: v.eye, at: flat };
  if (flight >= 0) land();
  if (eye.far < 90) {
    const a = ((HERO.turn - 90) * PI) / 180,
      e = (HERO.up * PI) / 180;
    from = {
      from: [cos(a) * cos(e) * HERO.far, sin(a) * cos(e) * HERO.far, sin(e) * HERO.far + HERO.aim],
      at: [0, 0, HERO.aim],
    };
  }
  const light = city.oneLight((l, s) => approach(from, l, s), day);
  if (!light) {
    brief("No light can be seen from here. Turn the city a little.");
    return;
  }
  picked = -1;
  $("tip").hidden = true;
  dive = { ...from, light, time: calm ? LONG : 0 };
  document.body.classList.add("diving");
}
function arrive() {
  // the visitor takes over where the dive ends, without a jump
  const { light } = dive,
    [x, y, z] = view.eye.map((v, i) => v - light.at[i]),
    far = hypot(x, y, z);
  Object.assign(eye, {
    x: light.at[0],
    y: light.at[1],
    aim: light.at[2],
    far,
    turn: (Math.atan2(y, x) * 180) / PI + 90,
    up: (Math.asin(clamp(z / far, -1, 1)) * 180) / PI,
  });
  Object.assign(want, eye);
  const done = dive.time >= LONG;
  dive = null;
  idle = 0;
  document.body.classList.remove("diving");
  if (done) {
    const r = canvas.getBoundingClientRect();
    tag({ day: light.day, nth: light.nth }, r.left + r.width / 2 - 140, r.top + r.height * 0.24);
    picked = -1;
  }
}
function home() {
  dive = null;
  document.body.classList.remove("diving");
  Object.assign(want, HERO, { turn: want.turn });
  $("tip").hidden = true;
  picked = -1;
}
// nearer or farther. What is under the pointer stays there, so one can go from the whole city into a single room
function zoom(f, x, y) {
  const a = ((want.turn - 90) * PI) / 180,
    e = (want.up * PI) / 180,
    back = [cos(a) * cos(e), sin(a) * cos(e), sin(e)],
    at = [want.x, want.y, want.aim],
    from = at.map((v, i) => v + back[i] * want.far),
    set = (p, far) => Object.assign(want, { x: p[0], y: p[1], aim: p[2], far });
  if (f < 1) {
    const r = canvas.getBoundingClientRect(),
      hit =
        view && x !== undefined
          ? city.placeAt(view, ((x - r.left) / r.width) * 2 - 1, 1 - ((y - r.top) / r.height) * 2)?.at
          : null;
    if (!hit) {
      want.far = max(want.far < 62 ? want.far : 62, want.far * f);
      return;
    }
    const deep = from.reduce((sum, v, i) => sum + (v - hit[i]) * back[i], 0);
    if (deep < NEAR) return;
    const g = max(f, NEAR / deep);
    set(
      from.map((v, i) => hit[i] + (v - back[i] * deep - hit[i]) * g),
      deep * g,
    );
  } else {
    const far = min(WIDE, want.far * f),
      k = clamp(Math.log(far / 30) / Math.log(HERO.far / 30), 0, 1) * 0.35,
      mid = [HERO.x, HERO.y, HERO.aim];
    set(
      at.map((v, i) => v + (mid[i] - v) * k),
      far,
    );
  }
}

// ---- the page ----
const canvas = $("city");
let city,
  login = "",
  years = null,
  questions = 0,
  typed = "",
  year,
  away = 0,
  losses = 0,
  picked = -1,
  dim = 0,
  aim = 1,
  next = null,
  waits = false,
  scale = min(devicePixelRatio || 1, 2),
  pace = paceOf(),
  last = 0,
  clock = 0,
  view;
const OPENING = "Opening the doors …";
const say = (text, trouble = false) => {
  const s = $("say");
  s.textContent = text;
  s.classList.toggle("trouble", trouble);
  s.hidden = !text;
};
const brief = (text) => {
    say(text, true);
    setTimeout(() => {
      if ($("say").textContent === text) say("");
    }, 4000);
  },
  nobody = () => brief("No light is on this year, so nobody is at home.");
function labels(scene) {
  write($("who"), scene.login, 30, 0.095);
  write($("many"), grouped(scene.total), 88, 0.07);
  write(
    $("days"),
    `contribution${scene.total === 1 ? "" : "s"} in ${scene.days} day${scene.days === 1 ? "" : "s"}`,
    17,
    0.1,
  );
  write($("rule"), scene.total ? "every lit window is one" : "the lights are out this year", 12, 0.11);
  write($("from"), scene.span.first, 11, 0.11);
  write($("to"), scene.span.end, 11, 0.11);
  canvas.setAttribute(
    "aria-label",
    `The year of ${scene.login} on GitHub as a city above the clouds: ${grouped(scene.total)} contributions, every lit window is one`,
  );
  document.title = `${scene.login}: ${grouped(scene.total)} lights · Spin City`;
}
function settle(now) {
  // the city goes dark, and the lights of another year come on
  next = now;
  aim = 0;
  if (calm || !city.scene) dim = 0;
}
function choices() {
  // the earlier years cost the service a question each, so they only come when somebody asks for them
  const nav = $("years"),
    held = nav.contains(document.activeElement),
    button = (text, act, pressed) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = text;
      if (pressed !== undefined) b.setAttribute("aria-pressed", String(pressed));
      b.onclick = act;
      return b;
    };
  nav.replaceChildren(
    ...[null, ...(years ?? (year ? [year] : []))].map((n) =>
      button(n ?? "last 365 days", () => visit(login, n), n === year),
    ),
    ...(years ? [] : [button("earlier years", earlier)]),
  );
  if (held) nav.querySelector("[aria-pressed=true]")?.focus();
}
async function earlier() {
  const mine = ++questions;
  say(`Asking for the earlier years of ${login} …`);
  try {
    const found = await askYears(login);
    if (mine !== questions) return;
    years = year && !found.includes(year) ? [year, ...found].sort((a, b) => b - a) : found;
    say("");
    choices();
  } catch (error) {
    if (mine === questions) trouble(error);
  }
}
function trouble(error) {
  if (!(error instanceof Trouble)) console.error(error);
  say(error instanceof Trouble ? error.message : "Something went wrong here. Please try again.", true);
}
async function visit(name, y = null) {
  const mine = ++questions; // whoever asks again before the answer is there only wants the last one
  say(`Asking for the year of ${name} …`);
  try {
    const now = await askYear(name, y);
    if (mine !== questions) return;
    if (name !== login) years = null;
    login = name;
    year = y;
    settle(now);
    $("few").hidden = !quiet(now);
    const q = new URLSearchParams({ user: login });
    if (y) q.set("year", y);
    history.replaceState(null, "", "?" + q);
    choices();
    say("");
  } catch (error) {
    if (mine !== questions) return;
    trouble(error);
    if (!city.scene && !next) await sample();
  }
}
async function sample() {
  const { login, from, counts } = await (await fetch(new URL("sample.json", import.meta.url))).json(),
    start = Date.parse(from);
  settle({
    login,
    days: counts.map((count, i) => ({ date: new Date(start + i * 864e5).toISOString().slice(0, 10), count })),
  });
}

function tell(x, y) {
  // the day under the pointer, and from near the single light
  const r = canvas.getBoundingClientRect(),
    found =
      view && city.scene && flight < 0 && !dive
        ? city.placeAt(view, ((x - r.left) / r.width) * 2 - 1, 1 - ((y - r.top) / r.height) * 2)
        : null,
    i = found?.day ?? -1;
  picked = eye.far < 45 ? -1 : i;
  canvas.style.cursor = i < 0 ? "" : "crosshair";
  if (i < 0) {
    $("tip").hidden = true;
    return;
  }
  tag(eye.far < 110 ? found : { day: i }, x, y);
}
function tag({ day, nth }, x, y) {
  const tip = $("tip"),
    { date, count } = city.year.days[day],
    [red, green, blue] = hueOf(day / max(1, city.scene.last)).map((v) =>
      Math.round(255 * min(1, v * 0.75 + 0.25) ** 0.45),
    );
  tip.hidden = false;
  tip.style.setProperty("--hue", `rgb(${red},${green},${blue})`);
  tip.firstElementChild.textContent = nth
    ? `Contribution ${grouped(nth)} of ${grouped(count)}`
    : count
      ? `${grouped(count)} contribution${count === 1 ? "" : "s"}`
      : "A day off";
  tip.lastElementChild.textContent = new Date(date + "T00:00:00Z").toLocaleDateString("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });
  tip.style.transform = `translate(${clamp(x + 18, 8, innerWidth - tip.offsetWidth - 8)}px, ${clamp(y - tip.offsetHeight - 14, 8, innerHeight - tip.offsetHeight - 8)}px)`;
}

const fingers = new Map();
let spread = 0,
  moved = 0;
canvas.addEventListener("pointerdown", (e) => {
  canvas.setPointerCapture(e.pointerId);
  fingers.set(e.pointerId, [e.clientX, e.clientY]);
  moved = 0;
  idle = 0;
  intro = 1;
  spread = 0;
  if (fall) stop();
  if (dive) arrive();
});
canvas.addEventListener("pointermove", (e) => {
  const was = fingers.get(e.pointerId);
  if (!was) {
    if (e.pointerType === "mouse") tell(e.clientX, e.clientY);
    return;
  }
  idle = 0;
  const dx = e.clientX - was[0],
    dy = e.clientY - was[1];
  fingers.set(e.pointerId, [e.clientX, e.clientY]);
  moved += Math.abs(dx) + Math.abs(dy);
  if (moved > 6) {
    picked = -1;
    $("tip").hidden = true;
    if (flight >= 0) land();
  }
  if (fingers.size === 2) {
    const [a, b] = [...fingers.values()],
      d = hypot(a[0] - b[0], a[1] - b[1]);
    if (spread) zoom(spread / d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
    spread = d;
    return;
  }
  const k = (260 / innerHeight) * clamp(want.far / 90, 0.3, 1);
  want.turn -= dx * k;
  want.up = clamp(want.up + dy * k * 0.7, -9, 84);
});
for (const end of ["pointerup", "pointercancel"])
  canvas.addEventListener(end, (e) => {
    fingers.delete(e.pointerId);
    spread = 0;
    if (end === "pointerup" && moved < 6) tell(e.clientX, e.clientY);
  });
canvas.addEventListener("pointerleave", () => {
  if (!fingers.size) {
    picked = -1;
    $("tip").hidden = true;
  }
});
canvas.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    idle = 0;
    intro = 1;
    if (fall) {
      stop();
      return;
    }
    if (flight >= 0) land();
    if (dive) arrive();
    $("tip").hidden = true;
    zoom(exp(clamp(e.deltaY * (e.deltaMode ? 30 : 1), -120, 120) * 0.0022), e.clientX, e.clientY);
  },
  { passive: false },
);
canvas.addEventListener("dblclick", (e) => {
  if (flight < 0 && !dive) zoom(0.35, e.clientX, e.clientY);
});
addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || panel.open()) return;
  if (fall) stop();
  else if (flight >= 0) land();
  else home();
});
canvas.addEventListener("keydown", (e) => {
  const step = {
    ArrowLeft: ["turn", -6],
    ArrowRight: ["turn", 6],
    ArrowUp: ["up", 4],
    ArrowDown: ["up", -4],
    "+": ["", 0.8],
    "=": ["", 0.8],
    "-": ["", 1.25],
  }[e.key];
  if (!step) return;
  e.preventDefault();
  idle = 0;
  intro = 1;
  if (fall) stop();
  if (flight >= 0) land();
  if (dive) arrive();
  if (step[0]) {
    want[step[0]] += step[1];
    want.up = clamp(want.up, -9, 84);
  } else zoom(step[1], innerWidth / 2, innerHeight / 2);
});
function land() {
  // from the flight back to the hand of the visitor, without a jump
  const [x, y, z] = view.eye;
  fly(-1);
  const far = max(62, hypot(x, y, z - 15));
  Object.assign(eye, {
    turn: (Math.atan2(y, x) * 180) / PI + 90,
    up: clamp((Math.asin(clamp((z - 15) / far, -1, 1)) * 180) / PI, -9, 84),
    far,
    x: 0,
    y: 0,
    aim: 15,
  });
  Object.assign(want, eye, { far: max(130, far) });
}

// ---- what the eye sees now as a picture, drawn by the card in one go, with the words on it ----
async function pictureOf(wide, high, times, type, quality) {
  const { width, height } = canvas,
    sheet = Object.assign(document.createElement("canvas"), { width: wide, height: high }),
    pen = sheet.getContext("2d", { willReadFrequently: true }), // drawn by the processor, which needs every dot back anyway. In an Android emulator the card forgot the city while it drew the letters
    scene = city.scene,
    tall = high > wide, // seen small, in a chat: the small print is larger there and has two lines
    unit = wide / (tall ? 1080 : 1920),
    right = wide / unit - 74,
    low = high / unit - 48,
    k = min(1, city.gl.getParameter(city.gl.MAX_TEXTURE_SIZE) / max(wide, high));
  canvas.width = wide * k;
  canvas.height = high * k;
  for (let i = 1; i <= times; i++)
    city.show(viewOf(wide / high), { time: clock, samples: 4, steps: 110, keep: 1 - 1 / i });
  pen.drawImage(canvas, 0, 0, wide, high);
  if (hypot(...viewOf(wide / high).eye) < 146) {
    // down between the towers there are lit windows behind the words, so it gets darker there: a round shade in the corner, a flat one below
    const foot = low - (tall ? 150 : 60),
      shades = [
        [pen.createRadialGradient(200, 160, 0, 200, 160, 720), 0, 880],
        [pen.createLinearGradient(0, high / unit, 0, foot), foot, high / unit],
      ];
    pen.save();
    pen.scale(unit, unit);
    for (const [shade, top, end] of shades) {
      shade.addColorStop(0, "rgb(11 8 32 / 0.85)");
      shade.addColorStop(0.55, "rgb(11 8 32 / 0.66)");
      shade.addColorStop(1, "rgb(11 8 32 / 0)");
      pen.fillStyle = shade;
      pen.fillRect(0, top, wide / unit, end - top);
    }
    pen.restore();
  }
  pen.lineCap = "round";
  pen.lineJoin = "round";
  const put = (text, x, y, size, thick, colour) => {
    const l = lettering(text, size * min(1, (right - 74) / widthOf(text, size)), thick);
    pen.save();
    pen.scale(unit, unit);
    pen.translate(x, y - l.high);
    pen.strokeStyle = colour;
    pen.shadowColor = "#6fdcff";
    pen.shadowBlur = 24;
    pen.lineWidth = l.thick;
    pen.stroke(new Path2D(l.d));
    pen.restore();
  };
  put(scene.login, 74, 112, 30, 0.095, "#c9f4ff");
  put(grouped(scene.total), 72, 226, 88, 0.07, "#fff");
  put(
    `contribution${scene.total === 1 ? "" : "s"} in ${scene.days} day${scene.days === 1 ? "" : "s"}`,
    74,
    tall ? 284 : 274,
    tall ? 26 : 17,
    0.1,
    "#bfefff",
  );
  put(`${scene.span.first} - ${scene.span.end}`, 74, tall ? low - 46 : low, tall ? 20 : 11, 0.11, "#a9dcf0");
  put(PLACE, tall ? 74 : right - widthOf(PLACE, 11), low, tall ? 24 : 11, 0.11, "#a9dcf0");
  const blob = await new Promise((r) => sheet.toBlob(r, type, quality));
  if (!blob) throw new Error("no picture");
  return new File([blob], `spin-city-${scene.login}${year ? "-" + year : ""}.${type === "image/png" ? "png" : "jpg"}`, {
    type,
  });
}
async function keep() {
  const file = await pictureOf(3840, 2160, 24, "image/png"),
    url = URL.createObjectURL(file),
    a = document.createElement("a");
  a.href = url;
  a.download = file.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

// A flight needs no finger, and a phone that isn't touched goes dark. So the screen is asked to stay on, but only while something flies
let awake = null;
function watch(on) {
  if (on === Boolean(awake)) return;
  if (on) awake = (navigator.wakeLock?.request("screen") ?? Promise.resolve()).catch(() => null);
  else {
    awake.then((lock) => lock?.release());
    awake = null;
  }
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) watch(false);
}); // the browser lets go of it then, and the next picture asks again

function fit() {
  const w = max(1, Math.round(innerWidth * scale)),
    h = max(1, Math.round(innerHeight * scale));
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
}
function turn(now) {
  requestAnimationFrame(turn);
  const long = min(0.1, (now - last) / 1000 || 0.016);
  if (document.hidden) {
    last = now;
    return;
  }
  last = now;
  if (city.gl.isContextLost()) {
    if (away < 8 && (away += long) >= 8) flat("The graphics card doesn't come back, so here is the picture instead.");
    return;
  }
  if (next && fall) stop();
  if (next && dim <= 0.02) {
    city.build(next);
    city.year = next;
    labels(city.scene);
    next = null;
    aim = 1;
    if (eye.far < 90) {
      Object.assign(eye, HERO);
      Object.assign(want, HERO);
    }
    dive = null;
    document.body.classList.remove("diving");
    $("tip").hidden = true;
    document.body.classList.add("ready");
    if (falls) {
      falls = false;
      plunge();
    }
  }
  if (fall || dive || flight >= 0 || (view && hypot(...view.eye) < 146)) city.rooms(); // on the way to a window, or near enough to look into one
  if (city.busy()) {
    // this browser can't draw while it makes the rooms. So nothing moves on, and a flight goes on later where it was
    if (!waits) say(OPENING);
    waits = true;
    return;
  }
  if (waits) say("");
  waits = false;
  clock += calm ? 0 : long;
  dim += clamp(aim - dim, -long * 2.4, long * 1.1);
  if (!city.scene) return;
  if (fall) falling(long);
  else if (dive) {
    dive.time += long;
    if (dive.time > LONG) {
      dive.time = LONG;
      view = viewOf(canvas.width / canvas.height);
      arrive();
    }
  } else if (flight >= 0) {
    flight += long;
    if (flight > 48) {
      fly(-1);
      Object.assign(eye, HERO);
      Object.assign(want, HERO);
      idle = 0;
    }
  } else {
    intro = min(1, intro + long / 6.5);
    idle += long;
    if (!calm && idle > 4 && intro >= 1 && want.far > 120) want.turn += long * 1.5 * min(1, (idle - 4) / 3);
    const k = 1 - exp(-long * 7);
    for (const key of ["turn", "up", "far", "x", "y", "aim"]) eye[key] += (want[key] - eye[key]) * k;
  }
  watch(Boolean(fall) || flight >= 0);
  scale = pace.next(scale, long * 1000, min(devicePixelRatio || 1, 2), Boolean(fall));
  fit();
  const ratio = canvas.width / canvas.height,
    how = { picked, dim: dim * dim, samples: scale > 1.5 ? 2 : 4, steps: scale < 0.8 ? 56 : 84 };
  if (fall?.fresh && fall.time > 1) {
    // what is on the screen in the room: the next round, at the moment when it will begin. That takes as long as another
    // picture, so it waits until the seam is over. The screen is still smaller than a dot
    city.picture(momentOf(fall.coming[0], 0, ratio), { ...how, time: clock + (calm ? 0 : ROUND - fall.time) });
    fall.fresh = false;
  }
  view = viewOf(ratio);
  city.show(view, { ...how, time: clock });
}

// A browser may take the card away at any time, most often from a page in the background. Everything that was on it has to be made again then
const flat = (text) => {
  document.body.classList.add("ready", "flat");
  say(text, true);
};
canvas.addEventListener("webglcontextlost", (e) => {
  away = 0;
  if (++losses < 4) e.preventDefault();
  document.body.classList.add("lost");
  say("The picture is gone. One moment …");
}); // without preventDefault it never comes back: three times are enough
canvas.addEventListener("webglcontextrestored", () => {
  next ??= city.year;
  falls ||= Boolean(fall) && losses < 3;
  dim = 0;
  document.body.classList.remove("flat", "lost");
  say("");
  try {
    city = cityOn(canvas);
  } catch (error) {
    console.error(error);
    city = { gl: city.gl };
    flat("The city can't be drawn here, so here is the picture instead.");
  }
});

$("ask").addEventListener("submit", (e) => {
  e.preventDefault();
  const name = nameOf($("name").value);
  if (name) {
    typed = name;
    $("name").blur();
    visit(name);
  }
});
$("readme").onclick = () => panel.show(typed);
// Whoever has asked the computer for less movement hears first what comes. Then it is their choice, and nothing flies by itself
let warned = !calm;
const moving = (go) => () => {
  if (warned) {
    say("");
    go();
  } else {
    warned = true;
    brief("This moves a lot. Press again if you like that.");
  }
};
$("fly").onclick = moving(() => {
  if (flight >= 0) land();
  else fly(0);
});
$("dive").onclick = () => visitLight();
$("fall").onclick = moving(plunge);
$("keep").onclick = async () => {
  say("Drawing 3840 x 2160 …");
  await new Promise((r) => setTimeout(r, 60));
  try {
    await keep();
    say("");
  } catch (error) {
    console.error(error);
    say("This browser can't make the picture.", true);
  }
};
// A phone sends the picture of this city along with the link. Browsers only allow that for a few seconds after a press, and a slow
// phone may need longer for the picture. Then the picture waits for a second press. Who refuses it even then gets only the link from now on
let packed = null,
  plain = false;
async function pack() {
  const scene = city.scene;
  if (plain || !scene || !navigator.canShare?.({ files: [new File(["-"], "city.jpg", { type: "image/jpeg" })] }))
    return [];
  if (packed?.scene === scene) return packed.files;
  say("Taking a picture …");
  await new Promise((r) => setTimeout(r, 60));
  const files = [await pictureOf(1080, 1350, 8, "image/jpeg", 0.9)];
  packed = { scene, files };
  return files;
}
$("share").onclick = async () => {
  const link = { title: document.title, url: location.href };
  try {
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      const files = await pack().catch((error) => (console.error(error), []));
      say("");
      await navigator.share(files.length ? { ...link, files } : link);
    } else {
      await navigator.clipboard.writeText(link.url);
      brief("The link is copied.");
    }
    packed = null;
  } catch (error) {
    if (error.name === "NotAllowedError" && packed && !packed.waits) {
      packed.waits = true;
      return brief("The picture is ready. Press Share again.");
    }
    if (error.name !== "AbortError") {
      plain ||= Boolean(packed);
      say(link.url, true);
    } // AbortError: closed again
    packed = null;
  }
};

try {
  city = cityOn(canvas);
  const who = nameOf(asked.get("user") ?? ""),
    y = Number(asked.get("year"));
  if (who) visit(who, y >= 2005 && y <= new Date().getUTCFullYear() ? y : null);
  else await sample();
  falls = asked.has("dive") && !calm;
  window.spin = {
    get city() {
      return city;
    },
    plunge,
    falling: () => fall,
    eye,
    want,
    ready: () => Boolean(city.scene),
    at: (t, v) => {
      clock = t;
      Object.assign(eye, v);
      Object.assign(want, v);
      intro = 1;
      dim = aim = 1;
    },
    fly,
    dive: (time) => {
      if (!dive) visitLight();
      if (dive && time !== undefined) dive.time = time;
      return dive;
    },
    zoom,
    tell,
  };
  requestAnimationFrame(turn);
} catch (error) {
  console.error(error);
  flat(
    error instanceof NoGraphics
      ? "This browser shows no WebGL 2, so here is the picture instead."
      : "The city can't be drawn here, so here is the picture instead.",
  );
}
