// The theme builder's script (built into site/theme-builder.js): the builder itself (ThemeBuilder.svelte), drawn in the
// page's <main> under what the page says about it. theme-presets.js, theme-core.js and theme-link.js come first, as
// plain scripts: the builder uses their sums (HoardThemeCore) and short links (HoardThemeLink).
import { mount } from "svelte";
import "./mascots.js";
import ThemeBuilder from "./ThemeBuilder.svelte";

mount(ThemeBuilder, { target: document.getElementById("main") });
