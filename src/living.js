// The picture that lives in a README: the ray-traced still inside an SVG, and over it everything that moves.
// The tracer knows how far away every pixel is, so the traffic disappears behind the towers it passes.
import { dice, grouped, LANES, laneAt, flow, TAU, OUT, EDGE, CORE, RISE } from "./scene.js";
const { round, ceil, min, hypot } = Math,
  WIDE = 1600;
const short = (v) => String(round(v * 10) / 10),
  escaped = (t) => t.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

export function livingOf({ depth, scene, camera }, jpeg) {
  const k = WIDE / camera.wide,
    high = round(camera.high * k),
    roll = dice(scene.login + " motion");
  const spot = (p) => {
    const [x, y, far, deep] = camera.see(p);
    return {
      x: x * k,
      y: y * k,
      far,
      deep,
      seen:
        deep > 1 &&
        !(
          depth[
            round(min(camera.high - 1, Math.max(0, y))) * camera.wide + round(min(camera.wide - 1, Math.max(0, x)))
          ] <
          far - 0.8
        ),
    };
  };
  const line = (points) => "M" + points.map((p) => `${short(p.x)} ${short(p.y)}`).join("L");

  // a narrow band around those parts of a way that one can see
  const band = (spots, half) => {
    let d = "",
      run = [];
    const close = () => {
      if (run.length > 1) {
        const sides = run.map((p, i) => {
            const a = run[Math.max(0, i - 1)],
              b = run[min(run.length - 1, i + 1)],
              l = hypot(b.x - a.x, b.y - a.y) || 1,
              nx = (-(b.y - a.y) / l) * half,
              ny = ((b.x - a.x) / l) * half;
            return [
              { x: p.x + nx, y: p.y + ny },
              { x: p.x - nx, y: p.y - ny },
            ];
          }),
          thin = sides.filter((_, i) => i % 4 === 0 || i === sides.length - 1);
        d += line([...thin.map((s) => s[0]), ...thin.map((s) => s[1]).reverse()]) + "Z";
      }
      run = [];
    };
    for (const p of spots)
      if (p.seen) run.push(p);
      else close();
    close();
    return d;
  };

  let defs = "",
    moving = "";
  LANES.forEach((lane, n) =>
    [1, -1].forEach((way) => {
      const id = `l${n}${way > 0 ? "a" : "b"}`,
        many = 1440,
        spots = Array.from({ length: many + 1 }, (_, i) => spot(laneAt(lane, (way * i * TAU) / many, way))),
        seen = band(spots, 4);
      if (!seen) return;
      // equal steps in the world are unequal steps in the picture: near ones are long
      const drawn = spots.filter((_, i) => i % 12 === 0),
        far = [0];
      for (let i = 1; i < drawn.length; i++)
        far.push(far[i - 1] + hypot(drawn[i].x - drawn[i - 1].x, drawn[i].y - drawn[i - 1].y));
      const stops = Array.from({ length: 25 }, (_, i) => i / 24),
        keys = stops.map((t) => (far[round(t * (drawn.length - 1))] / far.at(-1)).toFixed(4)).join(";"),
        times = stops.map((t) => t.toFixed(4)).join(";"),
        sizes = stops.map((t) => (215 / drawn[round(t * (drawn.length - 1))].far).toFixed(2)).join(";");
      defs += `<path id="${id}" d="${line(drawn)}"/><clipPath id="c${id}"><path d="${seen}"/></clipPath>`;
      const time = round(lane.r * (0.62 + 0.1 * n)),
        motion = (from) =>
          `<animateTransform attributeName="transform" type="scale" dur="${time}s" begin="-${from}s" repeatCount="indefinite" keyTimes="${times}" values="${sizes}"/><animateMotion dur="${time}s" begin="-${from}s" repeatCount="indefinite" rotate="auto" calcMode="linear" keyTimes="${times}" keyPoints="${keys}"><mpath href="#${id}"/></animateMotion>`;
      let cars = "";
      for (let i = 0; i < lane.many / 2; i++)
        cars += `<use href="#${way > 0 ? "r" : "w"}${1 + (i % 2)}">${motion((roll() * time).toFixed(1))}</use>`;
      moving += `<g clip-path="url(#c${id})">${cars}</g>`;
    }),
  );

  // the stream: bright drops run down the strands
  const level = (r) => (r > OUT ? 0 : ceil((OUT - r) / 8) * RISE) + 0.25,
    strand = (side) => {
      const way = [];
      for (let r = 27; r <= EDGE; r += 0.5) way.push(spot([...flow(r, side), level(r)]));
      for (let d = 0; d < 1; d += 0.03)
        way.push(spot([...flow(EDGE + 0.4 + 2.4 * d ** 0.6, side * (1 + d * 0.5)), -60 * d ** 1.4]));
      return way;
    },
    wet = band(strand(0), 16);
  if (wet) {
    defs += `<clipPath id="cs"><path d="${wet}"/></clipPath>`;
    moving += `<g clip-path="url(#cs)" fill="none" stroke-linecap="round">${[-1.2, -0.75, -0.35, 0, 0.3, 0.7, 1.15].map((side, i) => `<path class="s" style="animation-duration:${short(2.6 + roll() * 2.2)}s;animation-delay:-${short(roll() * 5)}s" stroke="${i % 2 ? "#e9ffff" : "#8feaff"}" stroke-width="${i % 2 ? 1.1 : 0.8}" stroke-dasharray="${short(5 + roll() * 9)} ${short(28 + roll() * 30)}" pathLength="1000" d="${line(strand(side).filter((p) => p.seen))}"/>`).join("")}</g>`;
  }

  // pulses that climb the beam, and the lamps on the masts
  const low = spot([0, 0, CORE + 12]),
    top = spot([0, 0, CORE + 150]);
  moving += `<g fill="url(#p)">${[0, 1, 2, 3].map((i) => `<ellipse class="b" cx="${short(low.x)}" cy="0" rx="9" ry="46" style="--a:${short(low.y)}px;--b:${short(Math.max(-60, top.y))}px;animation-delay:-${short(i * 1.7)}s"/>`).join("")}</g>`;
  const lamps = scene.masts.map(([x, y, z]) => spot([x, y, z + 0.2])).filter((p) => p.seen),
    groups = Array.from({ length: 7 }, () => []);
  lamps.forEach((p) => groups[round(roll() * 6)].push(p));
  moving += groups
    .map((g, i) =>
      g.length
        ? `<g class="l" style="animation-delay:-${short(i * 0.53)}s">${g.map((p) => `<use href="#m" x="${short(p.x)}" y="${short(p.y)}"/>`).join("")}</g>`
        : "",
    )
    .join("");

  const title = `The year of ${scene.login} on GitHub as a city above the clouds: ${grouped(scene.total)} contribution${scene.total === 1 ? "" : "s"}, every lit window is one`;
  const car = (id, hue, glow, long) =>
      `<g id="${id}"><path d="M-${long} 0H1" stroke="url(#${hue})" stroke-width="2.6" opacity=".35"/><path d="M-${long} 0H0" stroke="url(#${hue})" stroke-width="1.1"/><circle r="1.1" fill="${glow}"/></g>`,
    tail = (id, hue, long) =>
      `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="-${long}" x2="0"><stop stop-color="${hue}" stop-opacity="0"/><stop offset="1" stop-color="${hue}"/></linearGradient>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${WIDE} ${high}" width="${WIDE}" height="${high}" role="img"><title>${escaped(title)}</title>
<style>.s{animation:s linear infinite}@keyframes s{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}.b{animation:b 6.8s linear infinite}@keyframes b{from{transform:translateY(var(--a));opacity:0}12%{opacity:.85}to{transform:translateY(var(--b));opacity:0}}.l{animation:l 3.7s ease-in-out infinite}@keyframes l{0%,55%,100%{opacity:0}18%,30%{opacity:1}}@media (prefers-reduced-motion:reduce){.m{display:none}}</style>
<defs>${tail("rt", "#ff5a3c", 22)}${tail("wt", "#d8f2ff", 22)}${car("r1", "rt", "#ffc9b8", 22)}${car("r2", "rt", "#ffb9a0", 13)}${car("w1", "wt", "#ffffff", 20)}${car("w2", "wt", "#f2fbff", 11)}<radialGradient id="p"><stop stop-color="#fff" stop-opacity=".95"/><stop offset=".35" stop-color="#9ff0ff" stop-opacity=".55"/><stop offset="1" stop-color="#5fd8ff" stop-opacity="0"/></radialGradient><radialGradient id="o"><stop stop-color="#fff"/><stop offset=".25" stop-color="#ff6a4d" stop-opacity=".9"/><stop offset="1" stop-color="#ff2a10" stop-opacity="0"/></radialGradient><circle id="m" r="3.4" fill="url(#o)"/>${defs}</defs>
<image width="${WIDE}" height="${high}" href="data:image/jpeg;base64,${Buffer.from(jpeg).toString("base64")}"/>
<g class="m">${moving}</g></svg>
`;
}
