// The drawing of the page without a graphics card: a stand-in writes down what it is asked for, in which order.
import { test } from "node:test";
import assert from "node:assert/strict";
import { cityPixel, roomPixel, overPixel, indoorPixel } from "../page/shaders.js";
import { cityOn, looking } from "../page/live.js";
import { year } from "./years.mjs";

const outputs = (text) => text.match(/\bout vec4 \w+/g) ?? [];

// name: what the card calls itself. background: can programs be made while something else is drawn? signal: has the card come to the fence?
function cardOf({ name = "Apple GPU", background = true } = {}) {
  const calls = [],
    state = { signal: false },
    answers = {
      getExtension: (what) =>
        what === "KHR_parallel_shader_compile" && !background ? null : { COMPLETION_STATUS_KHR: "there?" },
      getParameter: (what) => (what === "RENDERER" || what === undefined ? name : 4096),
      getSyncParameter: () => (state.signal ? "SIGNALED" : "UNSIGNALED"),
      getProgramParameter: () => true,
      getUniformLocation: (_, key) => ({ key }),
      isContextLost: () => false,
    },
    gl = new Proxy(
      {},
      {
        get: (_, key) =>
          /^[A-Z0-9_]+$/.test(key)
            ? key
            : (...what) => {
                calls.push([key, ...what]);
                return answers[key]?.(...what) ?? (/^(create|fence)/.test(key) ? { key, n: calls.length } : null);
              },
      },
    ),
    canvas = { getContext: () => gl, width: 320, height: 180 },
    city = cityOn(canvas);
  city.build({ login: "someone", days: year((i) => i % 9) });
  const near = looking([0, -75, 12], [0, 0, 8], 2, 16 / 9, [0, 0], 0.15),
    show = (times = 1) => {
      for (let i = 0; i < times; i++) city.show({ ...near, lens: 2 }, {});
    },
    during = (act) => {
      const from = calls.length;
      act();
      return calls.slice(from).map(([key]) => key);
    };
  return { calls, state, city, show, during };
}

test("where the rooms are drawn over the city, their program writes one picture, or Windows builds it a second time while everything stands still", () => {
  // Chrome, Edge and Firefox on Windows make a program ready for one output. If it has two, they begin again when it is first drawn with: 12 seconds on a slow machine
  assert.equal(outputs(overPixel).length, 1);
  assert.equal(outputs(indoorPixel).length, 1);
  assert.equal(outputs(roomPixel).length, 2);
  assert.equal(outputs(cityPixel).length, 2); // this one is short, and there while the page is still loading
});

test("both ways of drawing the rooms show the same rooms", () => {
  const light = (text) =>
    text.replace(" layout(location = 1) out vec4 oWay;", "").replace(" oWay = vec4(n * 0.5 + 0.5, rough);", "");
  assert.notEqual(roomPixel, overPixel);
  assert.equal(light(roomPixel), overPixel);
});

test("on Direct3D the rooms come over the finished city and leave its depth and its second picture alone", () => {
  const asks = (name) => {
    const { calls, show } = cardOf({ name });
    show(3);
    const from = calls.length;
    show();
    return calls
      .slice(from)
      .filter(([key]) => key === "drawBuffers")
      .map(([, list]) => list.join());
  };
  assert.deepEqual(asks("ANGLE (NVIDIA, GeForce Direct3D11 vs_5_0 ps_5_0, D3D11)"), [
    "COLOR_ATTACHMENT0,NONE",
    "COLOR_ATTACHMENT0,COLOR_ATTACHMENT1",
  ]);
  assert.deepEqual(asks("Apple GPU"), []); // in one go: a phone pays for every interruption
});

test("a browser without a background makes the rooms only when somebody goes to them, and is asked nothing else until they are there", () => {
  const { calls, state, city, show, during } = cardOf({ background: false }),
    fences = () => calls.filter(([key]) => key === "fenceSync").length;
  city.rooms();
  assert.equal(fences(), 0, "not before the city can be seen");
  show(5);
  assert.equal(fences(), 0, "nobody has asked for the rooms");
  assert.equal(city.busy(), false);
  city.rooms();
  assert.equal(fences(), 2);
  // any other question would wait for the programs, and the whole page with it
  assert.deepEqual(new Set(during(() => assert.equal(city.busy(), true))), new Set(["getSyncParameter"]));
  state.signal = true;
  assert.equal(city.busy(), false);
  city.rooms();
  assert.equal(fences(), 2, "and only once");
  assert.equal(city.doors(), true);
});

test("a browser with a background never waits", () => {
  const { calls, city, show } = cardOf();
  show(5);
  assert.equal(city.busy(), false);
  assert.ok(!calls.some(([key]) => key === "fenceSync"));
});
