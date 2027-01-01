// The way onto a profile, with somebody's own name filled in.
import { workflow, readmeLines } from "./snippets.js";
import { sure } from "./years.js";

// GitHub shows a profile from the repository that has its owner's name. Is it there, and what is its branch called? No answer is no reason to stop: then it is "main", as in every new one.
export async function stepsFor(login, { get = fetch } = {}) {
  const own = `${sure(login)}/${login}`;
  let there = null,
    missing = false;
  try {
    const answer = await get(`https://api.github.com/repos/${own}`, { signal: AbortSignal.timeout(8000) });
    missing = answer.status === 404;
    if (answer.ok) there = await answer.json();
  } catch {
    /* as above */
  }
  if (there?.full_name?.toLowerCase() !== own.toLowerCase()) there = null; // an old name leads to where its owner went
  const home = there?.full_name ?? own,
    at = `https://github.com/${home}`,
    branch = encodeURI(there?.default_branch ?? "main");
  return {
    home,
    missing,
    create: `https://github.com/new?name=${login}&owner=${login}`,
    add: `${at}/new/${branch}?filename=.github/workflows/city.yml&value=${encodeURIComponent(workflow())}`,
    edit: `${at}/edit/${branch}/README.md`,
    lines: readmeLines(home.split("/")[0], home, "spin-city"),
  };
}
