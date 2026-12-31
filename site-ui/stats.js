// Hoard in numbers' script (built into site/stats.js): the numbers and charts (StatsPage.svelte), drawn at the top of the
// page's <main>, before what the page says about them.
import { mount } from "svelte";
import "./mascots.js";
import StatsPage from "./StatsPage.svelte";

const main = document.getElementById("main");
mount(StatsPage, { target: main, anchor: main.firstElementChild });
