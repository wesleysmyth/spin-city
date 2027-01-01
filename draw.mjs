#!/usr/bin/env node
// node draw.mjs NAME [YEAR]   draws NAME.jpg (4K) and NAME.svg (for a README) into this folder
import { writeFileSync } from "node:fs";
import { lifeOf } from "./src/years.js";
import { picturesOf } from "./src/pictures.js";
import { grouped } from "./src/scene.js";

const [name, year] = process.argv.slice(2);
if (!name || (year && !/^20\d\d$/.test(year))) {
  console.log("node draw.mjs NAME [YEAR]");
  process.exit(1);
}
try {
  const city = (await lifeOf(name)).of(year && Number(year));
  if (!city.days.length) throw new Error(`There are no days for ${name} in ${year}.`);
  console.log(`Drawing ${city.days.length} days. This takes one to three minutes.`);
  const { still, living, lit } = await picturesOf(city),
    file = name + (year ? "-" + year : "");
  writeFileSync(file + ".jpg", still);
  writeFileSync(file + ".svg", living);
  console.log(`${file}.jpg and ${file}.svg: ${grouped(lit)} lit windows.`);
} catch (error) {
  console.log(error.message);
  process.exitCode = 1;
}
