// The Action replaces a whole branch. These make sure that it is never the wrong one, and that a night without news costs nothing.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { year } from "./years.mjs";

const sha = (kind, bytes) => createHash("sha1").update(`${kind} ${bytes.length}\0`).update(bytes).digest("hex"),
  TOKEN = "secret-token-of-the-test",
  OURS = ["city.svg", "city.jpg"].map((path) => ({ path, type: "blob", sha: "old" }));
// A stand-in for GitHub with one repository in it, as far as the Action asks for it. `refuse` answers 403 to everything that writes.
async function hub({ branches = {}, refuse = false, rule = "", days = year((i) => i % 7) } = {}) {
  const things = {},
    writes = [],
    asked = [],
    self = { branches, things, writes, asked, days };
  const server = createServer(async (request, response) => {
    let body = "";
    for await (const part of request) body += part;
    const { method, url } = request,
      data = body && JSON.parse(body),
      send = (status, value) => {
        response.writeHead(status, { "content-type": "application/json" });
        response.end(JSON.stringify(value));
      };
    assert.equal(request.headers.authorization, "Bearer " + TOKEN);
    if (url === "/graphql") {
      asked.push(data.variables);
      return send(
        200,
        self.days
          ? {
              data: {
                user: {
                  login: "Ann",
                  contributionsCollection: {
                    contributionCalendar: {
                      weeks: [
                        { contributionDays: self.days.map((d) => ({ date: d.date, contributionCount: d.count })) },
                      ],
                    },
                  },
                },
              },
            }
          : { data: { user: null }, errors: [{ type: "NOT_FOUND" }] },
      );
    }
    if (method !== "GET") {
      if (refuse) return send(403, {});
      writes.push(method + " " + url);
      if (self.meanwhile) {
        self.meanwhile();
        self.meanwhile = null;
      }
    }
    const path = url.replace("/repos/ann/ann", "");
    if (method === "GET" && path === "") return send(200, { default_branch: "main" });
    if (method === "GET" && path.startsWith("/git/ref/heads/")) {
      const commit = branches[path.slice(15)];
      return commit ? send(200, { object: { sha: commit } }) : send(404, {});
    }
    if (method === "GET" && path.startsWith("/git/commits/")) {
      const { tree, parents } = things[path.slice(13)];
      return send(200, { tree: { sha: tree }, parents });
    }
    if (method === "GET" && path.startsWith("/git/trees/")) return send(200, { tree: things[path.slice(11)].tree });
    if (path === "/git/blobs") {
      const bytes = Buffer.from(data.content, data.encoding),
        id = sha("blob", bytes);
      things[id] = bytes;
      return send(201, { sha: id });
    }
    if (path === "/git/trees") {
      const id = sha("tree", Buffer.from(body));
      things[id] = { tree: data.tree };
      return send(201, { sha: id });
    }
    if (path === "/git/commits") {
      const id = sha("commit", Buffer.from(body + writes.length));
      things[id] = data;
      return send(201, { sha: id });
    }
    if (method === "POST" && path === "/git/refs") {
      branches[data.ref.replace("refs/heads/", "")] = data.sha;
      return send(201, {});
    }
    if (method === "PATCH" && rule) return send(422, { message: rule });
    if (method === "PATCH") {
      assert.equal(data.force, true);
      branches[path.slice(16)] = data.sha;
      return send(200, {});
    }
    send(500, {});
  }).listen(0, "127.0.0.1");
  await new Promise((ready) => server.once("listening", ready));
  self.run = async (inputs = {}) => {
    const folder = mkdtempSync(join(tmpdir(), "city-")),
      summary = join(folder, "summary.md");
    writeFileSync(summary, "");
    const child = spawn(process.execPath, [fileURLToPath(new URL("../src/action.js", import.meta.url))], {
      env: {
        PATH: process.env.PATH,
        SystemRoot: process.env.SystemRoot,
        GITHUB_API_URL: `http://127.0.0.1:${server.address().port}`,
        GITHUB_REPOSITORY: "ann/ann",
        GITHUB_STEP_SUMMARY: summary,
        INPUT_USER: "ann",
        INPUT_BRANCH: "spin-city",
        INPUT_WIDTH: "640",
        INPUT_TOKEN: TOKEN,
        ...inputs,
      },
    });
    let said = "";
    child.stdout.on("data", (d) => {
      said += d;
    });
    child.stderr.on("data", (d) => {
      said += d;
    });
    const code = await new Promise((done) => child.on("close", done)),
      written = readFileSync(summary, "utf8");
    rmSync(folder, { recursive: true });
    assert.ok(!said.includes(TOKEN) && !written.includes(TOKEN));
    return { code, said, summary: written };
  };
  self.close = () => server.close();
  return self;
}

