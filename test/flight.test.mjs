// The film has no cut: it ends with the picture it begins with. That only holds if the camera does exactly what the sums say.
import { test } from "node:test";
import assert from "node:assert/strict";
import { sceneOf, KIND } from "../src/scene.js";
import { columnsOf } from "../src/rays.js";
import { cameraOf, tracer, sheets } from "../src/trace.js";
import { bake } from "../src/clouds.js";
import { windowFor, windowOf, flightTo, inRoom, indoorsAt, onScreen } from "../src/flight.js";
import { roomsWith, WIDE, HIGH } from "../src/room.js";
import { chance } from "../src/surface.js";
import { year } from "./years.mjs";
const scene = sceneOf({ login: "someone", days: year((i) => (i * 37) % 90) }),
  columns = columnsOf(scene.boxes),
  home = cameraOf(1600, 900),
  goal = windowFor(scene, columns, home),
  flight = flightTo(home, goal.pane, goal.screen),
  near = (a, b, far = 1e-6) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < far, `${a} is not ${b}`));
const onGlass = (x, y) => {
  const { pane } = goal,
    k = pane.high;
  return flight.middle.map((v, i) => v + pane.right[i] * x * WIDE * k + (i === 2 ? y * HIGH * k : 0));
};

test("it begins with the whole city, and at the end the screen fills the picture from corner to corner", () => {
  const first = flight.moment(0),
    last = flight.moment(1);
  for (const key of ["eye", "back", "right", "over"]) near(first[key], home[key]);
  near(last.see(onGlass(-1, 1)).slice(0, 2), [0, 0], 1e-3);
  near(last.see(onGlass(1, -1)).slice(0, 2), [1600, 900], 1e-3);
});
test("the place it flies to never moves in the picture, and lies on the screen where it lies in the city", () => {
  for (let t = 0; t <= 1; t += 0.05) near(flight.moment(t).see(flight.aim).slice(0, 2), flight.at, 1e-4);
  const d = flight.aim.map((v, i) => v - flight.middle[i]),
    k = goal.pane.high;
  near(
    [d[0] * goal.pane.right[0] + d[1] * goal.pane.right[1], d[2]],
    [((2 * flight.at[0]) / 1600 - 1) * WIDE * k, (1 - (2 * flight.at[1]) / 900) * HIGH * k],
    1e-6,
  );
});
test("it goes through the glass of a lit window in which somebody waves, and not through a wall", () => {
  const box = scene.boxes[goal.q],
    who = roomsWith(chance).host(goal.id).guest(goal.id, goal.pane.like);
  assert.equal(box.kind, KIND.tower);
  assert.ok(scene.windows[goal.id] > 0);
  assert.ok(who.who === 1 && who.waves && who.open && !who.cat);
  near(who.screen, goal.screen);
  let before = null,
    through = 0;
  for (let t = 0; t <= 1; t += 1 / 2000) {
    const at = inRoom(goal.pane, flight.moment(t).eye);
    if (before && before[2] <= 0 && at[2] > 0) {
      through++;
      assert.ok(at[0] > 0 && at[0] < goal.pane.like && at[1] > 0 && at[1] < 1, at.join());
    }
    before = at;
  }
  assert.equal(through, 1);
  assert.ok(before[2] < goal.screen[2]);
});
test("laid over the last picture, the first one is there again, pixel for pixel", () => {
  const wide = 160,
    high = 90,
    small = cameraOf(wide, high),
    way = flightTo(small, goal.pane, goal.screen),
    rgb = Uint8Array.from({ length: wide * high * 3 }, (_, i) => (i * 7919) % 251),
    out = onScreen(
      new Uint8Array(rgb.length),
      new Float32Array(wide * high).fill(1),
      way.moment(1),
      goal.pane,
      way.middle,
      { rgb, wide, high },
    );
  let worst = 0;
  for (let i = 0; i < rgb.length; i++) worst = Math.max(worst, Math.abs(out[i] - rgb[i]));
  assert.ok(worst <= 1, `off by ${worst}`);
});
test("a quiet year has such a window, too", () => {
  for (const every of [5, 11, 23]) {
    const quiet = sceneOf({ login: "someone", days: year((i) => (i % every ? 0 : 1 + (i % 3))) });
    assert.ok(windowFor(quiet, columnsOf(quiet.boxes), home), `one day in ${every}`);
  }
});
test("in a quiet year most of the few lights are where one can see them from the front", () => {
  const quiet = sceneOf({ login: "someone", days: year((i) => (i % 24 ? 0 : 1)) }),
    columns = columnsOf(quiet.boxes);
  let all = 0,
    seen = 0;
  quiet.boxes.forEach((b, q) => {
    if (b.kind === KIND.tower)
      b.cols.forEach((n, face) => {
        const from = columns.FIRST[columns.FACES[q] + face];
        for (let id = from; id < from + n * b.rows; id++)
          if (quiet.windows[id]) {
            all++;
            if (windowOf(b, face, n, 0, 0).normal[1] < 0) seen++;
          }
      });
  });
  assert.equal(all, 16);
  assert.ok(seen >= 12, `only ${seen} of ${all}`);
});
test("nobody changes places while the eye comes through the glass", () => {
  const wide = 160,
    high = 90,
    small = cameraOf(wide, high),
    way = flightTo(small, goal.pane, goal.screen),
    noise = bake();
  let t = 0;
  while (!indoorsAt(goal, way.moment(t).eye)) t += 1e-5;
  const shot = (camera, indoors) => {
      const s = sheets(wide, high),
        { row } = tracer({ ...scene, columns }, camera, noise, { home: small, target: goal.id, indoors });
      for (let y = 0; y < high; y++) row(y, 1, s);
      return s.sharp;
    },
    apart = (a, b) => {
      let off = 0,
        all = 0;
      for (let i = 0; i < a.length; i++) {
        off += Math.abs(a[i] - b[i]);
        all += Math.abs(a[i]);
      }
      return off / all;
    };
  // the last picture of the city and the first one of the room are the same, if they are taken from the same place
  const here = way.moment(t),
    jump = apart(shot(here, null), shot(here, indoorsAt(goal, here.eye)));
  assert.ok(jump < 0.05, `${(100 * jump).toFixed(1)}% is different`);
  // and on the way through there is never one that fits to neither side: a ray that starts too close to the glass would miss it
  let was = null;
  for (let k = -2; k <= 12; k++) {
    const c = way.moment(t + k * 7e-4),
      now = shot(c, indoorsAt(goal, c.eye));
    if (was) {
      const d = apart(was, now);
      assert.ok(d < 0.3, `step ${k}: ${(100 * d).toFixed(0)}% is different`);
    }
    was = now;
  }
  assert.ok(inRoom(goal.pane, way.moment(t + 12 * 7e-4).eye)[2] > 0);
});
