// The page's language, for the website's scripts. A page in another language (pt-br/: scripts/site_translations.py) has
// what its scripts draw translated as it's drawn, by the app's own translator (words.js); this is for what that can't
// reach (a chart's label, the window's title, words copied), and for the addresses of what's a folder up from there.
// On an English page, or in the tests' Node.js, it's all as written.
const page = typeof document === "undefined" ? null : document.documentElement, script = page && document.currentScript;
export const LANG = (page && page.lang) || "en";
// for dates and times: the browser's own way on an English page, else the page's language's
export const LOCALE = LANG === "en" ? undefined : LANG;
// the way from the page to the site's root ("" or "../"), as the page's own script tag has it
export const UP = script ? (script.getAttribute("src") || "").replace(/[^/]*$/, "") : "";
const FOLDER = (page && page.dataset.folder) || "";   // the language's folder ("pt-br/"), "" in English
// Words in the page's language, {0}, {1}... filled in.
export const tr = (words, ...values) => page && window.HOARD_TR ? window.HOARD_TR(words, ...values)
  : words.replace(/\{(\d+)\}/g, (all, n) => values[n] ?? all);
// Try Hoard's address, in the page's language.
export const demo = rest => `${UP}demo/${FOLDER}${rest}`;
// An address on this site to share or to paste in Hoard: the page's in English, the one every Hoard knows (whoever
// opens it is offered it in their own language: site-theme.js).
export const shareable = address => FOLDER ? address.replace(`/${FOLDER}`, "/") : address;