test("it puts both pictures into a branch of their own with a single commit, and a night without news writes nothing", async () => {
  const github = await hub();
  try {
    const first = await github.run();
    assert.equal(first.code, 0, first.said);
    assert.match(first.said, /^Built 365 days of Ann with 1,092 lit windows in \d+ seconds\./);
    const commit = github.things[github.branches["spin-city"]],
      files = github.things[commit.tree].tree;
    assert.deepEqual(commit.parents, []); // otherwise a year of nights would be gigabytes of history
    assert.deepEqual(
      files.map((f) => f.path),
      ["city.svg", "city.jpg"],
    );
    assert.match(
      github.things[files[0].sha].toString(),
      /^<svg .*The year of Ann on GitHub.*1,092 contributions.*<\/svg>\n$/s,
    );
    assert.deepEqual([...github.things[files[1].sha].subarray(0, 2)], [0xff, 0xd8]);
    assert.match(first.summary, /<a href="https:\/\/wesleysmyth\.github\.io\/spin-city\/\?user=Ann">/);
    assert.match(first.summary, /src="https:\/\/raw\.githubusercontent\.com\/ann\/ann\/spin-city\/city\.svg"/);
    const before = github.branches["spin-city"],
      writes = github.writes.length,
      second = await github.run();
    assert.match(second.said, /Nothing has changed/);
    assert.equal(github.writes.length, writes);
    assert.equal(github.branches["spin-city"], before);
  } finally {
    github.close();
  }
});
test("it never touches a branch with somebody's work in it, and finds out before it draws", async () => {
  const before = { main: "m1", docs: "d1", folder: "f1", grown: "g1", empty: "e1" },
    github = await hub({ branches: { ...before } });
  try {
    Object.assign(github.things, {
      g1: { tree: "ours", parents: [{ sha: "g0" }] },
      e1: { tree: "none", parents: [] },
      ours: { tree: OURS },
      none: { tree: [] },
    }); // the newest commit looks like ours, but work lies behind it; and a branch that somebody has just begun
    github.things.d1 = { tree: "t1", parents: [] };
    github.things.t1 = {
      tree: [
        { path: "city.svg", type: "blob", sha: "x" },
        { path: "thesis\n::set-env::.md", type: "blob", sha: "y" },
      ],
    };
    github.things.f1 = { tree: "t2", parents: [] };
    github.things.t2 = { tree: [{ path: "city.svg", type: "tree", sha: "z" }] };
    const all = await Promise.all(
        ["main", "docs", "folder", "../main", "grown", "empty"].map((b) => github.run({ INPUT_BRANCH: b })),
      ),
      [main, docs, folder, odd, grown, empty] = all;
    assert.match(main.said, /main branch of ann\/ann/);
    assert.match(docs.said, /^::error::[^\n]*holds other files, such as thesis%0A::set-env::\.md[^\n]*\n$/);
    assert.match(folder.said, /holds other files/);
    assert.match(odd.said, /can't be the name of a branch/);
    assert.match(grown.said, /not made by Spin City: it has a history/);
    assert.match(empty.said, /not made by Spin City\./);
    assert.deepEqual(
      all.map((r) => r.code),
      [1, 1, 1, 1, 1, 1],
    );
    assert.deepEqual(github.writes, []);
    assert.deepEqual(github.asked, []);
    assert.deepEqual(github.branches, before);
  } finally {
    github.close();
  }
});
test("a push during the drawing wins", async () => {
  // drawing takes minutes, enough for somebody to put something of their own there
  const github = await hub({ branches: { "spin-city": "c1" } }),
    fresh = await hub();
  try {
    Object.assign(github.things, { c1: { tree: "ours", parents: [] }, ours: { tree: OURS } });
    github.meanwhile = () => {
      github.branches["spin-city"] = "theirs";
    };
    fresh.meanwhile = () => {
      fresh.branches["spin-city"] = "theirs";
    };
    for (const { code, said } of await Promise.all([github.run(), fresh.run()])) {
      assert.equal(code, 1);
      assert.match(said, /::error::Somebody changed the branch "spin-city" during the drawing/);
    }
    for (const { branches, writes } of [github, fresh]) {
      assert.equal(branches["spin-city"], "theirs");
      assert.ok(writes.every((w) => !w.includes("/refs")));
    }
  } finally {
    github.close();
    fresh.close();
  }
});
test("what goes wrong is said in one sentence", async () => {
  const closed = await hub({ refuse: true }),
    nobody = await hub(),
    ruled = await hub({ rule: "Cannot force-push to this branch", branches: { "spin-city": "c1" } });
  nobody.days = null;
  Object.assign(ruled.things, { c1: { tree: "ours", parents: [] }, ours: { tree: OURS } });
  try {
    const [a, b, c, d, e] = await Promise.all([
      closed.run(),
      nobody.run(),
      ruled.run(),
      nobody.run({ INPUT_YEAR: "last" }),
      nobody.run({ INPUT_WIDTH: "99999" }),
    ]);
    assert.match(a.said, /::error::.*permissions: contents: write/);
    assert.match(b.said, /^::error::Nobody on GitHub is called ann\. Organisations/);
    assert.match(c.said, /::error::GitHub answered 422 .*Cannot force-push to this branch/);
    assert.match(d.said, /"last" is not a year/);
    assert.match(e.said, /from 640 to 7680/);
    assert.deepEqual(
      [a, b, c, d, e].map((r) => r.code),
      [1, 1, 1, 1, 1],
    );
  } finally {
    closed.close();
    nobody.close();
    ruled.close();
  }
});
test("a calendar year asks for exactly that year", async () => {
  const github = await hub({ refuse: true, days: year((i) => i % 3, "2025-12-31") });
  try {
    const { said } = await github.run({ INPUT_YEAR: "2025" });
    assert.match(said, /^Built 365 days of Ann/);
    assert.deepEqual(
      github.asked.map(({ from, to }) => [from, to]),
      [["2025-01-01T00:00:00Z", "2025-12-31T23:59:59Z"]],
    );
  } finally {
    github.close();
  }
});
