// What people paste: the workflow, and the lines for a README. The page, the Action and the README of this project all show the same.
export const PAGE = "https://wesleysmyth.github.io/spin-city/";
export const workflow = () => `name: Spin City
on:
  schedule:
    - cron: "41 4 * * *" # every night
  workflow_dispatch:
  push:
    paths: [.github/workflows/city.yml]
permissions:
  contents: write # for the branch "spin-city", which holds the two pictures
concurrency: spin-city # one drawing at a time
jobs:
  city:
    runs-on: ubuntu-latest
    steps:
      - uses: wesleysmyth/spin-city@v1
`;
export const readmeLines = (user, home, branch, year) => `<a href="${PAGE}?user=${user}${year ? "&year=" + year : ""}">
  <img alt="${year || "My year"} on GitHub as a city above the clouds: every lit window is one contribution" src="https://raw.githubusercontent.com/${home}/${branch}/city.svg" width="100%">
</a>`;
