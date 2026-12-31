// The asset manifest maker's script (built into site/manifest.js): its four steps and the Hoard Ready badge
// (ManifestPage.svelte), drawn in manifest.html's <main> where its <noscript> note is, between the page's head and
// What goes in it. manifest-rules.js and manifest-zip.js, loaded before it, give it HoardManifest.
import { mount } from "svelte";
import "./mascots.js";
import ManifestPage from "./ManifestPage.svelte";

const spot = document.getElementById("maker");
mount(ManifestPage, { target: spot.parentElement, anchor: spot });
spot.remove();
