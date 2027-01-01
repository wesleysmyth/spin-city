// Draws the endless flight, one picture after the other, into a folder. What is there already stays, so one can stop and go on later.
import { existsSync, mkdirSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { studio } from "./render.js";
import { cameraOf, FRONT } from "./trace.js";
import { jpegOf } from "./jpeg.js";
import { windowFor, flightTo, indoorsAt, onScreen } from "./flight.js";
import { Trouble } from "./github.js";

const WORDS = 0.16; // the words at the beginning are gone after this part of the film
export const nameOf = (frame) => `${String(frame).padStart(4, "0")}.jpg`;
// seconds, frames: of one round. rounds: how many, each of them from another side of the city. part and parts: to share the work
// among machines, each of them draws every parts-th picture. keep: what happens to a picture that is done
export async function filmOf(
  year,
  folder,
  {
    frames = 360,
    seconds = 12,
    rounds = 1,
    wide = 1280,
    rays = 1,
    more = 7,
    threads,
    part = 0,
    parts = 1,
    say = () => {},
    keep = (frame, rgb, high) => {
      const file = join(folder, nameOf(frame));
      writeFileSync(file + ".part", jpegOf(rgb, wide, high, 93));
      renameSync(file + ".part", file); // never half a picture
    },
  } = {},
) {
  if (!(parts >= 1 && part >= 0 && part < parts)) throw new Trouble("This film has no such part."); // or it would never end
  mkdirSync(folder, { recursive: true });
  const place = studio(year, { wide, rays, more, ...(threads && { threads }) }),
    { scene, columns, high } = place;
  try {
    const flights = Array.from({ length: rounds }, (_, k) => {
      const home = cameraOf(wide, high, { turn: FRONT + (360 * k) / rounds }),
        goal = windowFor(scene, columns, home);
      if (!goal)
        throw new Trouble(
          "In this city no window was found to fly into. A year with more contributions has more of them.",
        );
      return { home, goal, ...flightTo(home, goal.pane, goal.screen) };
    });
    // the first picture of a round is on the screen in the round before, so every machine needs it
    const firsts = [];
    async function first(k) {
      if (!firsts[k]) {
        const { home, goal } = flights[k],
          shot = await place.shoot(home, { home, target: goal.id }),
          rgb = new Uint8Array(new SharedArrayBuffer(shot.rgb.length));
        rgb.set(shot.rgb);
        firsts[k] = { rgb, wide, high };
      }
      return firsts[k];
    }
    for (let frame = part; frame < frames * rounds; frame += parts) {
      if (existsSync(join(folder, nameOf(frame)))) continue;
      const began = Date.now(),
        round = Math.floor(frame / frames),
        t = (frame % frames) / frames,
        { home, goal, moment, at, scale, middle } = flights[round];
      if (!t) keep(frame, (await first(round)).rgb, high);
      else {
        const picture = await first((round + 1) % rounds),
          camera = moment(t),
          indoors = indoorsAt(goal, camera.eye);
        const shot = await place.shoot(
          camera,
          { home, indoors, target: goal.id, picture, now: t * seconds },
          { words: t < WORDS, lift: { at, scale: scale(t), strong: 1 - t / WORDS } },
        );
        keep(frame, onScreen(shot.rgb, shot.screen, camera, goal.pane, middle, picture), high);
      }
      say(frame, Date.now() - began);
    }
    return { days: flights.map(({ goal }) => year.days[goal.day].date), closer: flights[0].scale(1) };
  } finally {
    await place.close();
  }
}
