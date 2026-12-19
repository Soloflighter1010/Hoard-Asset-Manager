// Hoard's website in a theme from the theme builder (theme-builder.html), as an example of what a theme does: the
// site is drawn with the same colours by name as the app (--cave, --gold...), so a theme worn here colours every page
// as it would Hoard. The builder keeps the theme you're making in this browser (localStorage) while "Show Hoard's
// website in it" is on; this script, in each page's head before anything is drawn, puts its colours on the page in
// your computer's dark or light, and a note at the bottom says so, with the way back to Hoard's own colours. Only
// colours (#RRGGBB) and percentages are ever taken from what's kept, set one by one as the page's own custom
// properties; the theme's name is shown as text. Nothing is fetched or sent.
(function () {
  "use strict";
  const KEY = "hoard-site-theme";
  const NAMES = ["cave", "ledge", "stone", "seam", "bone", "dust", "gold", "gold-ink", "gold-text", "warn",
                 "booth", "gumroad", "jinxxy", "payhip", "itch", "local", "ph-l", "ph-s"];
  const SRC = document.currentScript ? document.currentScript.src : location.href;   // (the docs are a folder down)
  const root = document.documentElement, light = window.matchMedia ? matchMedia("(prefers-color-scheme: light)") : null;
  let worn = null, fixed = null;

  // What's kept, checked: {name, dark, light} with only colours and percentages by the names above, else null.
  function kept() {
    let t;
    try { t = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { return null; }
    if (!t || typeof t !== "object" || !t.dark || !t.light) return null;
    // (one mode's: only what's a colour or a percentage, by a name the pages use)
    const mode = m => Object.fromEntries(NAMES.filter(k => typeof m[k] === "string" &&
      (/^#[0-9a-fA-F]{6}$/.test(m[k]) || /^\d{1,3}%$/.test(m[k]))).map(k => [k, m[k]]));
    return { name: typeof t.name === "string" ? t.name.slice(0, 40) : "", dark: mode(t.dark), light: mode(t.light) };
  }
  // Put a theme's colours on the page: in a mode (the builder's, as you change it), or else your computer's.
  function paint() {
    const m = fixed || (light && light.matches ? "light" : "dark");
    for (const k of NAMES) {
      if (worn && worn[m][k]) root.style.setProperty("--" + k, worn[m][k]); else root.style.removeProperty("--" + k);
    }
    root.style.colorScheme = worn ? m : "";
    if (worn) root.dataset.worn = ""; else delete root.dataset.worn;
  }
  // Wear a theme ({name, dark, light}), kept for every page (keep) or on this one alone; null takes it off.
  function wear(theme, mode, keep) {
    worn = theme;
    fixed = mode || null;
    if (keep !== undefined) {
      try { if (keep && theme) localStorage.setItem(KEY, JSON.stringify(theme)); else localStorage.removeItem(KEY); } catch (e) { /* (a browser that keeps nothing: this page alone) */ }
    }
    paint();
    note();
  }
  // The note at the bottom of the page: which theme the site's in, a link to change it, and the way back.
  function note() {
    const was = document.getElementById("wornNote");
    if (!worn || document.body === null || document.body.dataset.builder !== undefined) { if (was) was.remove(); return; }
    if (was) { was.querySelector("b").textContent = worn.name || "your theme"; return; }
    const box = document.createElement("div"), text = document.createElement("span"), name = document.createElement("b"),
      edit = document.createElement("a"), off = document.createElement("button");
    box.id = "wornNote";
    box.className = "worn-note";
    box.setAttribute("role", "status");
    text.append("You're seeing Hoard's website in ", name, ".");
    name.textContent = worn.name || "your theme";
    edit.href = new URL("theme-builder.html", SRC).pathname;
    edit.textContent = "Change it";
    off.type = "button";
    off.textContent = "Back to Hoard's colours";
    off.addEventListener("click", () => wear(null, null, false));
    box.append(text, edit, off);
    document.body.append(box);
  }

  window.HoardSiteTheme = { KEY, wear, kept };
  worn = kept();
  paint();
  if (light) light.addEventListener("change", paint);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", note); else note();
  // another tab (the builder, say) changing what's kept: this page follows
  window.addEventListener("storage", e => { if (e.key === KEY) { worn = kept(); paint(); note(); } });
})();
