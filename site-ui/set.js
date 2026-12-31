// The set page's script (built into site/set.js): the set viewer and Make a set (SetPage.svelte), drawn in the page's
// <main>. The set is read from the page's link, after its "#" (set-core.js), so a new one there is read afresh.
import { mount } from "svelte";
import "./mascots.js";
import SetPage from "./SetPage.svelte";

const main = document.getElementById("main");
mount(SetPage, { target: main });
window.addEventListener("hashchange", () => location.reload());
