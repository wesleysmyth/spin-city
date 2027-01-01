// The GitHub Action. Draws the city and keeps both pictures in a branch of their own. That branch always has a single commit,
// so the repository doesn't grow, although it gets some megabytes of new pictures every night.
import { createHash } from "node:crypto";
import { appendFileSync } from "node:fs";
import { yearOf, Trouble } from "./github.js";
import { picturesOf } from "./pictures.js";
import { readmeLines } from "./snippets.js";
import { grouped } from "./scene.js";

const { env } = process,
  input = (name) => (env["INPUT_" + name.toUpperCase()] || "").trim();
const api = env.GITHUB_API_URL || "https://api.github.com",
  home = env.GITHUB_REPOSITORY,
  token = input("token"),
  branch = input("branch") || "spin-city",
  user = input("user") || home.split("/")[0],
  year = input("year"),
  wide = Number(input("width") || 3840);

async function ask(method, path, body) {
  // null if there is no such thing
  const answer = await fetch(`${api}/repos/${home}${path}`, {
    method,
    signal: AbortSignal.timeout(60000),
    headers: { accept: "application/vnd.github+json", authorization: "Bearer " + token },
    ...(body && { body: JSON.stringify(body) }),
  });
  if (answer.status === 404 && method === "GET") return null;
  if (answer.status === 403)
    throw new Trouble(
      `GitHub does not let this workflow write to ${home}. Does it have "permissions: contents: write"?`,
    );
  if (!answer.ok)
    throw new Trouble(
      `GitHub answered ${answer.status} to ${method} ${path}: ${(await answer.json().catch(() => ({}))).message || "no reason given"}`,
    );
  return answer.json();
}
const nameOf = (bytes) => createHash("sha1").update(`blob ${bytes.length}\0`).update(bytes).digest("hex"); // the name git gives to a file with this content
const NAMES = ["city.svg", "city.jpg"];

try {
  if (!/^[\w][\w./-]*$/.test(branch) || branch.includes(".."))
    throw new Trouble(`"${branch}" can't be the name of a branch.`);
  if (year && !/^20\d\d$/.test(year)) throw new Trouble(`"${year}" is not a year. For example: 2026`);
  if (!Number.isInteger(wide) || wide < 640 || wide > 7680)
    throw new Trouble(`The width is a number from 640 to 7680, not "${input("width")}".`);
  // The branch is replaced as a whole, so nothing in it may be somebody's work: not the main branch, no other files, no history. Look first, draw later.
  if (branch === (await ask("GET", "")).default_branch)
    throw new Trouble(`"${branch}" is the main branch of ${home}. The pictures need a branch of their own.`);
  const tip = async () => (await ask("GET", `/git/ref/heads/${branch}`))?.object.sha,
    old = await tip(),
    last = old && (await ask("GET", `/git/commits/${old}`)),
    there = last ? (await ask("GET", `/git/trees/${last.tree.sha}`)).tree : [];
  const foreign = there.find((file) => file.type !== "blob" || !NAMES.includes(file.path));
  if (foreign)
    throw new Trouble(
      `The branch "${branch}" holds other files, such as ${foreign.path}. Please choose another name for the branch.`,
    );
  if (last && (last.parents.length || !there.length))
    throw new Trouble(
      `The branch "${branch}" was not made by Spin City${last.parents.length ? ": it has a history" : ""}. Please choose another name for the branch.`,
    );

  const city = await yearOf(user, { token, year: year && Number(year), api: api.replace(/\/v3$/, "") + "/graphql" }),
    began = Date.now();
  const { still, living, lit } = await picturesOf(city, { wide }),
    files = { "city.svg": Buffer.from(living), "city.jpg": still };
  console.log(
    `Built ${city.days.length} day${city.days.length === 1 ? "" : "s"} of ${city.login} with ${grouped(lit)} lit window${lit === 1 ? "" : "s"} in ${Math.round((Date.now() - began) / 1000)} seconds.`,
  );

  if (old && NAMES.every((name) => there.some((file) => file.path === name && file.sha === nameOf(files[name]))))
    console.log("Nothing has changed since the last time.");
  else {
    const tree = [];
    for (const name of NAMES)
      tree.push({
        path: name,
        mode: "100644",
        type: "blob",
        sha: (await ask("POST", "/git/blobs", { content: files[name].toString("base64"), encoding: "base64" })).sha,
      });
    const commit = await ask("POST", "/git/commits", {
      message: `The lights of ${city.login}`,
      tree: (await ask("POST", "/git/trees", { tree })).sha,
      parents: [],
    });
    if ((await tip()) !== old)
      throw new Trouble(`Somebody changed the branch "${branch}" during the drawing, so it stays as it is.`);
    if (old) await ask("PATCH", `/git/refs/heads/${branch}`, { sha: commit.sha, force: true });
    else await ask("POST", "/git/refs", { ref: `refs/heads/${branch}`, sha: commit.sha });
  }
  if (env.GITHUB_STEP_SUMMARY)
    appendFileSync(
      env.GITHUB_STEP_SUMMARY,
      `Your city is in the branch \`${branch}\`. These lines show it in a README:\n\n\`\`\`html\n${readmeLines(city.login, home, branch, year)}\n\`\`\`\n`,
    );
} catch (error) {
  if (!(error instanceof Trouble)) throw error;
  console.log("::error::" + error.message.replace(/[%\r\n]/g, encodeURIComponent)); // or a file name with a line break in it could give orders to the runner
  process.exitCode = 1;
}
