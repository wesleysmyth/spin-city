// Draws the endless flight, one picture after the other, into a folder. What is there already stays, so one can stop and go on later.
import { existsSync, mkdirSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { studio } from "./render.js";
import { jpegOf } from "./jpeg.js";
import { windowFor, flightTo, indoorsAt, onScreen } from "./flight.js";
import { Trouble } from "./github.js";

const WORDS = 0.16; // the words at the beginning are gone after this part of the film
export const nameOf = (frame) => `${String(frame).padStart(4, "0")}.jpg`;
// part and parts: to share the work among machines, each of them draws every parts-th picture
export async function filmOf(
  year,
  folder,
  { frames = 360, seconds = 12, wide = 1280, rays = 1, more = 7, threads, part = 0, parts = 1, say = () => {} } = {},
) {
  if (!(parts >= 1 && part >= 0 && part < parts)) throw new Trouble("This film has no such part."); // or it would never end
  mkdirSync(folder, { recursive: true });
  const place = studio(year, { wide, rays, more, ...(threads && { threads }) }),
    { scene, home, columns, high } = place;
  const keep = (frame, rgb) => {
    const file = join(folder, nameOf(frame));
    writeFileSync(file + ".part", jpegOf(rgb, wide, high, 93));
    renameSync(file + ".part", file);
  }; // never half a picture
  try {
    const goal = windowFor(scene, columns, home);
    if (!goal)
      throw new Trouble(
        "In this city no window was found to fly into. A year with more contributions has more of them.",
      );
    const { moment, at, scale, middle } = flightTo(home, goal.pane, goal.screen);
    // the first picture is on the screen in all the others, so every machine needs it
    const first = await place.shoot(undefined, { target: goal.id }),
      rgb = new Uint8Array(new SharedArrayBuffer(first.rgb.length)),
      picture = { rgb, wide, high };
    rgb.set(first.rgb);
    if (part === 0) keep(0, first.rgb);
    for (let frame = part || parts; frame < frames; frame += parts) {
      if (existsSync(join(folder, nameOf(frame)))) continue;
      const began = Date.now(),
        t = frame / frames,
        camera = moment(t),
        indoors = indoorsAt(goal, camera.eye);
      const shot = await place.shoot(
        camera,
        { indoors, target: goal.id, picture, now: t * seconds },
        { words: t < WORDS, lift: { at, scale: scale(t), strong: 1 - t / WORDS } },
      );
      keep(frame, onScreen(shot.rgb, shot.screen, camera, goal.pane, middle, picture));
      say(frame, Date.now() - began);
    }
    return { day: year.days[goal.day].date, closer: scale(1) };
  } finally {
    await place.close();
  }
}
