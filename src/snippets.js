// The lines for a README.
export const PAGE = "https://wesleysmyth.github.io/spin-city/";
export const readmeLines = (user, home, branch, year) => `<a href="${PAGE}?user=${user}${year ? "&year=" + year : ""}">
  <img alt="${year || "My year"} on GitHub as a city above the clouds: every lit window is one contribution" src="https://raw.githubusercontent.com/${home}/${branch}/city.svg" width="100%">
</a>`;
