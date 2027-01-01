// How sharp the live page draws. Simulated cards, as nobody has all of them on the desk.
import { test } from "node:test";
import assert from "node:assert/strict";
import { paceOf } from "../page/pace.js";
// cost(scale, second): milliseconds for one picture. The screen shows one only every 1/60 s
const run = (cost, { best = 2, seconds = 20, diving = () => false } = {}) => {
  const pace = paceOf();
  let scale = best,
    now = 0;
  const log = [];
  while (now < seconds * 1000) {
    const ms = Math.ceil(cost(scale, now / 1000) / 16.67) * 16.67;
    now += ms;
    scale = pace.next(scale, ms, best, diving(now / 1000));
    log.push({ now: now / 1000, scale, ms });
  }
  return log;
};
const late = (log, from) => log.filter((l) => l.now > from),
  rate = (log) => log.length / (log.at(-1).now - log[0].now);

test("a quick card keeps the full size", () => assert.ok(run((s) => 2 + 3 * s * s).every((l) => l.scale === 2)));
test("a card that is slow because of the many pixels gets fewer, until it is smooth, but not fewer than it needs", () => {
  const log = run((s) => 4 + 9 * s * s),
    end = late(log, 8);
  assert.ok(rate(end) > 55, `${rate(end)} pictures a second`);
  assert.ok(end.at(-1).scale > 0.75 && end.at(-1).scale < 1.2, String(end.at(-1).scale)); // 1.18 would just do
});
test("where smaller pictures come no faster, the page stays sharp", () => {
  // the brake is somewhere else then: a slow processor, a remote screen
  const end = late(
    run(() => 30),
    10,
  );
  assert.ok(
    end.every((l) => l.scale === 2),
    String(end.at(-1).scale),
  );
});
test("one long stall, as while a program gets ready, doesn't cost any sharpness", () =>
  assert.ok(run((s, t) => (t > 3 && t < 3.05 ? 1200 : 9)).every((l) => l.scale === 2)));
test("in a dive, where the view gets heavier all the time, it never goes back to a size that was too slow", () => {
  const log = run((s, t) => 4 + (3 + t) * s * s, { seconds: 12, diving: () => true });
  for (let i = 1; i < log.length; i++) assert.ok(log[i].scale <= log[i - 1].scale);
  assert.ok(rate(late(log, 8)) > 40, String(rate(late(log, 8))));
  assert.ok(log.at(-1).scale >= 0.9);
});
test("a screen that is slower than the page thinks it needs doesn't make it jump to and fro", () => {
  const scales = new Set(
    late(
      run((s) => 20 + 2 * s * s),
      12,
    ).map((l) => l.scale),
  );
  assert.ok(scales.size <= 2, [...scales].join());
});
test("after a dive the city gets its sharpness back, and a card that can't do more is asked only a few times", () => {
  const back = run((s, t) => (t < 10 ? 6 + 9 * s * s : 3 + 3 * s * s), { seconds: 40, diving: (t) => t < 10 });
  assert.ok(back.find((l) => l.now > 9.9).scale < 1.3);
  assert.ok(back.at(-1).scale > 1.8, String(back.at(-1).scale));
  const weak = run((s) => 4 + 9 * s * s, { seconds: 120 }),
    changes = late(weak, 60).filter((l, i, all) => i && l.scale !== all[i - 1].scale).length;
  assert.equal(changes, 0);
  assert.ok(rate(late(weak, 60)) > 58);
});
