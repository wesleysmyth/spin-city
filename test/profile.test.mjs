// The way onto a profile. People paste from three places, and a wrong line there costs them an evening.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { workflow, readmeLines } from "../src/snippets.js";
import { stepsFor } from "../src/profile.js";
const github =
  (status, body = {}) =>
  async (url) => {
    assert.equal(url, "https://api.github.com/repos/ann/ann");
    return { status, ok: status < 400, json: async () => body };
  };

test("the README shows what the page and the Action hand out", () => {
  // nobody would notice that one of them is old
  const readme = readFileSync(new URL("../README.md", import.meta.url), "utf8").replaceAll("\r\n", "\n");
  assert.ok(readme.includes("```yaml\n" + workflow() + "```"));
  assert.ok(readme.includes("```html\n" + readmeLines("YOU", "YOU/YOU", "spin-city") + "\n```"));
});
test("the steps lead to the branch that is really there, and into the file that the workflow listens to", async () => {
  // many profiles are older than the name "main"
  const steps = await stepsFor("ann", { get: github(200, { full_name: "Ann/ann", default_branch: "master" }) }),
    link = new URL(steps.add);
  assert.equal(steps.home, "Ann/ann");
  assert.equal(steps.missing, false);
  assert.equal(link.origin + link.pathname, "https://github.com/Ann/ann/new/master");
  assert.equal(link.searchParams.get("value"), workflow());
  assert.ok(workflow().includes(`paths: [${link.searchParams.get("filename")}]`));
  assert.equal(steps.edit, "https://github.com/Ann/ann/edit/master/README.md");
  assert.equal(steps.lines, readmeLines("Ann", "Ann/ann", "spin-city"));
});
test("without that repository the page says so, but not when GitHub only didn't answer", async () => {
  // it allows 60 questions an hour, and an office shares them
  const none = await stepsFor("ann", { get: github(404) });
  assert.equal(none.missing, true);
  assert.equal(none.create, "https://github.com/new?name=ann&owner=ann");
  assert.ok(none.add.startsWith("https://github.com/ann/ann/new/main?"));
  for (const get of [
    github(403),
    async () => {
      throw new TypeError("no net");
    },
    github(200, { full_name: "somebody/else", default_branch: "x" }),
  ]) {
    const steps = await stepsFor("ann", { get });
    assert.equal(steps.missing, false);
    assert.equal(steps.home, "ann/ann");
    assert.ok(steps.add.startsWith("https://github.com/ann/ann/new/main?"));
  }
});
test("only a name gets into the lines", async () => {
  await assert.rejects(stepsFor('ann"><script>', { get: github(200) }), /only letters/);
});
