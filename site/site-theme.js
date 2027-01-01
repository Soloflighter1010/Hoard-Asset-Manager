// Hoard's website in a theme from the theme builder (theme-builder.html), as an example of what a theme does: the
// site is drawn with the same colours by name as the app (--cave, --gold...), so a theme worn here colours every page
// as it would Hoard. The builder keeps the theme you're making in this browser (localStorage) while "Show Hoard's
// website in it" is on; this script, in each page's head before anything is drawn, puts its colours on the page in
// your computer's dark or light, and a note at the bottom says so, with the way back to Hoard's own colours. Only
// colours (#RRGGBB) and percentages are ever taken from what's kept, set one by one as the page's own custom
// properties; the theme's name is shown as text. Nothing is fetched or sent.
// Being in every page's head, it also offers a page that's in your browser's language in that language (the end).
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
    edit.href = new URL((root.dataset.folder || "") + "theme-builder.html", SRC).pathname;   // (in the page's language)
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

// The page in your language, offered: on a page in English that's also in the first language your browser asks for (its
// head says which it's in: <link rel="alternate">), a line at the top says so in that language, with the link to it
// (what's after the "#" too: a shared set's or theme's link opens it there). Closed, it stays closed on every page.
// The page never goes there on its own.
(function () {
  "use strict";
  const KEY = "hoard-site-english";   // "1" once it's been closed
  const OFFER = { "ja": ["このページは日本語でも読めます。", "日本語で見る", "閉じる"],
                  "ko": ["이 페이지는 한국어로도 볼 수 있어요.", "한국어로 보기", "닫기"],
                  "pt-BR": ["Esta página também está em português.", "Ver em português", "Fechar"] };
  // Draw the line, when there's a page to offer.
  function offer() {
    const wants = String((navigator.languages && navigator.languages[0]) || navigator.language || "").toLowerCase().split("-")[0];
    const lang = Object.keys(OFFER).find(l => l.split("-")[0].toLowerCase() === wants);
    if (document.documentElement.lang !== "en" || !lang) return;
    const there = document.querySelector(`head link[rel="alternate"][hreflang="${lang}"]`);
    try { if (!there || localStorage.getItem(KEY) === "1") return; } catch (e) { return; }
    const [text, open, close] = OFFER[lang];
    const box = document.createElement("aside"), words = document.createElement("span"), link = document.createElement("a"), off = document.createElement("button");
    box.className = "lang-offer";
    box.lang = lang;
    words.textContent = text;
    link.textContent = open;
    link.hreflang = lang;
    // (its path, on whichever address the site is at: a copy of it, or a computer's own)
    const to = () => { link.href = new URL(there.href).pathname + location.hash; };
    to();
    window.addEventListener("hashchange", to);
    off.type = "button";
    off.textContent = close;
    off.addEventListener("click", () => { try { localStorage.setItem(KEY, "1"); } catch (e) { /* (closed on this page alone) */ } box.remove(); });
    box.append(words, link, off);
    document.body.prepend(box);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", offer); else offer();
})();

// The bar's list of languages (<details class="langs">, which opens without this): it closes when you go elsewhere on the page
// or press Escape, and a page opens in the other language with what's after the "#" too: a shared set's or theme's link
// shows it there.
(function () {
  "use strict";
  // Close it, unless this is in it.
  const elsewhere = e => { for (const list of document.querySelectorAll(".langs[open]")) if (!list.contains(e.target)) list.open = false; };
  // The link to a language, as it's about to be opened (or copied).
  const along = e => { const link = e.target.closest && e.target.closest("a.lang-link"); if (link) link.hash = location.hash; };
  document.addEventListener("pointerdown", elsewhere);
  for (const kind of ["pointerdown", "focusin"]) document.addEventListener(kind, along);
  document.addEventListener("focusin", elsewhere);
  document.addEventListener("keydown", e => {
    const list = e.key === "Escape" && document.querySelector(".langs[open]");
    if (!list) return;
    list.open = false;
    list.querySelector("summary").focus();
  });
})();
