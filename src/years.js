// Where the page gets a year from: an open service that reads the public profile page. It knows CORS and needs no token.
const SOURCE = "https://github-contributions-api.jogruber.de/v4/",
  known = new Map();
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

// everything somebody did on GitHub: { years: [2027, 2026, ...], of(year) } where no year means the last 365 days
export async function lifeOf(login, { get = fetch, today = new Date().toISOString().slice(0, 10) } = {}) {
  const key = sure(login).toLowerCase();
  if (known.has(key)) return known.get(key);
  let answer;
  try {
    answer = await get(SOURCE + login, { signal: AbortSignal.timeout(20000) });
  } catch {
    throw new Trouble("The numbers don't arrive. Is there a connection to the internet?");
  }
  if (answer.status === 404)
    throw new Trouble(
      `Nobody on GitHub is called ${login}. Organisations have no contributions of their own, so they get no city.`,
    );
  if (answer.status === 429) throw new Trouble("Too many questions at once. Please try again in a minute.");
  if (!answer.ok) throw new Trouble(`The numbers don't arrive (${answer.status}). Please try again later.`);
  const days = (await answer.json()).contributions
    .filter((d) => /^\d{4}-\d\d-\d\d$/.test(d?.date) && Number.isInteger(d.count) && d.count >= 0 && d.date <= today)
    .sort((a, b) => (a.date < b.date ? -1 : 1))
    .map(({ date, count }) => ({ date, count }));
  if (!days.length) throw new Trouble(`There are no days for ${login}.`);
  const years = [...new Set(days.filter((d) => d.count).map((d) => +d.date.slice(0, 4)))].reverse(),
    life = {
      login,
      years,
      of: (year) => ({ login, days: year ? days.filter((d) => d.date.startsWith(year + "-")) : days.slice(-365) }),
    };
  known.set(key, life);
  return life;
}
