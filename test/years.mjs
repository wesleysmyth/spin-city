// made-up years for the tests
export const year = (count, end = "2027-01-01") =>
  Array.from({ length: 365 }, (_, i) => ({
    date: new Date(Date.parse(end) - (364 - i) * 864e5).toISOString().slice(0, 10),
    count: count(i),
  }));
export const lit = (scene, from = 0, to = scene.windows.length) => {
  let n = 0;
  for (let i = from; i < to; i++) n += scene.windows[i] > 0;
  return n;
};
