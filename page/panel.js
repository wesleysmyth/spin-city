// The panel with the two steps that bring a city onto a profile.
import { stepsFor } from "../src/profile.js";
import { nameOf, Trouble } from "../src/years.js";

const $ = (id) => document.getElementById(id);
let asked = 0;
async function fill(login) {
  const mine = ++asked;
  $("steps").hidden = true;
  $("hint").textContent = "Asking GitHub …";
  try {
    const { home, missing, create, add, edit, lines } = await stepsFor(login);
    if (mine !== asked) return; // somebody typed another name meanwhile
    $("home").textContent = home;
    $("missing").hidden = !missing;
    $("create").href = create;
    $("add").href = add;
    $("edit").href = edit;
    $("lines").textContent = lines;
    $("hint").textContent = "";
    $("steps").hidden = false;
  } catch (error) {
    if (mine !== asked) return;
    $("hint").textContent = error instanceof Trouble ? error.message : "Something went wrong here. Please try again.";
    if (!(error instanceof Trouble)) console.error(error);
  }
}
export const open = () => $("profile").open;
// login: the name that the visitor typed. Whoever came by a link looks at somebody else's city, so for them the field stays empty
export function show(login) {
  $("profile").showModal();
  if (login && login !== $("mine").value) {
    $("mine").value = login;
    fill(login);
  }
  (login ? $("title") : $("mine")).focus();
} // with a name there is nothing to type, and a phone would put its keyboard over the steps

$("whose").addEventListener("submit", (e) => {
  e.preventDefault();
  const name = nameOf($("mine").value);
  if (name) {
    $("mine").blur();
    fill(name);
  }
}); // or the keyboard of a phone would lie on the steps
$("shut").onclick = () => $("profile").close();
$("profile").addEventListener("click", (e) => {
  if (e.target === $("profile")) $("profile").close();
}); // next to the panel
$("copy").onclick = async () => {
  const button = $("copy"),
    before = button.textContent;
  try {
    await navigator.clipboard.writeText($("lines").textContent);
    button.textContent = "Copied";
  } catch {
    getSelection().selectAllChildren($("lines"));
    button.textContent = "Selected, please copy";
  }
  setTimeout(() => {
    button.textContent = before;
  }, 2000);
};
