// Where the page gets a year from: two open services that know CORS and need no token.
const SERVICES = [
    {
      // reads the public profile page, and is the only one that knows all years at once
      address: (login, year) => `https://github-contributions-api.jogruber.de/v4/${login}?y=${year || "last"}`,
      days: (body) => body.contributions,
      nobody: (status) => status === 404,
    },
    {
      // asks GitHub itself, for the days when the first one has trouble; it says 400 to everything, its own troubles as well
      address: (login, year) =>
        `https://github-contributions-api.kawarimidoll.deno.net/${login}.json?flat=true${year ? `&from=${year}-01-01&to=${year}-12-31` : ""}`,
      days: (body) => body.contributions.map(({ date, contributionCount }) => ({ date, count: contributionCount })),
      nobody: (status, body) => status === 400 && /could not resolve to a user/i.test(body?.error),
    },
  ],
  known = new Map(), // promises: "ann 2026" and "ann last" have days, "ann all" has years
  utc = () => new Date().toISOString().slice(0, 10);
export class Trouble extends Error {} // something to tell the reader in these words
export const sure = (login) => {
  if (!/^[\w-]{1,39}$/.test(login)) throw new Trouble("A name on GitHub has only letters, digits and hyphens.");
  return login;
};
export const nameOf = (text) =>
  text
    .trim()
    .replace(/^(https?:\/\/)?(www\.)?github\.com\//i, "")
    .replace(/^@/, "")
    .replace(/[/?#].*$/, "");

export const quiet = ({ days }) => days.reduce((sum, { count }) => sum + count, 0) < days.length; // less than one light a day: often somebody who works where nobody can look

async function ask(services, login, year, { get = fetch, today = utc(), patience = 9000 }) {
  let trouble;
  for (const { address, days, nobody } of services) {
    let status, body;
    try {
      const answer = await get(address(login, year), { signal: AbortSignal.timeout(patience) });
      status = answer.status;
      body = await answer.json().catch((error) => {
        if (answer.ok) throw error;
      });
      if (answer.ok)
        return days(body)
          .filter(
            (d) => /^\d{4}-\d\d-\d\d$/.test(d?.date) && Number.isInteger(d.count) && d.count >= 0 && d.date <= today,
          )
          .sort((a, b) => (a.date < b.date ? -1 : 1))
          .map(({ date, count }) => ({ date, count }));
    } catch {
      trouble ??= "The numbers don't arrive. Is there a connection to the internet?";
    }
    if (nobody(status, body))
      throw new Trouble(
        `Nobody on GitHub is called ${login}. Organisations have no contributions of their own, so they get no city.`,
      );
    trouble ??=
      status === 429
        ? "Too many questions at once. Please try again in a minute."
        : `The numbers don't arrive (${status}). Please try again later.`;
  }
  throw new Trouble(trouble);
}

// one question for everybody who wants to know the same, also while the answer is on its way; what went wrong may be asked again
function once(key, find) {
  if (!known.has(key))
    known.set(
      key,
      find().catch((error) => {
        known.delete(key);
        throw error;
      }),
    );
  return known.get(key);
}
// one year of somebody, or without a year the last 365 days
export async function askYear(login, year, options = {}) {
  const days = await once(`${sure(login).toLowerCase()} ${year || "last"}`, async () => {
    const found = await ask(SERVICES, login, year, options);
    if (!found.length) throw new Trouble(`There are no days for ${login}${year ? ` in ${year}` : ""}.`);
    return found.slice(year ? 0 : -365);
  });
  return { login, days };
}
// The years in which somebody did anything, the latest first. The service has to ask GitHub once for each of them,
// so this is only for somebody who wants to see them. Afterwards their days are known, too.
export async function askYears(login, options = {}) {
  const name = sure(login).toLowerCase();
  return once(name + " all", async () => {
    const years = new Map();
    for (const day of await ask(SERVICES.slice(0, 1), login, "all", { patience: 25000, ...options })) {
      const year = +day.date.slice(0, 4);
      if (!years.has(year)) years.set(year, []);
      years.get(year).push(day);
    }
    for (const [year, days] of years) known.set(`${name} ${year}`, Promise.resolve(days));
    return [...years.keys()].filter((year) => years.get(year).some((d) => d.count)).sort((a, b) => b - a);
  });
}
