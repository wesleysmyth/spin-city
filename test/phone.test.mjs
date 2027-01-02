import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const page = await readFile(new URL("../index.html", import.meta.url), "utf8");
const fields = page.match(/<input[^>]*>/g);

test("the keyboard of a phone leaves a name as it was typed", () => {
  // the keyboard of Android turned "torvalds" into "Torvalds" on Enter, and a rarer name into another word. It only leaves addresses alone:
  // somebody else's city, or "nobody of that name", would be the answer to a name that was typed right
  assert.equal(fields.length, 2);
  for (const field of fields) assert.match(field, /inputmode="url".*autocapitalize="off".*autocorrect="off"/);
});

test("the keyboard of a phone doesn't lie on the field one types into", () => {
  // the field stands at the bottom of the page. Without this, Android only shows it after the first letter
  assert.match(page, /<meta name="viewport" content="[^"]*interactive-widget=resizes-content/);
});
