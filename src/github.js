// Asks GitHub for one year of somebody's contributions, the numbers that everybody can see on their profile.
export class Trouble extends Error {} // something to tell the reader in these words
const NAME = /^[\w-]{1,39}$/;
const QUESTION =
  "query($login:String!,$from:DateTime,$to:DateTime){user(login:$login){login contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}";

// year: a number for that calendar year, nothing for the last 365 days
export async function yearOf(
  login,
  {
    token = "",
    year,
    api = "https://api.github.com/graphql",
    get = fetch,
    today = new Date().toISOString().slice(0, 10),
  } = {},
) {
  if (!NAME.test(login)) throw new Trouble("A name on GitHub has only letters, digits and hyphens.");
  if (!token) throw new Trouble("GitHub shows the contributions only to a program with a token.");
  const span = year ? { from: `${year}-01-01T00:00:00Z`, to: `${year}-12-31T23:59:59Z` } : {};
  const answer = await get(api, {
    method: "POST",
    signal: AbortSignal.timeout(30000),
    headers: { authorization: "Bearer " + token, "content-type": "application/json" },
    body: JSON.stringify({ query: QUESTION, variables: { login, ...span } }),
  });
  if (answer.status === 401) throw new Trouble("GitHub does not accept this token.");
  if (!answer.ok) throw new Trouble(`GitHub answered with an error (${answer.status}). Please try again later.`);
  const { data, errors } = await answer.json(),
    user = data?.user;
  if (errors?.some((e) => e.type === "NOT_FOUND") || user === null)
    throw new Trouble(
      `Nobody on GitHub is called ${login}. Organisations have no contributions of their own, so they get no city.`,
    );
  if (!user || !NAME.test(user.login))
    throw new Trouble(`GitHub did not answer the question: ${errors?.[0]?.message ?? "no reason given"}`);
  // for the year that is still running GitHub also sends the days to come
  const all = user.contributionsCollection.contributionCalendar.weeks
      .flatMap((w) => w.contributionDays)
      .map((d) => ({ date: d.date, count: d.contributionCount }))
      .filter((d) => d.date <= today),
    days = year ? all.filter((d) => d.date.startsWith(year + "-")) : all.slice(-365);
  if (!days.length) throw new Trouble(`GitHub has no days for ${login}${year ? " in " + year : ""}.`);
  return { login: user.login, days };
}
