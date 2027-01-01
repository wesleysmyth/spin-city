#!/usr/bin/env node
// node film.mjs NAME [YEAR] [WIDTH] [3x] [PART/PARTS]   the flight without an end as NAME.mp4 and, for a README, as NAME.webp.
// 3x: three rounds, each of them from another side of the city. At the end of the last one the first one begins.
// It needs ffmpeg and some hours. The single pictures stay in the folder NAME-film: after a break it goes on from there.
// To share the work among machines, give each of them a part: 1/4, 2/4 and so on, and put the pictures into one folder.
import { spawnSync } from "node:child_process";
import { readdirSync } from "node:fs";
import { lifeOf } from "./src/years.js";
import { filmOf } from "./src/film.js";

const args = process.argv.slice(2),
  name = args.shift(),
  share = args
    .find((a) => /^\d+\/\d+$/.test(a))
    ?.split("/")
    .map(Number) ?? [1, 1],
  year = Number(args.find((a) => /^20\d\d$/.test(a))) || undefined,
  rounds = Number(args.find((a) => /^[1-9]x$/.test(a))?.[0] ?? 1),
  wide = Number(args.find((a) => /^\d{3,4}$/.test(a) && Number(a) !== year)) || 1280,
  FRAMES = 360,
  ALL = FRAMES * rounds;
if (!name || share[0] < 1 || share[0] > share[1] || wide % 16) {
  console.log("node film.mjs NAME [YEAR] [WIDTH, a multiple of 16] [3x] [PART/PARTS]");
  process.exit(1);
}
try {
  const city = (await lifeOf(name)).of(year);
  if (!city.days.length) throw new Error(`There are no days for ${name} in ${year}.`);
  const file = name + (year ? "-" + year : "") + (rounds > 1 ? `-${rounds}x` : ""),
    folder = file + "-film";
  let done = 0;
  const { days } = await filmOf(city, folder, {
    wide,
    frames: FRAMES,
    rounds,
    part: share[0] - 1,
    parts: share[1],
    say: (frame, ms) => {
      done++;
      console.log(`picture ${frame} of ${ALL}, ${(ms / 1000).toFixed(1)} s`);
    },
  });
  const there = readdirSync(folder).filter((f) => /^\d{4}\.jpg$/.test(f)).length;
  console.log(`${done} pictures drawn, ${there} of ${ALL} are there. It flies to ${days.join(", ")}.`);
  if (there === ALL)
    for (const [to, ...how] of [
      [
        file + ".mp4",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "slow",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
      ],
      [
        file + ".webp",
        "-vf",
        "fps=15,scale=min(960\\,iw):-2:flags=lanczos,format=yuv420p",
        "-c:v",
        "libwebp",
        "-q:v",
        "50",
        "-compression_level",
        "5",
        "-loop",
        "0",
      ],
    ]) {
      const { status, error } = spawnSync(
        "ffmpeg",
        ["-v", "error", "-y", "-framerate", "30", "-i", `./${folder}/%04d.jpg`, ...how, "./" + to],
        { stdio: "inherit" },
      );
      if (error || status) throw new Error("ffmpeg could not make " + to);
      console.log(to);
    }
} catch (error) {
  console.log(error.message);
  process.exitCode = 1;
}
