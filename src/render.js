// Shares the work among all processor cores: first the rays, row by row, then the smoothing.
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { availableParallelism } from "node:os";
import { fileURLToPath } from "node:url";
import { sceneOf } from "./scene.js";
import { bake } from "./clouds.js";
import { columnsOf } from "./rays.js";
import { cameraOf, tracer, sheets, smooth, joined, PASSES } from "./trace.js";
import { finish } from "./finish.js";

const SIZES = { wide: 3840, rays: 4, view: {}, words: true, cars: true };
export async function render(year, options = {}) {
  const { wide, rays, view, words, cars, high = Math.round((wide * 9) / 16), threads = availableParallelism() } = { ...SIZES, ...options };
  const scene = sceneOf(year), camera = cameraOf(wide, high, view), { boxes, masts, ...plan } = scene, sheet = sheets(wide, high), next = new Int32Array(new SharedArrayBuffer(4)), spare = new Float32Array(new SharedArrayBuffer(wide * high * 12)), noise = new Float32Array(new SharedArrayBuffer(64 ** 3 * 8)); noise.set(bake()); plan.columns = columnsOf(boxes);
  const team = Array.from({ length: threads }, () => new Worker(fileURLToPath(import.meta.url), { workerData: { city: true, plan, rays, view, sheet, next, spare, noise } }));
  const all = (job) => { next[0] = 0; return Promise.all(team.map((w) => new Promise((done, fail) => { const end = (e) => { w.off("message", ok); fail(e instanceof Error ? e : new Error(`a thread ended with ${e}`)); }, ok = () => { w.off("error", end); w.off("exit", end); done(); }; w.once("message", ok); w.once("error", end); w.once("exit", end); w.postMessage(job); }))); };
  try { await all({ trace: true }); for (let pass = 0; pass < PASSES.length; pass++) { await all({ pass }); sheet[PASSES[pass][0]].set(spare); } }
  finally { await Promise.all(team.map((w) => w.terminate())); }
  return { rgb: finish(joined(sheet), sheet.depth, scene, camera, { words, cars }), depth: sheet.depth, scene, camera, wide, high };
}

if (!isMainThread && workerData?.city) {
  const { plan, rays, view, sheet, next, spare, noise } = workerData; let row;
  parentPort.on("message", ({ trace, pass }) => {
    if (trace) row ??= tracer(plan, cameraOf(sheet.wide, sheet.high, view), noise).row;
    for (let y; (y = Atomics.add(next, 0, 1)) < sheet.high; ) if (trace) row(y, rays, sheet); else smooth(sheet, sheet[PASSES[pass][0]], spare, y, pass);
    parentPort.postMessage("done");
  });
}
