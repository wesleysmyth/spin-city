// Shares the work among all processor cores: first the rays, row by row, then the smoothing.
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { availableParallelism } from "node:os";
import { fileURLToPath } from "node:url";
import { sceneOf } from "./scene.js";
import { bake } from "./clouds.js";
import { columnsOf } from "./rays.js";
import { cameraOf, cameraFrom, tracer, sheets, findEdges, smooth, joined, PASSES } from "./trace.js";
import { finish } from "./finish.js";

const shared = (Kind, n) => new Kind(new SharedArrayBuffer(n * Kind.BYTES_PER_ELEMENT)),
  plain = ({ see, ...numbers }) => numbers;
// A studio builds the city once and can then take many pictures of it. more: extra rays for those pixels that are not like their neighbours
export function studio(
  year,
  {
    wide = 3840,
    high = Math.round((wide * 9) / 16),
    rays = 2,
    more = 10,
    view = {},
    threads = availableParallelism(),
  } = {},
) {
  const scene = sceneOf(year),
    home = cameraOf(wide, high, view),
    { boxes, masts, ...plan } = scene,
    sheet = sheets(wide, high),
    next = shared(Int32Array, 1),
    spare = shared(Float32Array, wide * high * 3),
    noise = shared(Float32Array, 64 ** 3 * 2);
  noise.set(bake());
  plan.columns = columnsOf(boxes);
  const team = Array.from(
    { length: threads },
    () =>
      new Worker(fileURLToPath(import.meta.url), {
        workerData: { city: true, plan, rays, more, sheet, next, spare, noise },
      }),
  );
  const all = (job) => {
    next[0] = 0;
    return Promise.all(
      team.map(
        (w) =>
          new Promise((done, fail) => {
            const end = (e) => {
                w.off("message", ok);
                fail(e instanceof Error ? e : new Error(`a thread ended with ${e}`));
              },
              ok = () => {
                w.off("error", end);
                w.off("exit", end);
                done();
              };
            w.once("message", ok);
            w.once("error", end);
            w.once("exit", end);
            w.postMessage(job);
          }),
      ),
    );
  };
  return {
    scene,
    home,
    columns: plan.columns,
    wide,
    high,
    // camera: without one it is the whole city. look: { home, indoors, target, picture, now }, see tracer(). The rest is for finish()
    async shoot(camera = home, look = {}, options = {}) {
      await all({ aim: { camera: plain(camera), look: { ...look, home: plain(look.home ?? home) } } });
      if (more) {
        await all({ edges: true });
        await all({ more: true });
      }
      for (let pass = 0; pass < PASSES.length; pass++) {
        await all({ pass });
        sheet[PASSES[pass][0]].set(spare);
      }
      return {
        rgb: finish(joined(sheet), sheet.depth, scene, camera, { now: look.now, air: !look.indoors, ...options }),
        depth: sheet.depth,
        screen: sheet.screen,
        scene,
        camera,
        wide,
        high,
      };
    },
    close: () => Promise.all(team.map((w) => w.terminate())),
  };
}
export async function render(year, { words = true, cars = true, ...options } = {}) {
  const place = studio(year, options);
  try {
    return await place.shoot(place.home, {}, { words, cars });
  } finally {
    await place.close();
  }
}

if (!isMainThread && workerData?.city) {
  const { plan, rays, more, sheet, next, spare, noise } = workerData;
  let row;
  parentPort.on("message", (job) => {
    const { aim, edges, pass } = job;
    if (aim) row = tracer(plan, cameraFrom(aim.camera), noise, aim.look).row;
    for (let y; (y = Atomics.add(next, 0, 1)) < sheet.high;)
      if (aim) row(y, rays, sheet);
      else if (edges) findEdges(sheet, y);
      else if (job.more) row(y, rays, sheet, more);
      else smooth(sheet, sheet[PASSES[pass][0]], spare, y, pass);
    parentPort.postMessage("done");
  });
}
