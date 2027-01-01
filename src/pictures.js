// The two files that come out at the end: the 4K still, and the picture for a README in which the traffic moves.
import { render } from "./render.js";
import { jpegOf } from "./jpeg.js";
import { livingOf } from "./living.js";
import { smaller } from "./resize.js";

export async function picturesOf(year, options) {
  const made = await render(year, { ...options, cars: false }),
    little = smaller(made, Math.min(made.wide, 2560));
  return {
    still: jpegOf(made.rgb, made.wide, made.high, 90),
    living: livingOf(made, jpegOf(little.rgb, little.wide, little.high, 84)),
    lit: made.scene.total,
  };
}
