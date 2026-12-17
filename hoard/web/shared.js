// What both of Hoard's pages share, served inside each page's own script (server.page_source): each page
// is still one script, which the Content-Security-Policy allows by its hash. Changed here, it changes on both.
/* ---------- languages (Settings, Appearance). The pages are written in English and translated as they're drawn,
   from the catalog the server puts in the page for your language (hoard/web/i18n/<language>.json): one dictionary
   for the markup, what the script builds and Hoard's own messages alike. A key is the English as it shows, with
   spaces run together; {0}, {1} stand for words that change (a count, a name), and <0>…</0> for an element inside a
   sentence (a link, a bold word), so a translation can put it where its own word order needs it; the element itself
   is kept, with what it does. Your own things (product names, creators, tags, files) are marked translate="no" and
   left as they are. English has no catalog, and nothing is done. */
const I18N = (() => {
  const data = document.getElementById("i18n");
  let catalog = {};
  try { catalog = data ? JSON.parse(data.textContent) : {}; } catch (e) { catalog = {}; }
  const exact = new Map(), patterns = [];
  // Text as a regular expression that matches it literally.
  const escape = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const [key, value] of Object.entries(catalog)) {
    if (typeof value !== "string" || !value) continue;
    if (!/\{\d+\}/.test(key)) { exact.set(key, value); continue; }
    const order = [], parts = key.split(/(\{\d+\})/);
    const rx = new RegExp("^" + parts.map(part => {
      const m = /^\{(\d+)\}$/.exec(part);
      if (!m) return escape(part);
      order.push(+m[1]);
      return "(.+?)";
    }).join("") + "$", "s");
    // the longest fixed part, to skip a pattern quickly when the text doesn't have it
    const fixed = parts.filter(x => !/^\{\d+\}$/.test(x)).sort((a, b) => b.length - a.length)[0] || "";
    patterns.push({ rx, order, value, fixed });
  }
  patterns.sort((a, b) => b.fixed.length - a.fixed.length);   // the most specific first
  const on = exact.size + patterns.length > 0;
  // Text with its spaces collapsed, as the catalog's keys are.
  const norm = s => String(s).replace(/\s+/g, " ").trim();
  // What fills a pattern's {0} is a name, a number, a path or a message of its own, never a run of English words
  // with no translation: "All 12 files of 3 downloads are as Hoard downloaded them." isn't "{0} of {1}", and a
  // message Hoard has no translation for stays whole, in English, rather than half translated.
  const SENTENCE = /\b[a-z]{2,}(?:[\s,]+[a-z]{2,}){2,}\b/;
  // The translation of a piece of English text: exactly, or by a pattern ({0} of {1}) with its parts filled in. null
  // when there's none.
  function lookup(key, depth = 0) {
    if (!key || /^[\d\s.,:;%+\-–—/()×#·…]*$/.test(key)) return null;   // numbers and marks need nothing
    const hit = exact.get(key);
    if (hit !== undefined) return hit;
    for (const p of patterns) {
      if (p.fixed && !key.includes(p.fixed)) continue;
      const m = p.rx.exec(key);
      if (!m) continue;
      const values = {};
      let fits = true;
      // a word that changes may be a message of its own ("Failed: {0}"): translated too, two levels down at most
      p.order.forEach((n, i) => {
        const part = m[i + 1], to = depth < 2 ? lookup(part, depth + 1) : null;
        if (to === null && SENTENCE.test(part)) fits = false;
        values[n] = to ?? part;
      });
      if (!fits) continue;
      return p.value.replace(/\{(\d+)\}/g, (_, n) => values[n] ?? "");
    }
    return null;
  }
  const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "PRE", "CODE", "svg", "SVG", "CANVAS", "IMG", "VIDEO"]);
  const INLINE = new Set(["STRONG", "B", "EM", "I", "CODE", "KBD", "A", "SPAN", "SMALL", "BR", "ABBR", "MARK", "SUP", "SUB", "U", "S", "Q", "TIME", "BUTTON"]);
  const ATTRS = ["title", "placeholder", "aria-label", "alt"];
  // Whether an element is inside one marked translate="no" (a name, a path: left as it is).
  const kept = el => el.closest && el.closest('[translate="no"]');
  // an element whose children are words and simple inline elements (each only words): a sentence to translate whole.
  // A label beside a count or a mark ("Tasks <span>3</span>", "<span class=chev></span>Your tags") isn't one: its
  // words are translated on their own, and the count left as it is. Words on both sides of a number are a sentence.
  const bare = n => !/[A-Za-z]/.test(n.textContent);
  // Whether an element's children make one sentence, translated whole.
  function sentence(el) {
    let texts = 0, elements = 0, worded = 0;
    for (const n of el.childNodes) {
      if (n.nodeType === 3) { if (n.data.trim()) texts++; continue; }
      if (n.nodeType !== 1) continue;
      if (!INLINE.has(n.tagName) || n.getAttribute("translate") === "no") return false;
      if (n.tagName !== "BR" && [...n.childNodes].some(c => c.nodeType === 1 && c.tagName !== "BR")) return false;
      elements++;
      if (n.tagName !== "BR" && !bare(n)) worded++;
    }
    if (!texts || !elements) return false;
    return worded > 0 || texts > 1;
  }
  // A sentence's text to look up, its inline elements written as <0>...</0>.
  function sentenceKey(el) {
    let i = 0, key = "";
    for (const n of el.childNodes) {
      if (n.nodeType === 3) key += n.data;
      else if (n.nodeType === 1) key += n.tagName === "BR" ? `<${i++}/>` : `<${i}>${n.textContent}</${i++}>`;
    }
    return norm(key);
  }
  // Put a translated sentence back, its inline elements moved to where the translation puts them.
  function applySentence(el, text) {
    const kids = [...el.childNodes].filter(n => n.nodeType === 1), out = document.createDocumentFragment();
    let last = 0;
    const rx = /<(\d+)>([\s\S]*?)<\/\1>|<(\d+)\/>/g;
    let m;
    while ((m = rx.exec(text))) {
      if (m.index > last) out.append(text.slice(last, m.index));
      const kid = kids[+(m[1] ?? m[3])];
      if (kid) {
        if (m[1] !== undefined && ![...kid.childNodes].some(c => c.nodeType === 1)) kid.textContent = m[2];
        out.append(kid);
      }
      last = rx.lastIndex;
    }
    if (last < text.length) out.append(text.slice(last));
    el.replaceChildren(out);
  }
  // missing: when given (a Set), nothing is changed, and the English that has no translation is added to it
  // (tests/test_i18n.py, and scripts/i18n_strings.py to find what's still to translate)
  let missing = null;
  // A translation, noting English that has none while untranslated() is listing them.
  const find = key => {
    const to = lookup(key);
    // (words already translated, with a name or two in them, aren't missing)
    if (to === null && missing && /[A-Za-z]{2}/.test(key) && !/[\u3000-\u30ff\u3400-\u9fff\uac00-\ud7af]/.test(key)) missing.add(key);
    return missing ? null : to;
  };
  // Translate one piece of text, keeping the spaces around it.
  function translateText(node) {
    const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(node.data), to = find(norm(m[2]));
    if (to !== null && to !== m[2]) node.data = m[1] + to + m[3];
  }
  // Translate an element's titles, labels and placeholders (ATTRS).
  function translateAttrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (!v) continue;
      const to = find(norm(v));
      if (to !== null && to !== v) el.setAttribute(a, to);
    }
  }
  // Translate an element and everything in it, a sentence at a time where it's one.
  function walk(el) {
    if (el.nodeType === 3) { if (!kept(el.parentElement || document.body)) translateText(el); return; }
    if (el.nodeType !== 1 || SKIP.has(el.tagName) || el.getAttribute("translate") === "no") return;
    translateAttrs(el);
    if (el.tagName === "INPUT") return;
    if (sentence(el)) {
      const key = sentenceKey(el), to = lookup(key);
      if (to !== null && !missing) { applySentence(el, to); for (const k of el.children) translateAttrs(k); return; }
      if (to !== null) return;
      if (missing) { find(key); return; }
    }
    for (const n of [...el.childNodes]) {
      if (n.nodeType === 3) translateText(n);
      else walk(n);
    }
  }
  let observer = null;
  const watch = { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS };
  // Translate everything under root, not watching for changes while it does.
  function translateAll(root) {
    if (!on) return;
    if (observer) observer.disconnect();
    walk(root);
    if (observer) observer.observe(document.body, watch);
  }
  // Translate the page, then watch it, translating what's added or changed.
  function start() {
    if (!on) return;
    translateAll(document.body);
    document.title = lookup(norm(document.title)) ?? document.title;
    // what the script draws later (and Hoard's messages in it), as it's drawn
    observer = new MutationObserver(records => {
      observer.disconnect();
      const seen = new Set();
      for (const r of records) {
        if (r.type === "attributes") { if (!kept(r.target)) translateAttrs(r.target); continue; }
        const el = r.type === "characterData" ? r.target.parentElement : r.target;
        if (!el || seen.has(el) || kept(el)) continue;
        seen.add(el);
        walk(el);
      }
      observer.observe(document.body, watch);
    });
    observer.observe(document.body, watch);
  }
  // The English text under root with no translation (for tests/test_i18n.py and scripts/i18n_strings.py).
  function untranslated(root = document.body) {
    missing = new Set();
    try { walk(root); return [...missing]; } finally { missing = null; }
  }
  return { on, lookup, start, untranslated, t: (s, ...values) => {
    // for the script's own use (a dialog's words, a title set in code): {0}, {1} filled in after translating
    const key = norm(s), text = (typeof catalog[key] === "string" && catalog[key]) || lookup(key) || s;   // (its own words, as they're written)
    // (words given no values are left as they are: translated twice, a name with "{0}" in it is kept)
    return values.length ? text.replace(/\{(\d+)\}/g, (_, n) => values[n] ?? "") : text;
  } };
})();
const tr = I18N.t;   // the script's own words: tr("Copied"), tr("{0} files", n)
// tr() for HTML: the words escaped, and each value (already HTML: a link, a name in <strong>) put in as it is
const trHTML = (s, ...html) => esc(tr(s, ...html.map((_, i) => `\u0001${i}\u0002`))).replace(/\u0001(\d+)\u0002/g, (_, n) => html[n]);
const listed = list => new Intl.ListFormat(document.documentElement.lang || "en", { type: "conjunction" }).format(list);   // "A, B and C"
I18N.start();
delete document.documentElement.dataset.i18n;   // shown now: translated (or English, if there's no catalog)

/* ---------- splash (issue #50): the logo while the page first reads your library. It's in the markup, so it shows
   from the first paint; on the window's first page it stays at least a moment, and on later pages (Library to
   Downloads and back) the stylesheet only fades it in if reading takes more than a moment. Projects has one of its
   own, shown the same way while it first reads your projects (loadProjects). */
// Issue #200: while it reads, a few friendly words that change, and how far it's got (GET /api/loading: the products
// read of all of them, then what's downloaded; for Projects, the projects)
const SPLASH_WORDS = {
  library: ["Counting the treasure...", "Dusting off the shelves...", "Stacking the boxes neatly...", "Polishing the gems...",
            "Checking every corner of the cave...", "Sorting things by sparkle..."],
  projects: ["Opening the workshop...", "Laying out your projects...", "Sweeping the workbench...", "Finding Unity's tools..."] };
const SPLASH_STEPS = { products: "Reading your library: {0} of {1}", downloads: "Looking at what's downloaded: {0} of {1}",
                       projects: "Reading your projects: {0} of {1}" };
function splashTalk(el, part) {   // what's returned stops it, the count (if it showed) at its end
  const quote = el.querySelector(".splash-quote"), count = el.querySelector(".splash-count"), words = SPLASH_WORDS[part];
  if (!quote || !count || !words) return () => {};
  let n = Math.floor(Math.random() * words.length), live = true, timer = 0, last = null;
  // Show the next of the splash's words.
  const say = () => { quote.textContent = tr(words[n++ % words.length]); };
  say();
  const turn = setInterval(say, 2800);
  // Show how far loading has got: the bar, and the step's words.
  const show = (done, total, step) => {
    const bar = count.querySelector(".splash-bar"), text = tr(SPLASH_STEPS[step] || "{0} of {1}", done.toLocaleString(), total.toLocaleString());
    count.hidden = false;
    bar.firstElementChild.style.width = `${Math.min(100, Math.round(100 * done / total))}%`;
    bar.setAttribute("aria-valuemax", String(total)); bar.setAttribute("aria-valuenow", String(done)); bar.setAttribute("aria-valuetext", text);
    count.querySelector(".n").textContent = text;
  };
  // Ask Hoard how far loading has got, and ask again shortly until it's done.
  const poll = async () => {
    try {
      const r = await api(`/api/loading?part=${part}`, { cache: "no-store" });
      const v = r.ok ? await r.json() : {};
      if (live && v.total) { last = v; show(v.done, v.total, v.step); }
    } catch (e) {}
    if (live) timer = setTimeout(poll, 400);
  };
  timer = setTimeout(poll, 250);
  return () => { live = false; clearInterval(turn); clearTimeout(timer); if (last) show(last.total, last.total, last.step); };
}
function splash(el, seen, part) {   // el shown; what's returned takes it away, for good ("seen": whether it's been shown in this window)
  let first = true;
  try { first = !sessionStorage.getItem(seen); sessionStorage.setItem(seen, "1"); } catch (e) {}
  el.classList.toggle("first", first);
  el.hidden = false;
  const since = performance.now(), MIN = first ? 1200 : 0, quiet = splashTalk(el, part);
  let done = false;
  // Stop the words and the count, once.
  const hide = () => {
    if (done) return;
    done = true;
    quiet();
    setTimeout(() => {
      el.classList.add("gone");
      setTimeout(() => el.remove(), 400);
    }, Math.max(0, MIN - (performance.now() - since)));
  };
  setTimeout(hide, 20000);   // never in the way for good, whatever happens
  return hide;
}
const hideSplash = splash(document.getElementById("splash"), "hoard-opened", "library");
// The first element a selector matches.
const $ = s => document.querySelector(s);
/* ---------- the access key. Hoard's server only answers requests that carry this run's key (see server.py).
   Hoard opens this page with a one-time link (#enter=...) that's traded for it; the address `hoard serve`
   prints carries the key itself (#key=...). It's kept for this address only: each start brings a new one. */
const ACCESS = { key: "" };
// The access key, from the address (traded for it when it's a one-time link) or kept from before.
const entered = (async () => {
  const h = new URLSearchParams(location.hash.slice(1)), once = h.get("enter"), given = h.get("key");
  if (once !== null || given !== null) {   // out of the address before anything else reads or shows it
    h.delete("enter"); h.delete("key");
    history.replaceState(null, "", h.toString() ? "#" + h : location.pathname);
  }
  try { ACCESS.key = given || localStorage.getItem("hoard-key") || ""; } catch (e) { ACCESS.key = given || ""; }
  if (once) {
    for (const wait of [300, 0]) {   // (once more if it couldn't be sent at all: the link isn't used until it arrives)
      try {
        const r = await fetch("/api/enter", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token: once }) });
        if (r.ok) ACCESS.key = (await r.json()).key || "";
        break;
      } catch (e) { if (wait) await new Promise(res => setTimeout(res, wait)); }   // (Hoard isn't running: the first request says so)
    }
  }
  try { if (ACCESS.key) localStorage.setItem("hoard-key", ACCESS.key); } catch (e) { /* no storage: this page still works */ }
})();
// Every request to Hoard's server goes through api(), with the key. Images, which the browser loads by itself,
// carry it in their address instead (keyed()). One that only reads, and couldn't be sent at all (the connection
// refused or dropped for a moment, as on a computer short of network buffers), is sent again, twice at most: a page
// isn't left saying Hoard isn't running over a moment's hiccup. A change is never sent twice.
async function api(url, opts = {}) {
  await entered;
  // The request, with the key.
  const send = () => fetch(url, { ...opts, headers: { ...(opts.headers || {}), "X-Hoard-Key": ACCESS.key } });
  if ((opts.method || "GET").toUpperCase() !== "GET") {
    const response = await send();
    if (response.ok) invalidateAppData(url, opts);
    return response;
  }
  for (const wait of [300, 1000]) {
    try { return await send(); } catch (e) {
      if (!(e instanceof TypeError)) throw e;   // (an abort isn't one)
      await new Promise(res => setTimeout(res, wait));
    }
  }
  return send();
}
/* The hidden library locks itself again after a while without anyone using it (issue #248). The page asking Hoard
   for news every few seconds doesn't count: what you do here (a click, a key, a scroll) tells Hoard, a minute apart at
   most, and once the time's up the page puts Hidden out of view itself (each page's hiddenLocked()). */
let lockTimer = 0, lastTouch = 0;
// Look again when this browser's unlock would run out (it may have been used meanwhile in another of its windows).
function watchUnlock(p) {
  clearTimeout(lockTimer);
  if (p && p.unlocked && p.lock_in > 0) lockTimer = setTimeout(() => touchUnlock(false), p.lock_in * 1000 + 250);
}
// Tell Hoard the page is in use (or only ask how long is left), then lock the page's view if it's run out.
async function touchUnlock(used) {
  const r = await apiPost("/api/unlock/touch", { used });
  if (!r.ok) return;   // (Hoard isn't answering: the next look will tell)
  if (r.data.unlocked) { DATA.privacy = { ...DATA.privacy, lock_in: r.data.lock_in }; watchUnlock(DATA.privacy); }
  else if ((DATA.privacy || {}).unlocked) { clearTimeout(lockTimer); hiddenLocked(); }
}
for (const kind of ["pointerdown", "keydown", "wheel"])
  document.addEventListener(kind, () => {
    if (!(DATA.privacy || {}).unlocked || Date.now() - lastTouch < 60000) return;
    lastTouch = Date.now();
    touchUnlock(true);
  }, { capture: true, passive: true });
// An address with the key in it, for what the browser loads by itself (pictures, downloads).
const keyed = url => `${url}${url.includes("?") ? "&" : "?"}k=${encodeURIComponent(ACCESS.key)}`;
const NEEDS_KEY = "Hoard didn't recognise this page. Open Hoard again (or the address it printed, which includes its key).";
// Only plain web addresses become links; anything else from a store page (javascript:, file:, ...) is dropped.
const safeUrl = u => { try { const x = new URL(u); return x.protocol === "https:" || x.protocol === "http:" ? x.href : ""; } catch (e) { return ""; } };
// Links to a store only open when they lead to that store's own website (the same rule the tool applies).
const STORE_SITES = { booth: ["booth.pm"], gumroad: ["gumroad.com"], jinxxy: ["jinxxy.com"], payhip: ["payhip.com"], itch: ["itch.io"] };
// A link to one of the store's own sites, or "" for anything else.
const storeUrl = (store, u) => {
  const s = safeUrl(u); if (!s) return "";
  const x = new URL(s), host = x.hostname.replace(/\.$/, "");
  const sites = STORE_SITES[String(store).toLowerCase()] || [];
  return x.protocol === "https:" && !x.username && !x.password && (!x.port || x.port === "443") &&
    sites.some(d => host === d || host.endsWith("." + d)) ? s : "";
};
// Text escaped for HTML.
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// Text folded for searching: the same width, lower case.
const norm = s => String(s || "").normalize("NFKC").toLowerCase();
const coll = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
/* The Seasonal sort (issues #261, #441): the season's products first, by words in their names and tags (in English,
   Japanese and Korean), then the rest as Recently added. Spring's from March, summer's from June, autumn's in
   September, Halloween's in October, Christmas's and winter's from November until early January, then winter's. */
const WINTER_WORDS = ["winter", "冬", "겨울", "snow", "雪", "눈사람", "knit", "ニット", "니트", "scarf", "マフラー", "머플러",
  "mitten", "ミトン", "earmuff", "耳あて", "귀마개"];
const SEASON_WORDS = {
  spring: ["spring", "春", "봄", "sakura", "cherry blossom", "桜", "さくら", "サクラ", "벚꽃", "blossom", "flower", "floral",
    "フラワー", "花柄", "花冠", "플라워", "꽃무늬", "꽃잎", "easter", "イースター", "부활절", "pastel", "パステル", "파스텔",
    "tulip", "チューリップ", "튤립", "daisy", "デイジー", "데이지"],
  summer: ["summer", "夏", "여름", "swimsuit", "swimwear", "bikini", "水着", "ビキニ", "수영복", "비키니", "beach", "ビーチ",
    "비치", "해변", "festival", "祭り", "축제", "yukata", "浴衣", "유카타", "tropical", "トロピカル", "트로피컬", "aloha", "アロハ",
    "알로하", "sunglasses", "サングラス", "선글라스", "firework", "花火", "불꽃놀이", "watermelon", "スイカ", "수박",
    "rash guard", "ラッシュガード", "래시가드"],
  autumn: ["autumn", "秋", "가을", "maple", "紅葉", "もみじ", "단풍", "fallen leaves", "落ち葉", "낙엽", "harvest", "収穫",
    "수확", "acorn", "どんぐり", "도토리", "chestnut", "栗", "cardigan", "カーディガン", "가디건"],
  halloween: ["halloween", "ハロウィン", "ハロウィーン", "할로윈", "핼러윈", "pumpkin", "かぼちゃ", "カボチャ", "호박", "witch", "魔女",
    "마녀", "vampire", "吸血鬼", "뱀파이어", "ghost", "おばけ", "お化け", "유령", "spooky", "skeleton", "骸骨", "zombie", "ゾンビ",
    "좀비", "jack-o", "trick or treat"],
  christmas: ["christmas", "xmas", "x'mas", "クリスマス", "크리스마스", "santa", "サンタ", "산타", "reindeer", "トナカイ", "순록",
    "gingerbread", "mistletoe", "noel", ...WINTER_WORDS],
  winter: WINTER_WORDS,
};
// The season on a day (today's unless given), as SEASON_WORDS names them. Christmas runs until January 6.
function seasonNow(d = new Date()) {
  if (d.getMonth() >= 10 || (d.getMonth() === 0 && d.getDate() <= 6)) return "christmas";
  return ["winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "autumn", "halloween"][d.getMonth()];
}
const seasonSeen = new WeakMap();   // product -> [season, whether it's the season's], worked out once
// Whether a product is the season's (by its name and tags: the words it's searched by), now or in the season given.
function inSeason(a, now = seasonNow()) {
  const got = seasonSeen.get(a);
  if (got && got[0] === now) return got[1];
  const hay = a.hay || norm(a.name), yes = SEASON_WORDS[now].some(w => hay.includes(norm(w)));
  seasonSeen.set(a, [now, yes]);
  return yes;
}
// A page's Seasonal sort, from its Recently added.
const seasonSort = added => (a, b) => (inSeason(b) - inSeason(a)) || added(a, b);
// The Seasonal sort's name says which season it puts first (now's, or the season given).
function seasonLabel(now = seasonNow()) {
  const o = document.querySelector('#sort option[value="season"]');
  if (o) o.textContent = { spring: tr("Seasonal: Spring first"), summer: tr("Seasonal: Summer first"),
    autumn: tr("Seasonal: Autumn first"), halloween: tr("Seasonal: Halloween first"),
    christmas: tr("Seasonal: Christmas and winter first"), winter: tr("Seasonal: Winter first") }[now];
}
// A hue from a name, the same each time, for a tile with no picture.
const hue = s => { let h = 7; for (const c of s) h = (h * 31 + c.codePointAt(0)) % 360; return h; };
// Up to two initials of a name, for a tile with no picture.
const initials = s => (s.match(/[\p{L}\p{N}]+/gu) || ["?"]).slice(0, 2).map(w => [...w][0]).join("").toUpperCase();
const STRIPE_STORES = ["booth", "gumroad", "jinxxy", "payhip", "itch"];
// A tile's store spine; for something you own on more than one store, striped with the other store's colour. Its
// stores are named on the picture (web/looks.css): the Treasure style's tag, and every one of them while the tile is
// pointed at or focused (issue #251).
function notch(store, others) {
  const other = (others || []).find(o => STRIPE_STORES.includes(o) && o !== store);
  const named = COLOUR_NAMES[store] ? ` data-s="${esc(tr(COLOUR_NAMES[store]))}"` : "";
  const every = [...new Set([store, ...(others || [])])].filter(s => COLOUR_NAMES[s]).map(s => tr(COLOUR_NAMES[s])).join(" · ");
  const all = every ? ` data-all="${esc(every)}"` : "";
  return other ? `<i class="notch ${store} dup"${named}${all} style="--c2: var(--${other})"></i>` : `<i class="notch ${store}"${named}${all}></i>`;
}
// The Treasure style's row of facts in a product's details (web/looks.css): [label, value as HTML]
const dStats = facts => `<div class="d-stats">${facts.map(([k, v]) => `<span><small>${esc(tr(k))}</small><b>${v}</b></span>`).join("")}</div>`;
// a day as your language writes it, short: "12 Oct 2026" (the Workbench style's list, Treasure's details)
function shortDay(iso) {
  const d = iso ? new Date(iso) : null;
  return d && !isNaN(d) ? d.toLocaleDateString(document.documentElement.lang || "en", { year: "numeric", month: "short", day: "numeric" }) : "";
}
/* Stacking copies across stores (hoard/library.py): when two shops' copies of one product have the same name but
   their pictures aren't the same file, Hoard asks the page how the pictures look. A difference hash: the picture
   in grey, 9 by 8, and for each square whether it's brighter than the one to its right. A store re-saving a
   picture barely changes it; another product's picture changes most of it. */
function pictureLook(src) {
  return new Promise(resolve => {
    const img = new Image();
    img.onload = () => {
      try {
        const W = 72, H = 64, c = document.createElement("canvas");   // 8 by 8 pixels to each square, averaged
        c.width = W; c.height = H;
        const g = c.getContext("2d", { willReadFrequently: true });
        g.imageSmoothingQuality = "high";
        g.drawImage(img, 0, 0, W, H);
        const d = g.getImageData(0, 0, W, H).data, grey = new Array(72).fill(0);
        for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
          const i = (y * W + x) * 4;
          grey[(y >> 3) * 9 + (x >> 3)] += d[i] * 299 + d[i + 1] * 587 + d[i + 2] * 114;
        }
        if (Math.max(...grey) - Math.min(...grey) < Math.max(...grey) * 0.02 + 1) { resolve(null); return; }   // flat: no look to go by
        let hex = "";
        for (let n = 0; n < 64; n += 4) {
          let v = 0;
          for (let b = n; b < n + 4; b++) { const y = b >> 3, x = b & 7; v = v * 2 + (grey[y * 9 + x] > grey[y * 9 + x + 1] ? 1 : 0); }
          hex += v.toString(16);
        }
        resolve(hex);
      } catch (e) { resolve(null); }
    };
    img.onerror = () => resolve(null);
    img.src = src;
  });
}
const lookedAt = new Set();   // pictures already worked out while this page is open, found or not
async function lookAtPictures(wanted) {   // [{look_for: its SHA-256, src}]: true when there's something new to stack by
  const looks = {}, todo = wanted.filter(w => !lookedAt.has(w.look_for)).slice(0, 500);
  let done = 0, changed = false;
  // Persist small batches so a restart keeps completed comparisons without one database write per pixel hash.
  async function keepLooks() {
    if (!Object.keys(looks).length) return;
    try {
      if ((await apiPost("/api/picture-looks", { looks })).ok) {
        changed = true; for (const key of Object.keys(looks)) delete looks[key];
      }
    } catch (e) { /* the next load can request comparisons not saved yet */ }
  }
  for (const w of todo) {
    // The scheduler owns admission; a foreground job or Pause leaves this work
    // for the next refresh, without a separate browser timer or private queue.
    let permit;
    try { permit = await apiPost("/api/tasks/pictures", { done, total: todo.length }); } catch (e) { break; }
    if (!permit.ok || !permit.data.allowed) break;
    lookedAt.add(w.look_for);
    const hex = await pictureLook(w.src);
    if (hex) looks[w.look_for] = hex;
    done++;
    if (Object.keys(looks).length >= 32) await keepLooks();
  }
  if (todo.length) {
    try { await apiPost("/api/tasks/pictures", { done, total: todo.length }); } catch (e) { /* resumed with the next load */ }
  }
  await keepLooks();
  return changed;
}
// Issue #329: the tile whose details have just closed pulses once where it is again (looks.css: .glow-back), as the
// grid takes back the room they had. Known by its key, so a tile drawn anew meanwhile (Back closes them, then draws
// the grid again) carries on the pulse where it was (lazyCards); started over when they're closed again before then.
const GLOW_BACK = { which: "", since: 0, timer: 0 };
const GLOW_BACK_MS = 1800;
// Start that pulse on the tile whose details closed (slot), taking it off any other.
function glowBack(slot) {
  for (const s of document.querySelectorAll(".slot.glow-back")) { s.classList.remove("glow-back"); s.style.animationDelay = ""; }
  clearTimeout(GLOW_BACK.timer);
  GLOW_BACK.which = "";
  if (!slot || !slot.closest || !slot.closest("#grid")) return;
  GLOW_BACK.which = slot.dataset.key ? `.slot[data-key="${CSS.escape(slot.dataset.key)}"]`
    : slot.dataset.id ? `.slot[data-id="${CSS.escape(slot.dataset.id)}"]` : "";
  GLOW_BACK.since = performance.now();
  GLOW_BACK.timer = setTimeout(() => { GLOW_BACK.which = ""; reglow(); }, GLOW_BACK_MS);
  requestAnimationFrame(reglow);
}
// Put the pulse on the tile it's for, as it's drawn now (and take it off any other).
function reglow() {
  const el = GLOW_BACK.which ? document.querySelector(`#grid ${GLOW_BACK.which}`) : null;
  for (const s of document.querySelectorAll(".slot.glow-back")) if (s !== el) { s.classList.remove("glow-back"); s.style.animationDelay = ""; }
  if (!el || el.classList.contains("glow-back") || el.getAttribute("aria-current") === "true") return;
  const gone = (performance.now() - GLOW_BACK.since) / 1000;   // (seconds of it already shown, on the tile it was on)
  el.style.animationDelay = `${-gone}s, ${0.7 - gone}s`;
  el.classList.add("glow-back");
}
// The item whose details are open stays marked in the grid (and glows: looks.css, issue #329).
function markCurrent(selector) {
  for (const s of document.querySelectorAll('.slot[aria-current="true"]')) s.removeAttribute("aria-current");
  const slot = selector && document.querySelector(selector);
  if (slot) slot.setAttribute("aria-current", "true");
}
// Text size, Reduce motion and Pause animated pictures, from Settings.
let PAUSE = false;
const COLOURED = ["booth", "gumroad", "jinxxy", "payhip", "itch", "local"];
const COLOUR_NAMES = { booth: "Booth", gumroad: "Gumroad", jinxxy: "Jinxxy", payhip: "Payhip", itch: "itch.io", local: "Local" };
// Your own colours: one picker a store, starting from the colour it shows now
function fillColours() {
  const d = SETTINGS.display, box = $("#customColours");
  box.hidden = d.colours !== "custom";
  if (box.hidden) return;
  const now = getComputedStyle(document.documentElement);
  box.innerHTML = COLOURED.map(c => {
    const v = (d.custom_colours || {})[c] || now.getPropertyValue("--" + c).trim() || "#888888";
    return `<label class="check"><input type="color" data-colour="${c}" value="${/^#[0-9a-f]{6}$/i.test(v) ? v : "#888888"}"> ${COLOUR_NAMES[c]}</label>`;
  }).join("");
}
// Appearance (hoard/themes.py): the themes, a tab for each kind and a card with a small picture of Hoard for each
// theme (HoardUI.themes, ui/ThemePicker.svelte), each card a radio button named setTheme, saved as any setting is
function fillThemes() {
  const d = SETTINGS.display, box = $("#themeChoices");
  if (!box) return;
  HoardUI.themes.show(box, { themes: d.themes || [], groups: d.theme_groups || [], theme: d.theme, mode: d.mode, tr });
  for (const r of document.querySelectorAll('input[name="setMode"]')) r.checked = r.value === d.mode;
}
// Styles (Settings, Appearance; issue #159): how the pages are laid out (web/looks.css), each with a small picture
const STYLES = [["standard", "Standard", "Tiles with a picture of each product, and its store's colour along the bottom."],
                ["treasure", "Treasure", "Big pictures, each in a frame of its store's colour, and round buttons."],
                ["workbench", "Workbench", "Close-set lists and tables, in your computer's own font: more at a glance."]];
// A small picture of a style's tiles, for its choice in Settings.
function stylePicture(id) {
  const stores = ["booth", "gumroad", "jinxxy", "payhip", "itch", "local"];
  const n = { standard: 4, treasure: 3, workbench: 12 }[id];
  return `<span class="style-pic ${id}" aria-hidden="true">` + Array.from({ length: n }, (_, i) =>
    `<i class="${id === "workbench" ? (i % 3 ? "" : stores[(i / 3) % stores.length]) : stores[i % stores.length]}"></i>`).join("") + `</span>`;
}
// The styles to choose from, as radio buttons with their pictures.
function styleChoices(name, now) {
  return STYLES.map(([id, label, about]) => `<label class="style-choice"><input type="radio" name="${name}" value="${id}"${id === (now || "standard") ? " checked" : ""}>` +
    `${stylePicture(id)}<span><b>${esc(tr(label))}</b><small>${esc(tr(about))}</small></span></label>`).join("");
}
// Fill Settings' style choices.
function fillStyles() {
  const box = $("#styleChoices");
  if (box) box.innerHTML = styleChoices("setStyle", SETTINGS.display.style);
}
// Apply the display settings to the page: the style, font, spacing, colours, size and theme.
function applyDisplay(d) {
  if (!d) return;
  const look = d.style && d.style !== "standard" ? d.style : "";   // (Standard: no mark, the pages as written)
  if (look) document.documentElement.dataset.style = look; else delete document.documentElement.dataset.style;
  // the theme, in place of the one the page was served with (the same colours, from the same place)
  const theme = $("#theme");
  if (theme && typeof d.theme_css === "string" && theme.textContent.trim() !== d.theme_css.trim()) { theme.textContent = d.theme_css; }
  document.documentElement.style.zoom = d.text_size && d.text_size !== 100 ? String(d.text_size / 100) : "";
  // Zoom scales every length, the window's own size (vh, vw) included: --zoom undoes that for --vh and --vw, so
  // what's sized to the window still fits it at a larger text size (issue #48)
  document.documentElement.style.setProperty("--zoom", String((d.text_size || 100) / 100));
  document.body.classList.toggle("less-motion", !!d.reduce_motion);
  const html = document.documentElement;   // easier reading (the page is served with them: this is for a change)
  if (d.font === "dyslexic") html.dataset.font = "dyslexic"; else delete html.dataset.font;
  if (d.spacing) html.dataset.spacing = "wide"; else delete html.dataset.spacing;
  if (d.card_outlines) html.dataset.cards = "outlined"; else delete html.dataset.cards;   // (issue #222: looks.css)
  if (d.blur_adult === false) html.dataset.adult = "show"; else delete html.dataset.adult;   // (issue #311: looks.css)
  if (d.shaped && d.look) html.dataset.look = d.look; else delete html.dataset.look;   // (a theme's own shapes: Neon Circuit's)
  document.body.classList.toggle("no-glow", d.glow === false);
  const today = d.look || d.theme;   // (today's colours: Spooky Hoard is Fall Hoard outside October, issue #441)
  SECRETS.kind = d.seasonal !== false && SECRET_THEMES.includes(today) ? today : "";   // (issue #260)
  secretsDraw();
  const root = document.documentElement;
  if (d.colours === "standard" || !d.colours) delete root.dataset.colours; else root.dataset.colours = d.colours;
  for (const c of COLOURED) {   // your own colours (issue #112), only while you've chosen them
    const mine = d.colours === "custom" && (d.custom_colours || {})[c];
    if (mine) root.style.setProperty("--" + c, mine); else root.style.removeProperty("--" + c);
  }
  if (!!d.pause_animations === PAUSE) return;
  PAUSE = !!d.pause_animations;
  if (PAUSE) document.querySelectorAll(".art img, .d-art img, .lf-tile .pic img").forEach(freeze);
  else for (const c of document.querySelectorAll("canvas.still")) c.replaceWith(c.moving);
}
// Swap a picture for a still of the frame it's showing (the first, when it's just loaded), drawn the way the
// picture is: filling a tile, or whole in the details.
function freeze(img) {
  if (!PAUSE || !img.complete || !img.naturalWidth || !img.closest(".art, .d-art, .lf-tile .pic")) return;   // (.pic: in a Local folder's tile)
  const w = img.clientWidth, h = img.clientHeight;
  if (!w || !h) return;
  const dpr = window.devicePixelRatio || 1, c = document.createElement("canvas");
  c.width = Math.round(w * dpr); c.height = Math.round(h * dpr);
  const scale = (img.closest(".art, .lf-tile") ? Math.max : Math.min)(c.width / img.naturalWidth, c.height / img.naturalHeight);
  const dw = img.naturalWidth * scale, dh = img.naturalHeight * scale;
  c.getContext("2d").drawImage(img, (c.width - dw) / 2, (c.height - dh) / 2, dw, dh);
  c.className = "still"; c.moving = img; c.setAttribute("aria-hidden", "true");
  img.replaceWith(c);
}
document.addEventListener("load", e => { if (e.target.tagName === "IMG") freeze(e.target); }, true);

/* ---------- Seasonal Secrets (issues #260, #441): while Hoard's window isn't the one you're using, the seasons'
   themes slowly gather things round the page's edges: Spring Hoard blossoms and petals, Summer Hoard sun and sand,
   Fall Hoard leaves, Spooky Hoard dust and cobwebs, and Winter Hoard snow and ice. Moving the mouse about clears it
   away, a little at a time, and switching tabs clears it at once. It keeps to the edges, nothing in it can be pointed
   at or read out, and it's off with Reduce motion, or in Settings, Accessibility. */
const SECRET_THEMES = ["spring", "summer", "fall", "spooky", "winter"];
const SECRET_WAIT = 20000, SECRET_GROW = 240000, SECRET_SWEEP = 2400;   // ms away before it starts, and to gather it all;
                                                                        // px of the mouse's movement to clear it all
const SECRETS = { kind: "", level: 0, from: 0, since: 0, timer: null, frame: 0 };
// A cobweb in a corner: threads out from it, and rings across them sagging a little between each.
function cobweb() {
  const angles = [0, 15, 30, 45, 60, 75, 90].map(a => a * Math.PI / 180), at = (r, a) => [r * Math.cos(a), r * Math.sin(a)];
  let d = angles.map(a => `M0 0L${at(100, a).join(" ")}`).join("");
  for (const r of [22, 40, 58, 76, 93]) {
    d += `M${at(r, angles[0]).join(" ")}`;
    for (let i = 1; i < angles.length; i++) {
      const [x, y] = at(r, angles[i]), [cx, cy] = at(r * .86, (angles[i - 1] + angles[i]) / 2);
      d += `Q${cx.toFixed(1)} ${cy.toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`;
    }
  }
  return `<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width=".7"><path d="${d}"/></svg>`;
}
// A blossoming branch from a corner: five-petalled flowers along it, and buds.
function blossoms() {
  // One flower at (x, y), its petals r across, round a yellow middle.
  const flower = ([x, y, r]) => [0, 72, 144, 216, 288].map(a => `<circle cx="${(x + r * Math.cos(a * Math.PI / 180)).toFixed(1)}" ` +
    `cy="${(y + r * Math.sin(a * Math.PI / 180)).toFixed(1)}" r="${(r * .95).toFixed(1)}"/>`).join("") +
    `<circle cx="${x}" cy="${y}" r="${(r * .4).toFixed(1)}" fill="#F5D85A"/>`;
  const at = [[12, 9, 3.4], [31, 17, 4], [50, 26, 3.6], [70, 33, 3.2], [24, 33, 3], [88, 37, 2.6], [42, 8, 2.4]];
  return `<svg viewBox="0 0 100 60" fill="#F9C7DA"><path d="M0 4C18 6 30 16 50 25S80 38 98 37M24 13C26 20 25 27 24 33M36 19C39 13 41 10 42 8" ` +
    `fill="none" stroke="#7A5240" stroke-width="1.6" stroke-linecap="round"/>${at.map(flower).join("")}</svg>`;
}
// A heap of fallen leaves for a bottom corner: each an almond with its middle vein, in the autumn's reds and golds.
function leafPile() {
  const colours = ["#D9512C", "#E8862E", "#E0B43A", "#A4532A", "#C93A2E"];
  let d = "", seed = 11;
  const next = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;   // (the same heap every time)
  for (let i = 0; i < 26; i++) {
    const x = next() * 118, y = 58 - next() * 30 * (1 - x / 140), r = next() * 360, k = .8 + next() * .7;
    d += `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${r.toFixed(0)}) scale(${k.toFixed(2)})" fill="${colours[i % colours.length]}">` +
      `<path d="M0-7C5-4 5 4 0 7C-5 4-5-4 0-7Z"/><path d="M0-7V9" stroke="rgb(60 30 10 / .45)" stroke-width=".7"/></g>`;
  }
  return `<svg viewBox="0 0 120 60">${d}</svg>`;
}
const SECRET_ART = {
  spring: () => `<i class="sec-petals"></i><i class="sec-bloom tl">${blossoms()}</i><i class="sec-bloom tr">${blossoms()}</i>`,
  summer: () => `<i class="sec-sun"></i><i class="sec-sand"><svg viewBox="0 0 1200 60" preserveAspectRatio="none">` +
    `<path d="M0 60V30C120 14 260 26 400 22S640 8 800 20 1060 34 1200 18V60Z"/>` +
    `<path d="M0 60V44C160 34 300 44 470 40S760 30 930 40 1110 46 1200 38V60Z" fill="#D9B97E"/></svg></i>`,
  fall: () => `<i class="sec-fallen"></i><i class="sec-pile bl">${leafPile()}</i><i class="sec-pile br">${leafPile()}</i>`,
  spooky: () => `<i class="sec-dust"></i>${["tl", "tr", "bl", "br"].map(c => `<i class="sec-web ${c}">${cobweb()}</i>`).join("")}`,
  winter: () => `<i class="sec-frost"></i><i class="sec-flakes"></i><i class="sec-snow"><svg viewBox="0 0 1200 60" preserveAspectRatio="none">` +
    `<path d="M0 60V26C80 8 150 30 240 22S390 4 480 18 640 34 730 20 880 2 980 16 1120 30 1200 14V60Z"/></svg></i>`,
};
// Show what's gathered (or nothing), as it is now.
function secretsDraw() {
  let el = document.getElementById("secrets");
  const on = SECRETS.kind && SECRETS.level > 0 && motionOk();
  if (!on) { if (el) el.hidden = true; return; }
  if (!el) {
    el = document.createElement("div");
    el.id = "secrets"; el.className = "secrets"; el.setAttribute("aria-hidden", "true");
    document.body.append(el);
  }
  if (el.dataset.kind !== SECRETS.kind) { el.dataset.kind = SECRETS.kind; el.innerHTML = SECRET_ART[SECRETS.kind](); }
  el.hidden = false;
  el.style.setProperty("--level", SECRETS.level.toFixed(3));
}
// While the window's in the background: gather, from SECRET_WAIT after it went there, over SECRET_GROW.
function secretsGrow() {
  SECRETS.level = Math.min(1, SECRETS.from + Math.max(0, Date.now() - SECRETS.since - SECRET_WAIT) / SECRET_GROW);
  secretsDraw();
}
// Clear it away: all at once (a tab switched), or as far as the mouse has moved.
function secretsSweep(px = Infinity) {
  if (!SECRETS.level) return;
  SECRETS.level = Math.max(0, SECRETS.level - px / SECRET_SWEEP);
  if (!SECRETS.frame) SECRETS.frame = requestAnimationFrame(() => { SECRETS.frame = 0; secretsDraw(); });
}
window.addEventListener("blur", () => {
  if (!SECRETS.kind) return;
  SECRETS.since = Date.now(); SECRETS.from = SECRETS.level;
  clearInterval(SECRETS.timer);
  SECRETS.timer = setInterval(secretsGrow, 2000);
});
window.addEventListener("focus", () => { if (SECRETS.timer) { secretsGrow(); clearInterval(SECRETS.timer); SECRETS.timer = null; } });
document.addEventListener("pointermove", e => {
  if (SECRETS.level && !SECRETS.timer) secretsSweep(Math.hypot(e.movementX || 0, e.movementY || 0));
}, { passive: true });
document.addEventListener("click", e => {   // a tab: a store's, a view's, the pages', Projects' and the rest
  if (e.target.closest('[role="tab"], .seg button, nav.apptabs a, #views [data-view], .wintabs button')) secretsSweep();
}, true);

let toastTimer;
/* A question before something that can't be undone, in Hoard's own pop-up (ui/Dialog.svelte; the browser's plain
   confirm box looked out of place). Its question is its title, and what follows says more under it (dialogs.heading,
   on the translated words: each paragraph is translated whole first, as the catalog has it, then cut). Resolves true
   for the main button, false for Cancel, Escape, the close button or a click outside it. */
function ask(text, ok = "OK", danger = false, cancel = "Cancel") {
  const words = String(text).split(/(\n\s*\n)/).map((p, i) => i % 2 ? p : tr(p)).join("");
  const { title, detail, more } = HoardUI.dialogs.heading(words);
  return HoardUI.dialogs.open({ kind: "confirm", id: "askDialog", textId: "askText", title, detail, paras: more,
    ok: tr(ok), cancel: cancel && tr(cancel), danger: !!danger, icon: danger ? "alert" : cancel ? "help" : "info",
    tone: danger ? "warn" : "gold", tr });
}

// Only the cards near the screen are drawn (review finding P-02): a batch now, and the next whenever the last one
// drawn comes within about two screens of view. A redraw keeps at least as many as were showing, so the page
// doesn't jump. Clicks, pictures, "Select all shown" and the marks work from the list, not from what's drawn.
function lazyCards(box, batch = 120) {
  let list = [], shown = 0, card = null;
  const near = new IntersectionObserver(seen => { if (seen.some(e => e.isIntersecting)) more(); },
                                        { rootMargin: "0px 0px 200% 0px" });
  // Draw the next batch of cards, then watch for the last one coming near.
  function more(count = batch) {
    near.disconnect();
    const next = list.slice(shown, shown + count);
    if (next.length) {
      const fragment = document.createDocumentFragment();
      for (const item of next) {
        const node = card(item);
        fragment.append(node instanceof Node ? node : legacyFragment(node));
      }
      box.append(fragment);
      shown += next.length;
      markSelected();   // cards drawn now get the marks the others have
      if (GLOW_BACK.which) reglow();   // (and the pulse of one whose details just closed: #329)
    }
    if (shown < list.length && box.lastElementChild) near.observe(box.lastElementChild);
  }
  return {
    show(items, cardFor) {
      const keep = Math.max(batch, shown);
      list = items; card = cardFor; shown = 0; box.replaceChildren();
      more(keep);
    },
    get drawn() { return shown; },
  };
}
let cards = null;
// The stores a list of product keys are from.
const storesOf = keys => [...new Set(keys.map(k => k.split(":")[0]))];
const zoom = $("#zoom");
/* ---------- tags: your own tags, suggestions you can keep or hide, and tagging many items at once.
   Tags are saved by the tool (POST /api/tags) in a file both Hoard tools share. T (defined above)
   connects this code to the page it's in. */
// Selecting several items: tick a tile's box, Ctrl/Cmd-click it, or Shift-click to take in everything from the last
// one; or choose Select (touch screens: there's no hover or Ctrl), where every tap ticks. sel.on is that Select mode.
const sel = { on: false, ids: new Set(), anchor: null, kind: "items" };
// The Sets tab's tiles of every set are chosen the same way, for what's done to sets: what's chosen is products, or
// sets, as the page shows (a set's id, in its tile's data-setopen)
const onSetTiles = () => state.store === "Sets" && !state.set;
// The tiles shown: the sets' while sets are shown, else the products'.
const TILES = () => onSetTiles() ? "#setView .settile" : "#grid .slot";
// A tile's id: its set's or product's.
const tileId = slot => slot.dataset.setopen || slot.dataset[T.slotKey];
// Whether selection is on (or anything is selected).
const selecting = () => sel.on || sel.ids.size > 0;
// Every key of a list of products, their copies on other stores too.
const keysOf = list => [...new Set(list.flatMap(a => [a.tag_key, ...(a.copy_keys || [])]))];

// Send a tag change (POST /api/tags), then show the tags as they are now. done runs once it's made.
async function changeTags(body, done) {
  try {
    const r = await api("/api/tags", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) { toast(j.error || "That tag change wasn't saved."); return false; }
  } catch (e) { toast("That tag change wasn't saved because Hoard isn't running."); return false; }
  await T.reload();
  if (done) toast(done);
  return true;
}
// A tag's button in the filter, with how many products have it.
const tagChip = ([t, n], kind) =>
  `<button class="chip ${kind}" data-tag="${esc(t)}" aria-pressed="${state.tags.has(t)}">${esc(t)}<span class="n">${n}</span></button>`;

// Draw the tag filter for the products shown: your tags and Hoard's suggestions. (What a product is, its type, has a
// filter of its own: renderTypeFacet. Tags have no kinds since issue #440.)
function renderTagFacets(list) {
  const wish = openWish();   // (a wishlist open: its products', as they're narrowed down: wishTagItems)
  if (wish) list = wishTagItems(wish);
  const mine = new Map(), sugg = new Map();
  for (const a of list) {
    for (const t of a.tags) mine.set(t, (mine.get(t) || 0) + 1);
    for (const t of a.suggested) sugg.set(t, (sugg.get(t) || 0) + 1);
  }
  const yours = new Set(((DATA.tagset || {}).tags || []).map(x => x.name));
  for (const t of state.tags) if (!mine.has(t) && !sugg.has(t)) (yours.has(t) ? mine : sugg).set(t, 0);
  // Chosen tags first, then the most used, then by name.
  const order = (x, y) => state.tags.has(y[0]) - state.tags.has(x[0]) || y[1] - x[1] || coll.compare(x[0], y[0]);
  const m = [...mine].sort(order), s = [...sugg].sort(order);
  $("#myTags").innerHTML = m.map(x => tagChip(x, "mine")).join("") ||
    `<span class="none">${yours.size ? "None on these products" : "Add tags from a product's details, or select several products to tag them all at once."}</span>`;
  $("#tags").innerHTML = (state.allTags ? s : s.slice(0, 36)).map(x => tagChip(x, "sugg")).join("") ||
    `<span class="none">No suggestions here</span>`;
  const more = $("#moreTags"); more.hidden = s.length <= 36;
  more.textContent = state.allTags ? "Show fewer" : `Show all ${s.length}`;
  $("#tagList").innerHTML = [...yours].sort(coll.compare).map(t => `<option value="${esc(t)}">`).join("");
  renderTypeFacet();
}

// Issue #206: the tags a product's creator gave it on its store join its suggestions (to add as yours, and to filter
// and search by), shown apart from the words its name shares with others'
function withStoreTags(a) {
  const theirs = (a.store_tags || []).filter(t => !a.tags.includes(t));
  if (theirs.length) a.suggested = [...new Set([...a.suggested, ...theirs])];
  return a;
}
// What a product is (issue #223): a field of its own, not a tag. Hoard guesses it from the name and the store's tags;
// you set it in the product's details (a tag's kind from before issue #440 became it), and filter by it beside the
// grid (or type:). Mix and match picks by it.
const PRODUCT_TYPES = { avatar: "Avatar", clothing: "Clothing", accessory: "Accessory", hair: "Hair", texture: "Texture",
  shader: "Shader", gimmick: "Gimmick", script: "Script", tool: "Tool", animation: "Animation", world: "World", other: "Other" };
// A product's details: what it is (its type), and how Hoard knows.
function typeSection(a) {
  const how = a.type_from === "guess" ? tr("Hoard's guess") : "";
  const first = a.type_from === "yours" ? tr("Let Hoard guess") : a.type ? tr("{0} ({1})", tr(PRODUCT_TYPES[a.type] || a.type), how) : tr("Not known yet");
  return `<h3>${esc(tr("Product type"))}</h3><div class="typepick"><select data-ptypeset aria-label="${esc(tr("What {0} is", a.name))}">` +
    `<option value="">${esc(first)}</option>` + Object.entries(PRODUCT_TYPES).map(([k, label]) =>
      `<option value="${k}"${a.type_from === "yours" && a.type === k ? " selected" : ""}>${esc(tr(label))}</option>`).join("") + `</select></div>`;
}
function renderTypeFacet() {   // beside the grid: each type, with how many of what the other filters leave
  const box = $("#ptypes");
  if (!box) return;
  const n = new Map();
  for (const a of T.all()) if (a.type && matches(a, "ptype")) n.set(a.type, (n.get(a.type) || 0) + 1);
  if (state.ptype && !n.has(state.ptype)) n.set(state.ptype, 0);
  box.innerHTML = Object.keys(PRODUCT_TYPES).filter(k => n.has(k)).map(k => `<button class="chip ptype" data-ptype="${k}" ` +
    `aria-pressed="${state.ptype === k}">${esc(tr(PRODUCT_TYPES[k]))}<span class="n">${n.get(k)}</span></button>`).join("") ||
    `<span class="none">${esc(tr("None known here"))}</span>`;
}
// Change a product's type from its details.
function wireTypes() {
  document.addEventListener("change", async e => {   // a product's details: what it is
    const pick = e.target.closest("select[data-ptypeset]"), a = pick && T.open();
    if (!a) return;
    const v = pick.value;
    await changeTags({ action: "set-type", keys: keysOf([a]), type: v },
                     v ? tr("{0} is {1} now.", a.name, tr(PRODUCT_TYPES[v]).toLowerCase()) : tr("Hoard guesses what {0} is again.", a.name));
  });
  $("#filters").addEventListener("click", e => {
    const b = e.target.closest("[data-ptype]");
    if (!b) return;
    state.ptype = state.ptype === b.dataset.ptype ? "" : b.dataset.ptype;
    T.render();
  });
}
// A product's details: its tags, and suggestions to add (the store's own first).
function tagSection(a) {
  const fromStore = new Set(a.store_tags || []);
  // A suggested tag's button, to add it.
  const chip = t => `<button class="chip add" data-act="addtag" data-tag="${esc(t)}" aria-label="${esc(tr("Add the tag {0}", t))}">${esc(t)}</button>`;
  const theirs = a.suggested.filter(t => fromStore.has(t)).map(chip).join("");
  const mine = a.tags.map(t => `<span class="tagpill"><button class="chip" data-act="tag" data-tag="${esc(t)}" aria-pressed="${state.tags.has(t)}">${esc(t)}</button>` +
    `<button class="untag" data-act="untag" data-tag="${esc(t)}" aria-label="${esc(tr("Remove the tag {0}", t))}">×</button></span>`).join("");
  const sugg = a.suggested.filter(t => !fromStore.has(t)).map(chip).join("");
  return typeSection(a) + `<h3>Tags</h3><div class="chips">${mine || '<span class="none">No tags yet</span>'}</div>` +
    (sugg ? `<p class="sub">Suggested for this product</p><div class="chips">${sugg}</div>` : "") +
    (theirs ? `<p class="sub">${esc(tr("Its creator's tags on {0}", STORE_NAMES[String(a.store).toLowerCase()] || a.store))}</p><div class="chips">${theirs}</div>` : "") +
    `<div class="tagadd"><input id="tagInput" list="tagList" maxlength="40" placeholder="Add a tag" aria-label="Add a tag">` +
    `<button class="ghost sm" data-act="addtyped">Add</button></div>` +
    ((a.copy_keys || []).length ? `<p class="sub">Tags apply to every copy of this product you own.</p>` : "");
}
// Add the tag typed into a product's details.
function addTyped(a) {
  const input = $("#tagInput"), t = input ? input.value.trim() : "";
  if (!t) { if (input) input.focus(); return; }
  changeTags({ action: "assign", keys: keysOf([a]), add: [t] });
}
function tagDetailAction(act, b, a) {  // true when the click was a tag action (or a note's: issue #304)
  if (act === "untag") changeTags({ action: "assign", keys: keysOf([a]), remove: [b.dataset.tag] });
  else if (act === "addtag") changeTags({ action: "assign", keys: keysOf([a]), add: [b.dataset.tag] });
  else if (act === "addtyped") addTyped(a);
  else if (act.startsWith("note")) noteAction(act, a);
  else return false;
  return true;
}

/* Your note on a product (issue #304): what it's for, which avatar it's set up for, what you changed. Plain text in
   its details, folded away while there's none, and changed only after Edit; nothing's kept until Save. It's kept with
   your tags (on the product and its copies), so a refresh never clears it, and it's never in a shared set. The
   search finds its words, and note: searches notes alone. */
let NOTEEDIT = null;   // {key, text}: the product whose note is being written, as it's being written
const NOTE_MAX = 2000;
// A product's details: its note, or the box to write it in.
function noteSection(a) {
  const note = a.your_note || "", editing = NOTEEDIT && NOTEEDIT.key === a.tag_key;
  if (!editing) {
    return `<h3>${esc(tr("Note"))}</h3>` + (note
      ? `<p class="pnote" translate="no">${esc(note)}</p><div class="pnote-row"><button class="ghost sm" data-act="noteedit">${esc(tr("Edit"))}</button></div>`
      : `<div class="pnote-row"><button class="ghost sm" data-act="noteedit">${esc(tr("Add a note..."))}</button></div>`);
  }
  return `<h3>${esc(tr("Note"))}</h3><textarea class="pnote-box" data-pnote maxlength="${NOTE_MAX}" rows="4" ` +
      `placeholder="${esc(tr("What it's for, which avatar it's set up for, what you changed. Only you see it."))}" ` +
      `aria-label="${esc(tr("Your note on {0}", a.name))}">${esc(NOTEEDIT.text)}</textarea>` +
    `<div class="pnote-row"><button class="primary sm" data-act="notesave">${esc(tr("Save"))}</button>` +
    `<button class="ghost sm" data-act="notecancel">${esc(tr("Cancel"))}</button></div>`;
}
document.addEventListener("input", e => { if (e.target.matches("textarea[data-pnote]") && NOTEEDIT) NOTEEDIT.text = e.target.value; });
// Edit, Save or Cancel a product's note, from its details.
async function noteAction(act, a) {
  if (!a) return;
  // Draw its details again, and put the focus where it was (the box, or Edit).
  const redraw = focus => {
    showDetail(a, false);
    const el = document.querySelector(focus);
    if (el) el.focus();
  };
  if (act === "noteedit") {
    NOTEEDIT = { key: a.tag_key, text: a.your_note || "" };
    redraw("textarea[data-pnote]");
  } else if (act === "notecancel") {
    NOTEEDIT = null;
    redraw("[data-act=noteedit]");
  } else if (act === "notesave") {
    const text = (document.querySelector("textarea[data-pnote]") || {}).value ?? NOTEEDIT.text;
    const was = NOTEEDIT;
    NOTEEDIT = null;
    if (text.trim() === (a.your_note || "").trim()) { redraw("[data-act=noteedit]"); return; }
    if (!await changeTags({ action: "note", keys: keysOf([a]), note: text }, text.trim() ? tr("Saved the note.") : tr("Removed the note."))) {
      NOTEEDIT = { ...was, text }; redraw("textarea[data-pnote]");
    }
  }
}
// A tile's mark for a product with a note (issue #304).
const NOTE_MARK = `<span class="note-mark" title="Has a note" aria-hidden="true"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" ` +
  `stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 2.5h6.2l2.8 2.8v8.2h-9zM6 7.5h4M6 10h4"/></svg></span>`;
// The mark, on a product's tile when it has a note.
const noteMark = a => a.your_note ? NOTE_MARK : "";

// Show which tiles are selected, and the selection bar.
function markSelected() {
  const kind = onSetTiles() ? "sets" : "items";
  if (sel.kind !== kind) { sel.ids.clear(); sel.anchor = null; sel.kind = kind; }   // (products and sets aren't chosen together)
  const on = selecting();
  document.body.classList.toggle("selecting", on);
  $("#bulk").hidden = !on;
  for (const s of document.querySelectorAll(TILES())) {
    if (on) s.setAttribute("aria-pressed", String(sel.ids.has(tileId(s))));
    else s.removeAttribute("aria-pressed");
  }
  if (!on) { if (!selMenu || !selMenu.free) closeSelMenu(); return; }   // (a menu of a thing's own stays: a Local folder's)
  $("#bulkAll").hidden = $("#bulkDone").hidden = !!PJPICK.for;   // (choosing for a project: Add to project or Cancel)
  $("#bulkCount").textContent = PJPICK.for
    ? tr(sel.ids.size === 1 ? "1 selected for {1}" : "{0} selected for {1}", sel.ids.size.toLocaleString(), PJPICK.for.name)
    : tr(sel.ids.size === 1 ? "1 selected" : "{0} selected", sel.ids.size.toLocaleString());
  renderBulk();
}
// a stacked tile stands for every copy in it: choosing it chooses them all
const idsFor = id => (sel.kind === "items" && T.membersOf && T.membersOf(id)) || [id];
// Select a tile or unselect it (with its copies on other stores).
function toggleSelected(id) {
  const add = !sel.ids.has(id);
  for (const i of idsFor(id)) add ? sel.ids.add(i) : sel.ids.delete(i);
  sel.anchor = id;
  markSelected();
}
function selectRange(id) {   // Shift-click: everything shown from the last one chosen to this one
  const order = [...document.querySelectorAll(TILES())].map(tileId);
  const a = order.indexOf(sel.anchor), b = order.indexOf(id);
  if (a < 0 || b < 0) return toggleSelected(id);
  for (const i of order.slice(Math.min(a, b), Math.max(a, b) + 1)) for (const m of idsFor(i)) sel.ids.add(m);
  markSelected();
}
/** A click on a tile: true when it chose the tile (or a range) rather than opening it. */
function selectClick(e, slot) {
  const id = tileId(slot);
  if (e.shiftKey && sel.anchor != null && selecting()) { selectRange(id); return true; }
  if (e.ctrlKey || e.metaKey || sel.on || e.target.closest(".tick")) { toggleSelected(id); return true; }
  return false;
}
// Select every tile shown.
function selectAllShown() {
  for (const id of onSetTiles() ? ((SETS || {}).sets || []).map(x => x.id) : T.shown().map(T.id)) sel.ids.add(id);
  markSelected();
}
function setSelecting(on) {   // the Select button: a mode where every tap ticks (and Done ends it, and the selection)
  if (!on && PJPICK.for) return pickEnd();   // (Done or Escape while choosing for a project: back to it, as Cancel is)
  sel.on = on;
  if (!on) { sel.ids.clear(); sel.anchor = null; }
  $("#selectBtn").textContent = on ? tr("Done") : tr("Select");
  $("#selectBtn").setAttribute("aria-pressed", String(on));
  $("#selectBtn").hidden = !!PJPICK.for;   // (choosing for a project: the bar's Add to project and Cancel are the way out)
  if (on) T.closeDetail();
  T.render();   // (stacks open while in Select mode, so each copy can be chosen)
  markSelected();
}
// Stop selecting, with nothing selected.
const clearSelection = () => setSelecting(false);
// The selected products or sets.
const chosenItems = () => [...sel.ids].map(sel.kind === "sets" ? id => ((SETS || {}).sets || []).find(x => x.id === id) : T.byId).filter(Boolean);
// What can be done with the selection here: a project's choice, sets' or the page's own.
const actionsHere = () => PJPICK.for ? (sel.kind === "items" ? PICK_ACTIONS() : {}) : sel.kind === "sets" ? SET_TILE_ACTIONS() : T.actions();

/* what to do with the selection: the bar's buttons and menus, and the same menu on a right-click */
function renderBulk() {
  const { main = [], groups = [] } = actionsHere();
  const none = !sel.ids.size;
  $("#bulkActs").innerHTML =
    main.map((m, i) => `<button class="${m.primary ? "primary" : "ghost"} sm" data-main="${i}"${none ? " disabled" : ""}>${esc(tr(m.label))}</button>`).join("") +
    groups.filter(g => g.items.length).map(g => `<button class="ghost sm menu-btn" data-group="${esc(g.name)}" aria-haspopup="menu" ` +
      `aria-expanded="false"${none ? " disabled" : ""}>${esc(tr(g.name))}</button>`).join("") +
    (PJPICK.for ? `<button class="ghost sm" data-pickcancel>${esc(tr("Cancel"))}</button>` : "");
}
// Do one of the selection's actions with what's selected.
function runAction(item) {
  closeSelMenu();
  if (item.free) return item.run();   // (one that isn't about the chosen products: a project's own, say)
  const chosen = chosenItems();
  if (!chosen.length) { toast("Select some products first."); return; }
  item.run(chosen);
}
let selMenu = null;   // {el, from, since, free}: the open menu
// Close the selection's menu, focusing the button that opened it when asked.
function closeSelMenu(refocus = false) {
  if (!selMenu) return;
  const { el, from } = selMenu;
  selMenu = null;
  el.remove();
  if (from && from.setAttribute) from.setAttribute("aria-expanded", "false");
  if (refocus && from && from.focus) from.focus();
}
/** Open a menu of these groups' actions: under a bar button (from), or where the pointer is (at: {x, y}). */
// Text size (Settings) zooms the whole page. What the page reads of where things are (getBoundingClientRect, a click's
// clientX) is in the window's own pixels, but a fixed element's left and top, and its offsetWidth, are in the page's
// zoomed ones: positions are worked out in the window's pixels and divided by the zoom as they're set. (Without it,
// at 130% a menu opened near the window's edge went off it.)
const pageZoom = () => parseFloat(document.documentElement.style.zoom) || 1;
// Open the selection's menu: by a button, or at the pointer on a right-click.
function openSelMenu(groups, from, at) {
  closeSelMenu();
  groups = groups.filter(g => g.items.length);
  if (!groups.length) return;
  const el = document.createElement("div");
  el.className = "selmenu"; el.setAttribute("role", "menu");
  const items = [];
  el.innerHTML = groups.map((g, gi) => (groups.length > 1 && g.name ? `<p class="selmenu-h" role="presentation">${esc(tr(g.name))}</p>` : "") +
    g.items.map(it => { items.push(it); return `<button role="menuitem" class="${it.danger ? "danger" : ""}" data-i="${items.length - 1}"` +
      `${it.raw ? ' translate="no"' : ""}>${esc(it.raw ? it.label : tr(it.label))}</button>`; }).join("") +
    (gi < groups.length - 1 ? `<hr role="separator">` : "")).join("");
  document.body.appendChild(el);
  selMenu = { el, from, since: performance.now(), free: items.every(it => it.free) };   // (free: about no selection)
  const r = from ? from.getBoundingClientRect() : { left: at.x, right: at.x, top: at.y, bottom: at.y };
  const z = pageZoom(), w = el.offsetWidth * z, h = el.offsetHeight * z, vw = window.innerWidth, vh = window.innerHeight;
  const below = from ? r.top - h - 6 >= 8 ? r.top - h - 6 : r.bottom + 6 : (r.bottom + h + 8 > vh ? r.top - h : r.bottom);   // the bar is low: open above it
  el.style.left = Math.max(8, Math.min(r.left, vw - w - 8)) / z + "px";
  el.style.top = Math.max(8, Math.min(below, vh - h - 8)) / z + "px";
  if (from) from.setAttribute("aria-expanded", "true");
  el.addEventListener("click", e => { const b = e.target.closest("[data-i]"); if (b) runAction(items[+b.dataset.i]); });
  el.addEventListener("keydown", e => {
    const all = [...el.querySelectorAll("[role=menuitem]")], i = all.indexOf(document.activeElement);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); all[(i + (e.key === "ArrowDown" ? 1 : all.length - 1)) % all.length].focus(); }
    else if (e.key === "Home" || e.key === "End") { e.preventDefault(); all[e.key === "Home" ? 0 : all.length - 1].focus(); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); closeSelMenu(true); }
    else if (e.key === "Tab") closeSelMenu();
  });
  const first = el.querySelector("[role=menuitem]");
  if (first) first.focus({ preventScroll: true });
}
/** Everything there is to do with the selection, for a right-click: the bar's main actions, then its menus. */
function allActions() {
  const { main = [], groups = [] } = actionsHere();
  return [...(main.length ? [{ name: "", items: main }] : []), ...groups];
}
// The selection bar's buttons and menus, and selecting with a click, Shift, Ctrl and the keys.
/* ---------- drag and drop (issue #281). A product dropped on another makes a set of them (those chosen with it go
   too), and on Sets and Wishlists it's added to a set you choose; a project dropped on another makes a folder of
   them (or goes in the other's folder), and on a folder it goes in it. What a drop will do shows on what's under it
   as you drag; Escape (the browser's own) or letting go anywhere else does nothing. Right-click does it all too. */
const DRAG = { what: "", ids: [], over: null };
const POINTER_DRAG = { source: null, id: null, x: 0, y: 0, active: false, suppressUntil: 0 };
// The products a tile drags: those chosen with it, or it alone.
function dragProducts(slot) {
  const id = tileId(slot);
  if (sel.kind === "items" && sel.ids.has(id)) return chosenItems();
  const a = T.byId(id);
  return a ? [a] : [];
}
// What dropping here would do: { el (what's under it), hint (said on it), run }, or null for nothing.
function dropTarget(el) {
  if (!el || !el.closest) return null;
  if (DRAG.what === "products") {
    const list = DRAG.ids.map(T.byId).filter(Boolean);
    // your own (Local's) dropped on one of Local's folders, in its filters or a tile in the grid, goes in it (issue #479)
    const folder = el.closest("#localFolders [data-lgroup], #grid .lf-tile[data-lgroup]"), own = list.filter(a => a.store === "Local");
    if (folder && own.length && typeof moveToLocalFolder === "function")
      return { el: folder, hint: tr("Put in {0}", folder.dataset.lgroup), run: () => moveToLocalFolder(folder.dataset.lgroup, own) };
    if (!featureOn("sets")) return null;   // (a drop makes a set, or adds to one)
    const slot = el.closest("#grid .slot[draggable=true]");
    if (slot && !DRAG.ids.includes(tileId(slot)) && T.byId(tileId(slot)))
      return { el: slot, hint: tr("Make a set with these"), run: () => addToSet([...list, T.byId(tileId(slot))], "new") };
    const sets = el.closest('#storeSeg [data-store="Sets"], .apptabs a[href="/#store=Sets"]');
    if (sets) return { el: sets, hint: tr("Add to a set..."), run: () => addToAnotherSet(list) };
    return null;
  }
  if (DRAG.what === "project") {
    const path = DRAG.ids[0], mine = (PJ.data.projects || []).find(p => p.path === path) || {};
    const folder = el.closest("#projectsBody [data-folder]");
    if (folder && folder.dataset.folder !== (mine.folder || ""))
      return { el: folder, hint: tr("Move into {0}", folder.dataset.folder), run: () => pjOrganizeSome(path, { folder: folder.dataset.folder }) };
    const other = el.closest("#projectsBody [data-path][draggable=true]");
    const them = other && (PJ.data.projects || []).find(p => p.path === other.dataset.path);
    if (!them || them.path === path) return null;
    if (them.folder && them.folder !== mine.folder)   // (already in a folder: this one goes in it too)
      return { el: other, hint: tr("Move into {0}", them.folder), run: () => pjOrganizeSome(path, { folder: them.folder }) };
    if (them.folder) return null;
    return { el: other, hint: tr("Make a folder with these"), run: () => pjFolderOf([path, them.path]) };
  }
  return null;
}
// Two projects dropped on each other: a new folder, named now, with both in it.
async function pjFolderOf(paths) {
  const name = (await askName("Name the new folder", "", { max: 60 })).trim();
  if (!name) return;
  for (const path of paths) {
    const r = await apiPost("/api/vpm/organize", { path, folder: name });
    if (!r.ok) { toast(r.data.error || tr("That can't be done.")); break; }
  }
  return loadProjects();
}
// Show what a drop would do on what's under the pointer (and nothing on what it's left).
function dropShow(t) {
  if (DRAG.over === (t && t.el)) return;
  if (DRAG.over) { DRAG.over.classList.remove("drop-on"); delete DRAG.over.dataset.dropHint; }
  DRAG.over = t ? t.el : null;
  if (t) { t.el.classList.add("drop-on"); t.el.dataset.dropHint = t.hint; }
}
// The drag is over: nothing marked any more.
function dragDone() { dropShow(null); DRAG.what = ""; DRAG.ids = []; }
// What's dragged looks like, under the pointer (issue #419): the first product's picture (blurred where its tile's is)
// and name, and how many more go with it; or a project's initials in its kind's colour, and its name.
function dragLooks(source) {
  if (DRAG.what === "project") {
    const p = (PJ.data.projects || []).find(x => x.path === DRAG.ids[0]) || { name: pjNamed(DRAG.ids[0]) };
    return { kind: "project", name: p.name || "", initials: initials(p.name || ""), hue: pjHue(p.type) };
  }
  const first = T.byId(tileId(source)) || T.byId(DRAG.ids[0]) || {}, img = source.querySelector(".art img");
  return { kind: "product", name: first.name || "", src: img ? img.currentSrc || img.src : "", initials: initials(first.name || ""),
           blur: !!first.adult && document.documentElement.dataset.adult !== "show", more: Math.max(0, DRAG.ids.length - 1) };
}
// Internal grouping uses pointer events too: native desktop drop interception can swallow HTML drag events.
function wirePointerDragging() {
  // Release the captured pointer and forget the source without changing the user's selection.
  const reset = () => {
    const source = POINTER_DRAG.source;
    if (source && source.hasPointerCapture(POINTER_DRAG.id)) source.releasePointerCapture(POINTER_DRAG.id);
    POINTER_DRAG.source = null; POINTER_DRAG.id = null; POINTER_DRAG.active = false;
    document.documentElement.classList.remove("hoard-dragging");
    HoardUI.drag.end();
  };
  document.addEventListener("pointerdown", e => {
    if (e.button !== 0 || e.pointerType === "touch") return;   // touch keeps normal scrolling
    const source = e.target.closest && e.target.closest('#grid .slot[draggable=true], #projectsBody [data-path][draggable=true]');
    if (!source) return;
    Object.assign(POINTER_DRAG, { source, id: e.pointerId, x: e.clientX, y: e.clientY, active: false });
  });
  document.addEventListener("pointermove", e => {
    if (!POINTER_DRAG.source || e.pointerId !== POINTER_DRAG.id) return;
    if (!POINTER_DRAG.active) {
      if (Math.hypot(e.clientX - POINTER_DRAG.x, e.clientY - POINTER_DRAG.y) < 7) return;
      const source = POINTER_DRAG.source;
      if (source.matches("#grid .slot")) {
        const list = dragProducts(source);
        if (!list.length) { reset(); return; }
        Object.assign(DRAG, { what: "products", ids: list.map(T.id) });
      } else Object.assign(DRAG, { what: "project", ids: [source.dataset.path] });
      POINTER_DRAG.active = true; source.setPointerCapture(e.pointerId);
      document.documentElement.classList.add("hoard-dragging");
      HoardUI.drag.start(dragLooks(source), e.clientX, e.clientY);
    }
    HoardUI.drag.move(e.clientX, e.clientY);
    e.preventDefault();
    dropShow(dropTarget(document.elementFromPoint(e.clientX, e.clientY)));
  });
  document.addEventListener("pointerup", e => {
    if (!POINTER_DRAG.source || e.pointerId !== POINTER_DRAG.id) return;
    const active = POINTER_DRAG.active;
    const target = active ? dropTarget(document.elementFromPoint(e.clientX, e.clientY)) : null;
    reset();
    if (!active) return;
    POINTER_DRAG.suppressUntil = performance.now() + 400;
    dragDone(); e.preventDefault();
    if (target) target.run();
  });
  document.addEventListener("pointercancel", () => { reset(); dragDone(); });
  // the window let go of mid-drag (another program taken up, the button let go there): nothing is dropped, and what
  // was dragged doesn't stay on the page
  addEventListener("blur", () => { if (POINTER_DRAG.source) { reset(); dragDone(); } });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && POINTER_DRAG.source) { reset(); dragDone(); }
  });
  document.addEventListener("click", e => {
    // A drag's synthesized click must not open the source product after grouping it.
    if (performance.now() < POINTER_DRAG.suppressUntil && e.target.closest('#grid .slot, #projectsBody [data-path]')) {
      POINTER_DRAG.suppressUntil = 0; e.preventDefault(); e.stopImmediatePropagation();
    }
  }, true);
}
// Dragging products and projects, and dropping them on each other (issue #281).
function wireDragging() {
  wirePointerDragging();
  document.addEventListener("dragstart", e => {
    if (POINTER_DRAG.source) { e.preventDefault(); return; }   // the pointer path owns in-window drags (#313)
    const el = e.target.closest ? e.target : e.target.parentElement;
    const slot = el && el.closest("#grid .slot[draggable=true]"), project = !slot && el && el.closest("#projectsBody [data-path][draggable=true]");
    if (slot) {
      const list = dragProducts(slot);
      if (!list.length) return;
      Object.assign(DRAG, { what: "products", ids: list.map(T.id) });
      e.dataTransfer.effectAllowed = "copy";
      e.dataTransfer.setData("text/plain", list.map(a => a.name).join("\n"));
    } else if (project) {
      Object.assign(DRAG, { what: "project", ids: [project.dataset.path] });
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", pjNamed(project.dataset.path));
    }
  });
  document.addEventListener("dragover", e => {
    if (!DRAG.what) return;
    const t = dropTarget(e.target);
    dropShow(t);
    if (t) { e.preventDefault(); e.dataTransfer.dropEffect = DRAG.what === "products" ? "copy" : "move"; }
  });
  document.addEventListener("drop", e => {
    if (!DRAG.what) return;
    const t = dropTarget(e.target);
    dragDone();
    if (!t) return;
    e.preventDefault();
    e.stopImmediatePropagation();   // (not a page dropped to import)
    t.run();
  }, true);
  document.addEventListener("dragend", dragDone);
}
// Choosing several products or sets, and what's done with them (the bar, its menus and a right-click).
function wireSelection() {
  wireDragging();
  $("#bulk").addEventListener("click", e => {
    const m = e.target.closest("[data-main]"), g = e.target.closest("[data-group]");
    if (e.target.closest("[data-pickcancel]")) pickEnd();
    else if (m) runAction(actionsHere().main[+m.dataset.main]);
    else if (g) {
      if (selMenu && selMenu.from === g) { closeSelMenu(); return; }
      openSelMenu(actionsHere().groups.filter(x => x.name === g.dataset.group), g);
    }
  });
  $("#selectBtn").addEventListener("click", () => setSelecting(!sel.on));
  $("#bulkDone").addEventListener("click", clearSelection);
  $("#bulkAll").addEventListener("click", selectAllShown);
  const menuFor = (slot, at) => {   // a right-click on a tile not chosen chooses just it, as file managers do
    const id = tileId(slot);
    if (!sel.ids.has(id)) { sel.ids.clear(); for (const i of idsFor(id)) sel.ids.add(i); sel.anchor = id; markSelected(); }
    openSelMenu(allActions(), null, at);
  };
  for (const [box, tiles] of [[$("#grid"), ".slot"], [$("#setView"), ".settile"]]) {   // products' tiles, and sets'
    box.addEventListener("contextmenu", e => {
      const slot = e.target.closest(tiles); if (!slot) return;
      e.preventDefault();
      menuFor(slot, { x: e.clientX, y: e.clientY });
    });
    box.addEventListener("keydown", e => {   // the menu key, or Shift+F10, on a tile
      const slot = e.target.closest(tiles);
      if (!slot || !(e.key === "ContextMenu" || (e.key === "F10" && e.shiftKey))) return;
      e.preventDefault();
      const r = slot.getBoundingClientRect();
      menuFor(slot, { x: r.left + 12, y: r.top + 12 });
    });
  }
  // In Hoard's own window the web view's menu (Back, Refresh, Save as, Print...) has no place (issue #344): a
  // right-click that isn't Hoard's own does nothing, but in a box you type in, which keeps its cut, copy and paste.
  // In your browser, the browser's menu is yours.
  document.addEventListener("contextmenu", e => {
    if (e.defaultPrevented || !inOwnWindow()) return;
    const el = e.target.closest ? e.target : e.target.parentElement;
    if (el && el.closest('textarea, [contenteditable]:not([contenteditable="false"]), input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([type=file])')) return;
    e.preventDefault();
  });
  document.addEventListener("pointerdown", e => { if (selMenu && !selMenu.el.contains(e.target) && e.target !== selMenu.from) closeSelMenu(); }, true);
  window.addEventListener("resize", () => closeSelMenu());
  // scrolling closes the menu, but not the page settling as it opens: the bar appearing for a right-clicked tile can
  // move the page a little, and that closed the menu as it opened (near the end of the grid, the menu never showed)
  document.addEventListener("scroll", () => { if (selMenu && performance.now() - selMenu.since > 300) closeSelMenu(); }, true);
  document.addEventListener("keydown", e => {
    const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName) || document.querySelector("dialog[open]");
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a" && !typing) { e.preventDefault(); selectAllShown(); }
  });
}

/* the bar (issues #203 and #219): its Menu (Tags, Stores or Rescan, and Settings), and fitting it to the window */
function closeBarMenu(refocus = false) {
  const m = $("#barMenu");
  if (!m || m.hidden) return;
  m.hidden = true;
  $("#menuBtn").setAttribute("aria-expanded", "false");
  $(".bar").classList.remove("menu-up");
  if (refocus) $("#menuBtn").focus();
}
// Open the top bar's menu (focusing its first item when it was opened with the keyboard).
function openBarMenu(first = false) {
  const m = $("#barMenu");
  m.hidden = false;
  $("#menuBtn").setAttribute("aria-expanded", "true");
  $(".bar").classList.add("menu-up");   // (above an open panel and its shade, which the menu drops over)
  if (first) menuItems()[0].focus();
}
// The Menu's items, as shown (Hoard's links are among them only when the bar has no room for them).
const menuItems = () => [...$("#barMenu").querySelectorAll("button, a")].filter(el => el.getClientRects().length);
/** Which way the bar fits: "centre" (a wide window: the search in the middle of it), "" (the search beside the logo
 *  and the pages, Hoard's links and the tools on the other side), "rows" (the sides on one row, the search under them)
 *  or "stack" (each side on a row of its own, then the search). Hoard's links (issue #270) go in the Menu
 *  (data-links="menu") when the bar has no room for them beside the search. Worked out from how wide each side is on
 *  one line, which doesn't change with the way it's laid out, so it doesn't flip back and forth. */
function fitBar() {
  const bar = $(".bar");
  if (!bar || !bar.offsetWidth) return;
  const scale = pageZoom();   // (the parts' sizes are in the window's pixels, the bar's own lengths in the page's: see pageZoom)
  // An element's CSS sizes, added up, in pixels.
  const px = (el, ...props) => props.reduce((n, p) => n + (parseFloat(getComputedStyle(el)[p]) || 0), 0) * scale;
  // How wide an element needs to be: a group of the bar's, its parts added up.
  const wide = el => {
    if (el.hidden || getComputedStyle(el).display === "none") return 0;
    if (!el.matches(".bar-side, .apptabs, .tools, .bar-links")) return el.getBoundingClientRect().width + px(el, "marginLeft", "marginRight");
    const parts = [...el.children].map(wide).filter(w => w > 0);
    return parts.reduce((n, w) => n + w, 0) + px(el, "columnGap") * Math.max(0, parts.length - 1);
  };
  const [left, right] = [...bar.querySelectorAll(":scope > .bar-side")].map(wide);
  const links = bar.querySelector(".bar-links"), linksWide = links ? wide(links) : 0;   // (measured in the Menu too)
  const sideGap = links && linksWide ? px(links.parentElement, "columnGap") : 0;
  const room = bar.getBoundingClientRect().width - px(bar, "paddingLeft", "paddingRight"), gap = px(bar, "columnGap");
  // a wide window: the search in the middle of it (both sides as wide as the wider one, the search what's left, up to
  // its whole width); else beside the logo, as wide as there's room for
  const fitOf = right => {
    const middle = Math.min(560 * scale, room - 2 * Math.max(left, right) - 2 * gap);
    return [middle >= 420 * scale ? "centre" : left + right + 2 * gap + 220 * scale <= room ? "" : left + right + gap <= room ? "rows" : "stack", middle];
  };
  let [fit, middle] = fitOf(right), folded = false;
  if (linksWide && fit !== "centre" && fit !== "") {   // (no room beside the search: Hoard's links go in the Menu)
    [fit, middle] = fitOf(right - linksWide - sideGap);
    folded = true;
  }
  bar.style.setProperty("--bar-middle", `${Math.floor(Math.max(0, middle) / scale)}px`);
  if ((bar.dataset.fit || "") !== fit) { if (fit) bar.dataset.fit = fit; else delete bar.dataset.fit; }
  if ((bar.dataset.links === "menu") !== folded) { if (folded) bar.dataset.links = "menu"; else delete bar.dataset.links; }
}
// The top bar's menu button and its keys, and fitting the bar to the window.
function wireBar() {
  const btn = $("#menuBtn"), menu = $("#barMenu"), wrap = btn.parentElement;
  btn.addEventListener("click", e => menu.hidden ? openBarMenu(e.detail === 0) : closeBarMenu());   // (detail 0: Enter or Space)
  btn.addEventListener("keydown", e => {
    if (e.key === "ArrowDown") { e.preventDefault(); openBarMenu(true); }
    else if (e.key === "Escape" && !menu.hidden) { e.preventDefault(); e.stopPropagation(); closeBarMenu(); }
  });
  menu.addEventListener("click", e => { if (e.target.closest("button, a")) closeBarMenu(true); });   // (after the item's own)
  menu.addEventListener("keydown", e => {
    const all = menuItems(), i = all.indexOf(document.activeElement);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); all[(i + (e.key === "ArrowDown" ? 1 : all.length - 1)) % all.length].focus(); }
    else if (e.key === "Home" || e.key === "End") { e.preventDefault(); all[e.key === "Home" ? 0 : all.length - 1].focus(); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); closeBarMenu(true); }
  });
  wrap.addEventListener("focusout", e => { if (!wrap.contains(e.relatedTarget)) closeBarMenu(); });
  document.addEventListener("pointerdown", e => { if (!wrap.contains(e.target)) closeBarMenu(); }, true);
  // the bar, and each part of it that grows with its words (the language, the Tasks count, the text size)
  let soon = 0;
  // Fit the bar again, on the next frame.
  const refit = () => { cancelAnimationFrame(soon); soon = requestAnimationFrame(fitBar); };
  const sizes = new ResizeObserver(refit);
  for (const el of [$(".bar"), ...document.querySelectorAll(".bar .brand, .bar .apptabs, .bar .tools, .bar .bar-links")]) sizes.observe(el);
  if (document.fonts) document.fonts.ready.then(refit);
  fitBar();
}
async function bulkTag(mode) {   // a tag to add to, or take off, what's selected
  const chosen = chosenItems();
  if (!chosen.length) { toast("Select some products first."); return; }
  const on = new Map();   // (taking one off: the tags they have, and how many of them have each)
  if (mode === "remove") for (const a of chosen) for (const x of a.tags || []) on.set(x, (on.get(x) || 0) + 1);
  const suggest = mode === "add" ? ((DATA.tagset || {}).tags || []).map(x => ({ name: x.name, count: x.count }))
    : [...on].map(([name, count]) => ({ name, count })).sort((x, y) => y.count - x.count || coll.compare(x.name, y.name));
  const t = (await askName(mode === "add" ? "Add a tag to the selected products" : "Take a tag off the selected products", "",
                           { max: 40, icon: "tag", prefix: "#", suggest, create: mode === "add",
                             hint: tr("{0} selected", chosen.length) })).trim();
  if (!t) return;
  const n = mode === "remove" ? on.get(t) || chosen.length : chosen.length, what = tr(n === 1 ? "1 product" : "{0} products", n), tag = "#" + t.toLowerCase();
  await changeTags({ action: "assign", keys: keysOf(chosen), [mode]: [t] },
                   mode === "add" ? `Added ${tag} to ${what}.` : `Removed ${tag} from ${what}.`);
}
const TAG_ACTIONS = { name: "Tags", items: [{ label: "Add a tag...", run: () => bulkTag("add") },
                                            { label: "Remove a tag...", run: () => bulkTag("remove") }] };
// Mark as 18+, or It isn't for adults, for the products chosen, on both pages (issues #311 and #338): your word, which
// wins over what their store and tags say, as it does in a product's details. Each is offered when it would change
// one of them: both, when some are for adults and some aren't.
function ADULT_ACTIONS() {
  if (!featureOn("adult")) return [];   // (Products for adults turned off: none are shown, and none are marked)
  const chosen = sel.kind === "items" ? chosenItems().filter(a => a.tag_key) : [];
  const some = chosen.some(a => a.adult), every = chosen.length > 0 && chosen.every(a => a.adult);
  return [...(every ? [] : [{ label: "Mark as 18+", run: list => markAdult(list, "adult") }]),
          ...(some ? [{ label: "It isn't for adults", run: list => markAdult(list, "not_adult") }] : [])];
}
// Keep your word for these products: for adults ("adult") or not ("not_adult").
async function markAdult(list, kind) {
  const keys = [...new Set(list.filter(a => a && a.tag_key).map(a => a.tag_key))];
  if (!keys.length) { toast("Select some products first."); return; }
  if (!(await adultMarked(keys, kind))) return;   // (said no to: they stay chosen, to try again)
  sel.ids.clear(); T.render();   // (done with them, as with Archive and Hide)
  const one = keys.length === 1;
  toast(kind === "adult" ? (one ? tr("Marked as 18+.") : tr("Marked {0} products as 18+.", keys.length))
                         : (one ? tr("Marked as not for adults.") : tr("Marked {0} products as not for adults.", keys.length)));
}
// Issue #450: the products marked 18+ (by you, their store, or their tags and name) that aren't in Hidden yet, by
// their product keys, from both pages' data: what Bring in all 18+ products moves there. Not one you said isn't for
// adults (it isn't marked), nor one in Removed, which stays out of the library.
function adultToHide() {
  const cache = APP.cache || {}, keys = new Set();
  for (const a of [...((cache.library || {}).items || []), ...((cache.downloads || {}).assets || [])])
    if (a && a.adult && a.tag_key && a.mark !== "hidden" && a.mark !== "removed") keys.add(a.tag_key);
  return [...keys];
}
// Bring in all 18+ products (the Hidden view, unlocked): every product marked 18+ is hidden in one step, after saying
// how many. Whether any were.
async function hideAllAdult() {
  const keys = adultToHide(), one = keys.length === 1;
  if (!keys.length) { toast("All products marked 18+ are already in Hidden."); return false; }
  if (!await ask(tr(one ? "Hide 1 product marked 18+? It goes to Hidden, behind your PIN." : "Hide {0} products marked 18+? They go to Hidden, behind your PIN.", keys.length) +
                 " " + tr("Products you said aren't for adults stay where they are."), "Hide them")) return false;
  for (let i = 0; i < keys.length; i += 5000) {   // (the most /api/marks takes at once)
    const r = await apiPost("/api/marks", { kind: "hidden", keys: keys.slice(i, i + 5000), on: true });
    if (!r.ok) { toast(r.data.error || "That didn't work."); await load(); return false; }
  }
  sel.ids.clear(); await load();
  toast(tr(one ? "Hid 1 product marked 18+." : "Hid {0} products marked 18+.", keys.length));
  return true;
}
// Issue #443: your word on these products (kind: "adult" or "not_adult") shows the moment you give it, on both pages
// (each tile's blur and 18+ mark, and the details), and Hoard keeps it; the library's read again behind it, not
// before (that took a few seconds in a large one). Said no to, it goes back as it was. Whether Hoard kept it.
async function adultMarked(keys, kind) {
  if (kind === "adult" && !featureOn("adult")) {   // (Products for adults off: they go from the page, as it's read again)
    const r = await apiPost("/api/marks", { kind, keys, on: true });
    if (!r.ok) { toast(r.data.error || "That didn't work."); return false; }
    await T.reload();
    return true;
  }
  const want = new Set(keys), was = [];
  for (const view of Object.values(APP.views))
    for (const a of (view.DATA && (view.DATA.items || view.DATA.assets)) || [])
      if (want.has(a.tag_key)) {
        was.push([a, a.adult, a.adult_from, a.not_adult]);
        Object.assign(a, kind === "adult" ? { adult: true, adult_from: "you", not_adult: false }
                                          : { adult: false, adult_from: null, not_adult: true });   // (adult.why's "you")
      }
  // The page drawn again with them as they are now: the tiles, and the details when one of them is open.
  const redraw = () => {
    T.render();
    const open = T.open && T.open();
    if (open && want.has(open.tag_key)) showDetail(open, false);
  };
  redraw();
  const r = await apiPost("/api/marks", { kind, keys, on: true });
  if (!r.ok) {
    for (const [a, adult, from, not] of was) Object.assign(a, { adult, adult_from: from, not_adult: not });
    redraw();
    toast(r.data.error || "That didn't work.");
    return false;
  }
  T.reload();   // (behind it: what else the mark changes, such as a set's own 18+)
  return true;
}

/* ---------- the search's prefixes (issue #220): one kind of thing, as creator:mochi, tag:hoodie or settings:language.
   Products are filtered by creator, tag, store, type, your note (issue #304) and set; a set, a project or a setting is a place to go, offered
   under the box as you type it (with the prefixes' guide while the box is empty: issue #221). */
const SEARCH_KINDS = [   // [kind, its prefixes (the first is the one shown), what it finds, an example]
  ["creator", ["creator", "by"], "Products by a creator", "creator:mochi"],
  ["tag", ["tag", "#"], "Products with a tag", "tag:hoodie"],
  ["store", ["store", "on"], "Products from a store", "store:booth"],
  ["type", ["type", "kind"], "Products of a kind: avatars, clothing, or a kind of file", "type:avatar"],
  ["note", ["note"], "Products whose notes contain these words", "note:quest"],
  ["set", ["set", "in"], "A set or wishlist: go to it, or see what's in it", "set:winter"],
  ["project", ["project", "pj"], "A project, to open", "project:my avatar"],
  ["settings", ["settings", "s"], "A setting, to change", "settings:language"],
];
// Another site's own search, for what's typed after its prefix (issue #271): the sites a wishlist's Find more to add
// offers (STORE_SEARCHES), opened in your browser. Hoard never reads them itself.
const SITE_KINDS = [   // [the site, its prefix, what it does, an example]
  ["nexyy", "nexyy", "Search Nexyy, which searches the stores", "nexyy:hoodie"],
  ["booth", "booth", "Search Booth", "booth:hoodie"],
  ["gumroad", "gumroad", "Search Gumroad", "gumroad:hoodie"],
  ["jinxxy", "jinxxy", "Search Jinxxy", "jinxxy:hoodie"],
  ["itch", "itch", "Search itch.io", "itch:shader"]];
// A box that starts with a site's prefix: everything after it is what to search that site for.
const SITE_SEARCH = new RegExp(`^\\s*(${SITE_KINDS.map(k => k[1]).join("|")}):(.*)$`, "is");
const SEARCH_PREFIX = new Map(SEARCH_KINDS.flatMap(([kind, names]) => names.map(n => [n, kind])));
const SEARCH_TOKEN = /([a-z]+):("([^"]*)"?|(\S*))|"([^"]*)"?|(\S+)/gi;
/** What a search asks for: its plain words, and each kind's values (all lower case, as norm has them). A search of
 *  another site (nexyy:...) asks nothing of your products. */
function parseSearch(q) {
  const out = { words: [] };
  for (const [kind] of SEARCH_KINDS) out[kind] = [];
  if (SITE_SEARCH.test(String(q || ""))) return out;
  for (const m of String(q || "").matchAll(SEARCH_TOKEN)) {
    const kind = m[1] && SEARCH_PREFIX.get(m[1].toLowerCase());
    if (kind) { const v = norm(m[3] ?? m[4]).trim(); if (v) out[kind].push(v); continue; }
    const word = norm(m[5] ?? m[6] ?? m[0]).trim();   // (an address's https: isn't a prefix: it's a word)
    if (word.length > 1 && word.startsWith("#")) out.tag.push(word.slice(1));
    else if (word) out.words.push(word);
  }
  return out;
}
/** The prefixed part being typed at the end of the box, if any: { kind, value, at (where it starts) }; for another
 *  site's search, kind "site:<site>" and raw, the words as typed. */
function searchTail(q) {
  const site = String(q).match(SITE_SEARCH);
  if (site) return { kind: "site:" + site[1].toLowerCase(), value: "", raw: site[2].trim().replace(/^"(.*?)"?$/s, "$1").trim(), at: 0 };
  let last = null;
  for (const m of String(q).matchAll(SEARCH_TOKEN)) last = m;
  if (!last || last.index + last[0].length !== q.length || /\s$/.test(q)) return null;
  const kind = last[1] ? SEARCH_PREFIX.get(last[1].toLowerCase())
    : last[6] && last[6].startsWith("#") ? "tag" : null;
  if (!kind) return null;
  return { kind, value: norm(last[1] ? (last[3] ?? last[4]) : last[6].slice(1)).trim(), at: last.index };
}
let searchMemo = { q: null, of: null, s: null };
function searchFor(q) {   // (once for each search, not each product)
  if (searchMemo.q !== q || searchMemo.of !== DATA.sets) {
    const s = parseSearch(q);
    s.sets = s.set.map(v => new Set((DATA.sets || []).filter(x => norm(x.name).includes(v)).flatMap(x => x.items || [])));
    searchMemo = { q, of: DATA.sets, s };
  }
  return searchMemo.s;
}
// The words a product's store is found by (its id and its name).
const storeWords = a => [norm(a.store), norm(STORE_NAMES[String(a.store).toLowerCase()] || a.store)];
/** A product's kinds, for type: in the search box: what it is (its type: Avatar, Clothing...), in English and as
 *  shown, and its kinds of file (Downloads). */
function itemKinds(a) {
  return [...(a.types || []).map(norm), ...(a.type ? [a.type, norm(tr(PRODUCT_TYPES[a.type] || a.type))] : [])];
}
/** Does a product answer the search box? Plain words anywhere in it; a prefix's value in that one part of it. */
function searchMatches(a, q) {
  const s = searchFor(q);
  for (const w of s.words) if (!a.hay.includes(w)) return false;
  for (const v of s.creator) if (!norm(a.creator).includes(v)) return false;
  for (const v of s.tag) if (![...(a.tags || []), ...(a.suggested || [])].some(t => norm(t).includes(v))) return false;
  for (const v of s.store) if (!storeWords(a).some(w => w.includes(v))) return false;
  for (const v of s.type) if (!itemKinds(a).some(k => k.includes(v))) return false;
  for (const v of s.note) if (!norm(a.your_note || "").includes(v)) return false;
  for (const keys of s.sets) if (!keys.has(a.tag_key)) return false;
  return true;   // (project: and settings: are places to go, under the box: they don't filter products)
}

// what's offered under the box: the prefixes' guide, or the things the prefix being typed could be
const SEARCH_MORE = 8;
let searchProjects = null;   // Projects' list, read when project: is first typed
function settingsPlaces() {   // each part and setting of Settings, by the words it shows (in the page's language)
  const panel = $("#settingsPanel"), out = [];
  if (!panel) return out;
  let card = "", part = "";   // (a card's title, issue #421, then each of its settings' names, their h4s)
  for (const el of panel.querySelectorAll("h3, h4, label, [role=radiogroup][aria-label]")) {
    const shut = el.closest("[hidden]");
    if (shut && shut !== panel) continue;   // (not on this computer, or not now)
    if (el.tagName === "H3") { card = part = el.textContent.trim(); out.push({ el, name: card, part: "" }); continue; }
    if (el.tagName === "H4") { part = el.textContent.trim(); out.push({ el, name: part, part: card }); continue; }
    if (el.tagName === "LABEL" && el.closest("[role=radiogroup]")) continue;   // (one choice of a group: the group is enough)
    if (el.matches(".set-switch")) { out.push({ el, name: el.querySelector("b").textContent.trim(), part: card }); continue; }
    const words = el.cloneNode(true);
    for (const n of words.querySelectorAll("select, option, textarea, .hint, button")) n.remove();
    const name = (el.getAttribute("aria-label") || words.textContent).replace(/\s+/g, " ").trim();
    if (name && name.length <= 90) out.push({ el, name, part });
  }
  return out;
}
// Open Settings, at one of its parts.
async function openSettingsAt(el) {
  await openSettings(true);
  if ($("#settingsPanel").hidden) return;
  el.scrollIntoView({ block: "center" });
  const control = el.matches("input, select, textarea") ? el : el.querySelector("input:not([type=hidden]), select, textarea");
  if (control) control.focus({ preventScroll: true });
  el.classList.add("found");
  setTimeout(() => el.classList.remove("found"), 2400);
}
async function searchOffers(tail) {   // [{ text, sub, fill (the box's new text) or go (a place to go) }]
  const v = tail.value, has = s => norm(s).includes(v);
  // The commonest of some values, with how many have each, for the search box's suggestions.
  const counted = values => {
    const n = new Map();
    for (const x of values) if (x && has(x)) n.set(x, (n.get(x) || 0) + 1);
    return [...n].sort((a, b) => b[1] - a[1] || coll.compare(a[0], b[0])).slice(0, SEARCH_MORE);
  };
  // A value as typed in the search box: quoted when it has spaces.
  const quote = s => /\s/.test(s) ? `"${s}"` : s;
  // A search term as typed in the box (creator:Name).
  const fill = (kind, value) => SEARCH_KINDS.find(k => k[0] === kind)[1][0] + ":" + quote(value) + " ";
  if (tail.kind.startsWith("site:")) {   // another site's search, in your browser
    const site = tail.kind.slice(5), name = STORE_SEARCHES.find(x => x[0] === site)[1];
    return [{ text: tail.raw ? tr("Search {0} for {1}", name, tail.raw) : tr("Search {0}", name), raw: true, site: true,
              sub: tr("Opens in your browser"), go: () => openOutside(storeSearch(site, tail.raw)) }];
  }
  const items = T.all();
  if (tail.kind === "creator") return counted(items.map(a => a.creator)).map(([c, n]) => ({ text: c, sub: tr(n === 1 ? "1 product" : "{0} products", n), fill: fill("creator", c) }));
  if (tail.kind === "tag") return counted(items.flatMap(a => [...new Set([...(a.tags || []), ...(a.suggested || [])])])).map(([t, n]) => ({ text: "#" + t, sub: tr(n === 1 ? "1 product" : "{0} products", n), fill: fill("tag", t) }));
  if (tail.kind === "store") return counted(items.map(a => STORE_NAMES[String(a.store).toLowerCase()] || a.store)).map(([s, n]) => ({ text: s, sub: tr(n === 1 ? "1 product" : "{0} products", n), fill: fill("store", s) }));
  if (tail.kind === "type") {
    const n = new Map();   // the product types here (issue #223), with how many, by their names in either language
    for (const a of items) if (a.type && (has(a.type) || has(tr(PRODUCT_TYPES[a.type] || a.type)))) n.set(a.type, (n.get(a.type) || 0) + 1);
    const kinds = [...n].sort((a, b) => b[1] - a[1]).map(([k, c]) => ({ text: tr(PRODUCT_TYPES[k] || k), sub: tr(c === 1 ? "1 product" : "{0} products", c), fill: fill("type", k) }));
    const files = counted(items.flatMap(a => a.types || [])).map(([t, n]) => ({ text: "." + t, sub: tr(n === 1 ? "1 product" : "{0} products", n), fill: fill("type", t) }));
    return [...kinds, ...files].slice(0, SEARCH_MORE);
  }
  if (tail.kind === "set") return (DATA.sets || []).filter(s => has(s.name)).slice(0, SEARCH_MORE)
    .map(s => ({ text: s.name, raw: true, sub: s.kind === "wishlist" ? tr("Go to this wishlist") : tr("Go to this set"), go: () => showSet(s.id) }));
  if (tail.kind === "project") {
    if (!featureOn("projects")) return [];   // (turned off in Settings, Features)
    if (!searchProjects) {
      try { const r = await api("/api/vpm", { cache: "no-store" }); searchProjects = r.ok ? ((await r.json()).projects || []) : []; }
      catch (e) { searchProjects = []; }
    }
    return searchProjects.filter(p => has(p.name || "") || has(p.path || "")).slice(0, SEARCH_MORE)
      .map(p => ({ text: p.name || p.path, raw: true, sub: tr("Open this project"), go: () => { openProjects(true); openProject(p.path); } }));
  }
  if (tail.kind === "settings") {
    const words = v.split(/\s+/).filter(Boolean);
    return settingsPlaces().filter(x => words.every(w => norm(x.name + " " + x.part).includes(w)))
      .sort((a, b) => Number(!norm(a.name).startsWith(words[0] || "")) - Number(!norm(b.name).startsWith(words[0] || "")))
      .slice(0, SEARCH_MORE).map(x => ({ text: x.name, raw: true, sub: x.part ? tr("In {0}", x.part) : tr("A part of Settings"), go: () => openSettingsAt(x.el) }));
  }
  return [];
}
const QM = { offers: [], at: -1, asked: 0 };
// Close the search box's suggestions.
function closeSearchMenu() {
  const m = $("#qMenu");
  if (!m || m.hidden) return;
  m.hidden = true; QM.offers = []; QM.at = -1;
  $("#q").setAttribute("aria-expanded", "false"); $("#q").removeAttribute("aria-activedescendant");
  if ($("#barMenu").hidden) $(".bar").classList.remove("menu-up");
}
// Show the search box's suggestions under a heading.
function drawSearchMenu(head, offers) {
  const m = $("#qMenu");
  QM.offers = offers; QM.at = -1;
  $("#q").removeAttribute("aria-activedescendant");
  if (!offers.length && !head) return closeSearchMenu();
  m.innerHTML = (head ? `<p class="qmenu-h">${esc(tr(head))}</p>` : "") + offers.map((o, i) =>
    (o.head ? `<p class="qmenu-h">${esc(tr(o.head))}</p>` : "") +
    `<div class="qopt" role="option" id="qOpt${i}" aria-selected="false" data-i="${i}">` +
    `<span class="qopt-t"${o.raw ? ' translate="no"' : ""}>${(o.code || []).map(c => `<code>${esc(c)}</code> `).join("")}${esc(o.text)}</span>` +
    `<span class="qopt-s">${esc(o.sub || "")}</span></div>`).join("") +
    (!offers.length ? `<p class="qmenu-none">${esc(tr("Nothing by that name."))}</p>` : "");
  m.hidden = false;
  $("#q").setAttribute("aria-expanded", "true");
  $(".bar").classList.add("menu-up");
}
// Show the suggestions for what's being typed in the search box (the guide to its prefixes when it's empty).
async function showSearchMenu() {
  const q = $("#q"), text = q.value, asked = ++QM.asked;
  if (document.activeElement !== q) return closeSearchMenu();
  if (!text.trim()) {   // the guide: each prefix, with an example (issue #221)
    return drawSearchMenu("Search for one kind of thing", [
      ...SEARCH_KINDS.map(([kind, names, what, eg]) =>
        ({ code: names.map(n => n === "#" ? n : n + ":"), text: tr(what), sub: tr("For example, {0}", eg), fill: names[0] + ":" })),
      ...SITE_KINDS.map(([site, prefix, what, eg], n) =>   // (issue #271: another site, under a heading of its own)
        ({ head: n ? "" : "Search another site, in your browser", code: [prefix + ":"], text: tr(what), sub: tr("For example, {0}", eg), fill: prefix + ":" }))]);
  }
  const tail = searchTail(text);
  if (!tail) return closeSearchMenu();
  const offers = await searchOffers(tail);
  if (asked !== QM.asked) return;   // (typed on since)
  drawSearchMenu("", offers.map(o => ({ ...o, fill: o.fill && text.slice(0, tail.at) + o.fill })));
}
// Use a suggestion: fill the search box with it, or go where it says.
function chooseSearchOffer(i) {
  const o = QM.offers[i], q = $("#q");
  if (!o) return;
  if (o.fill != null) {
    q.value = o.fill;
    q.dispatchEvent(new Event("input", { bubbles: true }));
    q.focus(); q.setSelectionRange(q.value.length, q.value.length);
    showSearchMenu();
    return;
  }
  q.value = ""; state.q = "";   // (now, not after the box's pause: going there draws the page)
  q.dispatchEvent(new Event("input", { bubbles: true }));
  closeSearchMenu();
  o.go();
}
// Highlight a suggestion (the arrow keys), going round at either end.
function markSearchOffer(i) {
  const all = [...document.querySelectorAll("#qMenu .qopt")];
  if (!all.length) return;
  QM.at = (i + all.length) % all.length;
  all.forEach((el, n) => el.setAttribute("aria-selected", String(n === QM.at)));
  $("#q").setAttribute("aria-activedescendant", all[QM.at].id);
  all[QM.at].scrollIntoView({ block: "nearest" });
}
// The search box's suggestions: made, shown as you type, and chosen by the keys or a click.
function wireSearch() {
  const q = $("#q"), box = q.closest(".search");
  const m = document.createElement("div");
  m.id = "qMenu"; m.className = "qmenu"; m.setAttribute("role", "listbox"); m.setAttribute("aria-label", tr("Search for one kind of thing"));
  m.hidden = true;
  box.appendChild(m);
  q.setAttribute("role", "combobox"); q.setAttribute("aria-autocomplete", "list");
  q.setAttribute("aria-controls", "qMenu"); q.setAttribute("aria-expanded", "false");
  q.addEventListener("focus", showSearchMenu);
  q.addEventListener("input", showSearchMenu);
  // a search shows its results: Settings and Projects, which fill the window, close as it's typed (issue #249)
  q.addEventListener("input", () => {
    if (!q.value.trim()) return;
    state.q = q.value;   // (taken up now: closing redraws the page, which would put the search back as it was)
    if (!$("#settingsPanel").hidden) closeSettings();
    if ($("#projectsWin") && !$("#projectsWin").hidden) openProjects(false);
  });
  q.addEventListener("blur", () => setTimeout(() => { if (document.activeElement !== q) closeSearchMenu(); }, 0));
  q.addEventListener("keydown", e => {
    if (m.hidden) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); markSearchOffer(QM.at + (e.key === "ArrowDown" ? 1 : QM.at < 0 ? 0 : -1)); }
    else if (e.key === "Enter" && QM.at >= 0) { e.preventDefault(); chooseSearchOffer(QM.at); }
    else if (e.key === "Enter" && QM.offers.length === 1 && QM.offers[0].site) { e.preventDefault(); chooseSearchOffer(0); }   // (another site's search)
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); closeSearchMenu(); }
    else if (e.key === "Tab") closeSearchMenu();
  });
  m.addEventListener("pointerdown", e => e.preventDefault());   // (the box keeps the keyboard)
  m.addEventListener("click", e => { const o = e.target.closest(".qopt"); if (o) chooseSearchOffer(+o.dataset.i); });
}

/* ---------- back and forward (issue #211). Each place you go is a step in the page's history: a store's tab, Sets
   and Wishlists, a set or wishlist, a view of Downloads, a product's details, and Settings, Tasks, Projects (and a
   project in it), Stores and Tags. So the mouse's back and forward buttons, and Alt+Left and Alt+Right, go back and
   forward through them, and Back closes a panel before it leaves the page. The search, the filters and the sort
   change the address in place: they aren't places. */
const PLACE_PARTS = ["store", "set", "view", "space", "open", "win", "project"];
const WIN_PLACES = { settingsPanel: "settings", tasksWin: "tasks", projectsWin: "projects", stores: "stores", tagPanel: "tags" };
// what opens each window an address can name (anything else it names, "constructor" say, opens nothing)
const WIN_OPEN = new Map([["settings", () => openSettings(true)], ["tasks", () => openTasks(true)],
                          ["projects", () => openProjects(true)], ["tags", () => openTagPanel(true)],
                          ["stores", () => { if (typeof openStores === "function") openStores(true); }]]);
const NAV = { at: null, quiet: false, back: null };
// The address's place (the window, the product, the set...), without the search and filters.
const placeOf = p => PLACE_PARTS.map(k => p.get(k) || "").join("|");
// The window open that has a place in the address.
const placeWindow = () => [...document.querySelectorAll(".win:not([hidden])")].find(el => WIN_PLACES[el.id]);
/** The page's state (p, as its saveHash has it) and the open window into the address: a new step in the page's
 *  history when the place changed, the same step when only the search or filters did. */
function setAddress(p) {
  if (NAV.quiet) return;   // (going Back or Forward: the address already says where)
  const w = placeWindow();
  if (w) p.set("win", WIN_PLACES[w.id]);
  if (w && w.id === "projectsWin" && PJ.view === "project" && PJ.project) p.set("project", PJ.project.path);
  const h = p.toString(), url = h ? "#" + h : location.pathname, place = placeOf(p);
  if (place === NAV.at && (h ? "#" + h : "") === location.hash) return;   // (nothing changed: the page draws often)
  if (NAV.at === null || place === NAV.at) history.replaceState(history.state, "", url);
  else if ((history.state || {}).from === place) { NAV.back = url; history.back(); }   // where this step came from: as Back
  else history.pushState({ from: NAV.at }, "", url);
  NAV.at = place;
}
// Put how the page is now into its address.
const addressNow = () => { if (typeof saveHash === "function" && NAV.at !== null) saveHash(); };
function goToAddress() {   // Back or Forward: show the place the address names
  if (NAV.back !== null) { history.replaceState(history.state, "", NAV.back); NAV.back = null; return; }   // (closed already)
  const p = new URLSearchParams(location.hash.slice(1)), want = p.get("win") || "";
  NAV.quiet = true;
  try {
    if (selMenu) closeSelMenu();
    T.goTo();
    const open = placeWindow();
    if (open && WIN_PLACES[open.id] !== want) WINDOWS[open.id]();
    if (!open || WIN_PLACES[open.id] !== want)   // (each window's opener, matched by its name: never looked up by the address)
      for (const [name, show] of WIN_OPEN) if (name === want) show();
    const project = p.get("project");
    if (want === "projects" && project && !(PJ.view === "project" && PJ.project && PJ.project.path === project)) openProject(project);
    else if (want === "projects" && !project && PJ.view === "project") { PJ.view = "list"; drawProjects(); }
  } finally { NAV.quiet = false; }
  NAV.at = placeOf(new URLSearchParams(location.hash.slice(1)));
}
// app.js selects the view before restoring the address on Back/Forward.
// the mouse's back and forward buttons, and Alt+Left and Alt+Right, here as in a browser (Hoard's window too)
addEventListener("mouseup", e => {
  if (e.button !== 3 && e.button !== 4) return;
  e.preventDefault();
  if (e.button === 3) history.back(); else history.forward();
});
document.addEventListener("keydown", e => {
  if (!e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
  if (/^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName) || document.querySelector("dialog[open]")) return;
  e.preventDefault();
  if (e.key === "ArrowLeft") history.back(); else history.forward();
});

/* the tag manager */
function openTagPanel(open) {
  const p = $("#tagPanel"), show = open ?? p.hidden;
  p.hidden = !show;
  $("#tagsBtn").setAttribute("aria-expanded", String(show));
  if (show) { T.closeOtherPanels(); renderTagPanel(); }
}
// Draw the tag manager: your tags with their counts, Hoard's suggestions and those hidden.
function renderTagPanel() {
  if ($("#tagPanel").hidden) return;
  const ts = DATA.tagset || { tags: [], suggestions: [], hidden: [] };
  // One of a tag's buttons in the tag manager.
  const btn = (act, t, text, extra = "") => `<button class="ghost sm" data-tact="${act}" data-tag="${esc(t)}" ${extra}>${text}</button>`;
  // "1 item" or "n items".
  const items = n => `${n} ${n === 1 ? "item" : "items"}`;
  $("#tagRows").innerHTML = ts.tags.map(x => `<li><span class="tname">${esc(x.name)}</span>` +
    `<span class="tmeta">${items(x.count)}${x.match ? `, including every name with “${esc(x.match)}”` : ""}</span>` +
    `<span class="tbtns">${btn("rename", x.name, "Rename")}` +
    `${btn("match", x.name, x.match ? "Change match" : "Match names", `data-match="${esc(x.match || "")}"`)}` +
    `${btn("delete", x.name, "Delete", `data-count="${x.count}"`)}</span></li>`).join("") ||
    `<li class="none">No tags yet. Create one above, keep one of the suggestions below, or add one from a product's details.</li>`;
  $("#suggRows").innerHTML = ts.suggestions.slice(0, 60).map(x => `<li><span class="tname">${esc(x.name)}</span>` +
    `<span class="tmeta">${esc(tr(x.count === 1 ? "in 1 name" : "in {0} names", x.count))}</span>` +
    `<span class="tbtns">${btn("keep", x.name, "Keep")}${btn("hide", x.name, "Hide")}</span></li>`).join("") ||
    `<li class="none">No suggestions right now.</li>`;
  $("#hiddenCount").textContent = ts.hidden.length;
  $("#hiddenRows").innerHTML = ts.hidden.map(w => `<li><span class="tname">${esc(w)}</span>` +
    `<span class="tbtns">${btn("unhide", w, "Suggest again")}</span></li>`).join("") || `<li class="none">Nothing hidden.</li>`;
  $("#tagFile").textContent = ts.file ? `Saved in ${ts.file}.` : "";
}
// Make the tag typed in the tag manager.
async function createTag() {
  const v = $("#newTag").value.trim();
  if (!v) { $("#newTag").focus(); return; }
  if (await changeTags({ action: "create", name: v }, `Created #${v.toLowerCase()}.`)) $("#newTag").value = "";
}
const STORE_NAMES = { booth: "Booth", gumroad: "Gumroad", jinxxy: "Jinxxy", payhip: "Payhip", itch: "itch.io" };
let SETTINGS = null, dlActive = false, dlTimer = null;

const DRIVE_ICON = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="2.5" y="5" width="15" height="10" rx="2.5"/><circle cx="14" cy="10" r="1" fill="currentColor"/><path d="M5.5 10h5"/></svg>';
const libText = l => l.main ? tr(l.label) : (l.label || l.path);   // "Downloads folder" in your language; others by their name
// "1 product" or "n products", translated.
const libCount = n => tr(n === 1 ? "{0} product" : "{0} products", n.toLocaleString());
function renderLibs(list) {   // every library folder, the downloads folder first (hoard/libraries.py)
  $("#setLibs").innerHTML = (list || []).map(l => `<div class="librow${l.available ? "" : " away"}">${DRIVE_ICON}` +
    `<span class="lp"><b translate="no">${esc(libText(l))}</b><small><span translate="no">${esc(l.path)}</span>${l.main ? ` · <span>new downloads go here</span>` : ""}</small></span>` +
    `<span class="muted">${esc(l.available ? [libCount(l.products || 0), l.free != null && tr("{0} free", sizeText(l.free))].filter(Boolean).join(" · ")
      : tr("Drive not connected"))}</span>` +
    (l.available ? `<button class="ghost sm" data-lib-open="${l.n}">Open</button>` : "") +
    (l.main ? "" : `<button class="ghost sm" data-lib-remove="${l.n}">Remove</button>`) + `</div>`).join("");
}
// Settings' Hoard's folders (hoard/places.py): every folder Hoard uses, what each is for, where it is, and Open. They're
// opened by their name, never their path; Hoard's own are made when you open one that isn't there yet.
const PLACES = {
  downloads: ["Downloads folder", "Where downloaded files are saved, as the stores sent them. To change one, make an editable copy (in its details in Downloads)."],
  library: ["", "A library folder on another drive."],
  edits: ["Editable copies", "Copies of downloads you can change, and the files Look inside takes out (in its Extracted folder)."],
  data: ["Hoard's own folder", "Your settings, library list, tags, sets, and what Hoard keeps track of."],
  logs: ["Logs", "A log of each time Hoard runs, and Projects' logs."],
  backups: ["Backups", "The backups you make (Backup, below)."],
  reports: ["Support reports", "The support reports you create (Troubleshooting, below)."],
  signins: ["Store sign-ins", "Hoard's own browser profiles for your stores, with your sign-ins. Never share what's in it."],
  vcc: ["The Creator Companion's folder", "The project list, repositories and Unity settings Projects shares with ALCOM and the Creator Companion, and their logs."],
  projects: ["New projects", "Where Projects makes new projects."],
  "project-backups": ["Project backups", "Where Projects backs projects up."] };
const PLACES_OWN = new Set(["data", "logs", "backups", "reports"]);
const FOLDER_ICON = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M2.5 6.5a2 2 0 0 1 2-2h3.2l1.8 2h6a2 2 0 0 1 2 2v5.5a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2z"/></svg>';
// Fill Settings' places a library folder could go (the drives and folders Hoard found).
async function loadPlaces() {
  const box = $("#setPlaces");
  if (!box) return;
  let found = null, got = {};
  try { const r = await api("/api/folders", { cache: "no-store" }); if (r.ok) { got = await r.json(); found = got.folders; } } catch (e) { /* said below */ }
  if (!found) { box.innerHTML = `<p class="hint">${esc(tr("Hoard's folders couldn't be read just now."))}</p>`; return; }
  PLACES_SEEN = found;
  const note = (got.pending ? `<p class="pj-warn">${esc(tr("{0} moves to {1} the next time Hoard starts. Quit Hoard and open it again.", tr((PLACES[got.pending.what] || [got.pending.what])[0]), got.pending.to))}</p>` : "") +
    (got.failed ? `<p class="pj-warn">${esc(got.failed)}</p>` : "");
  box.innerHTML = note + found.map(p => {
    const [name, what] = PLACES[p.id.startsWith("library-") ? "library" : p.id] || [p.id, ""], opens = p.exists || PLACES_OWN.has(p.id);
    return `<div class="librow${opens ? "" : " away"}" data-place-row="${esc(p.id)}">${FOLDER_ICON}<span class="lp">` +
      `<b>${p.label ? `<span translate="no">${esc(p.label)}</span>` : esc(tr(name))}</b><small>${esc(tr(what))}</small>` +
      `<small translate="no">${esc(p.path)}</small></span>` +
      (opens ? `<button class="ghost sm" data-place="${esc(p.id)}">${esc(tr("Open"))}</button>`
        : `<span class="muted">${esc(tr("Not there yet"))}</span>`) +
      (p.change ? `<button class="ghost sm" data-place-change="${esc(p.id)}">${esc(tr("Change..."))}</button>` : "") + `</div>`;
  }).join("");
}
// Issue #388: Settings' Local sync folder: where it is, and what in it wasn't added, and why.
function showSyncFolder(v) {
  if (!$("#syncPath")) return;
  $("#syncPath").value = v.folder || "";
  $("#syncOff").hidden = !v.folder;
  $("#syncSkipped").innerHTML = v.folder && v.skipped.length
    ? `<p class="hint">${esc(tr("Not added:"))}</p><ul class="sync-skipped">${v.skipped.map(x => `<li><b translate="no">${esc(x.name)}</b> <span class="muted">${esc(tr(x.why))}</span></li>`).join("")}</ul>` : "";
  $("#syncMsg").textContent = v.folder && (v.last || {}).error ? v.last.error : "";
  const ex = v.explorer || {};   // (issue #410: Windows' File Explorer; #411: Finder, Linux's file managers)
  const kind = ex.kind || (ex.here ? "explorer" : "");
  $("#syncExplorerRow").hidden = !ex.here;
  for (const el of $("#syncExplorerRow").querySelectorAll("[data-fm]")) el.hidden = el.dataset.fm !== kind;
  $("#syncExplorer").checked = ex.on !== false;
  if (ex.here && ex.on !== false && v.folder && !$("#syncMsg").textContent) {
    if (!ex.icon) $("#syncMsg").textContent = (ICON_REFUSED[kind] || ICON_REFUSED.files)();
    else if (Array.isArray(ex.cant) && ex.cant.includes("gvfs"))
      $("#syncMsg").textContent = tr("In the Flatpak, GNOME Files and Nemo can't show Hoard's icon on the folder, but Dolphin can.");
  }
}
// Why the sync folder hasn't Hoard's icon, by the file manager (explorer.where).
const ICON_REFUSED = {
  explorer: () => tr("Windows didn't let Hoard put its icon on this folder (another program's desktop.ini is in it, or the folder can't be changed)."),
  finder: () => tr("macOS didn't let Hoard put its icon on this folder (it has a custom icon of its own, or the folder can't be changed)."),
  files: () => tr("Hoard couldn't put its icon on this folder (it has a custom icon of its own, or the folder can't be changed)."),
};
async function loadSyncFolder(body = {}) {   // (body: a change, or a look now)
  const r = await apiPost("/api/local/sync", body);
  if (!r.ok) { $("#syncMsg").textContent = r.data.error || tr("That folder can't be used."); return false; }
  showSyncFolder(r.data);
  if (r.data.busy) $("#syncMsg").textContent = tr("Hoard looks at it once it finishes what it's doing.");
  return true;
}
// Settings' Local sync folder: choose one (typed, or picked in Hoard's window), or turn it off.
function wireSyncFolder() {
  if (!$("#syncPath")) return;
  $("#syncBrowse").addEventListener("click", async () => { if (await browseInto($("#syncPath"))) $("#syncUse").click(); });
  $("#syncUse").addEventListener("click", async () => {
    const folder = $("#syncPath").value.trim();
    if (folder && await loadSyncFolder({ folder })) toast(tr("Hoard adds what's in it to Local and keeps watching it."));
  });
  $("#syncPath").addEventListener("keydown", e => { if (e.key === "Enter") $("#syncUse").click(); });
  $("#syncOff").addEventListener("click", async () => {
    if (await loadSyncFolder({ folder: "" })) toast(tr("The sync folder is off. What it added stays in Local."));
  });
  $("#syncExplorer").addEventListener("change", e => loadSyncFolder({ explorer: e.target.checked }));
}
let PLACES_SEEN = [];   // (Hoard's folders as last read)
// Issue #385: one of Hoard's folders somewhere else. Where (typed, or chosen), or back where it started; then what
// that does is said (moved now, moved when Hoard next starts, left as a library folder, or only pointed at) before
// anything changes, with moving what's there now as a choice where it can be.
async function changePlace(id) {
  const p = PLACES_SEEN.find(x => x.id === id);
  if (!p) return;
  const name = tr((PLACES[id] || [id])[0]);
  const res = await askForm({ icon: "folder", title: tr("Choose a new folder for {0}", name), ok: tr("Next"), keep: [p.path],
    blocks: [{ type: "text", text: tr("It's in {0} now.", p.path) },
             { type: "field", id: "placeTo", label: tr("New folder"), browse: true, placeholder: p.path, max: 1000 },
             { type: "check", id: "placeDefault", label: tr("Use the folder Hoard started with instead") }] });
  if (!res.ok) return;
  const body = res.fields.placeDefault ? { id, default: true } : { id, path: res.fields.placeTo.trim() };
  if (!body.default && !body.path) return;
  const r = await apiPost("/api/folders/change", body);
  if (!r.ok) { toast(r.data.error || tr("That folder can't be used.")); return; }
  const plan = r.data.plan, how = {
    library: tr("New downloads will go in the new folder. Nothing is copied: the old folder stays on Hoard's list of library folders, so everything in it is still found."),
    "move-later": tr("Hoard is using this folder now, so it moves it the next time Hoard starts. It copies everything, checks the copy, then deletes the old folder. To move it now, quit Hoard and open it again."),
    "move-now": tr("Hoard will use the new folder from now on."),
    point: tr("Hoard and Projects will use the Creator Companion folder you chose. Nothing is moved, because that folder belongs to the Creator Companion and ALCOM."),
    projects: tr("Projects will use the new folder from now on. What's in the old one stays where it is.") }[plan.how];
  const res2 = await askForm({ icon: "folder", title: tr("Use this folder for {0}?", name), ok: tr("Use this folder"), keep: [plan.from, plan.to],
    blocks: [{ type: "text", text: tr("From: {0}", plan.from) }, { type: "text", text: tr("To: {0}", plan.to) },
             { type: "text", text: how },
             ...(plan.how === "move-later" && plan.files ? [{ type: "text", tone: "hint", text: tr("{0} files, {1}.", plan.files.toLocaleString(), sizeText(plan.bytes)) }] : []),
             ...(plan.how === "move-now" && plan.files ? [{ type: "check", id: "placeMove", checked: true,
               label: tr("Move what's in it now too ({0} files, {1})", plan.files.toLocaleString(), sizeText(plan.bytes)) }] : []),
             ...(plan.warning ? [{ type: "text", tone: "warn", text: tr(plan.warning) }] : [])] });
  if (!res2.ok) return;
  const done = await apiPost("/api/folders/change", { ...body, confirm: true, move: !!res2.fields.placeMove });
  if (!done.ok) { toast(done.data.error || tr("That folder can't be used.")); return; }
  toast(done.data.restart ? tr("Quit Hoard and open it again to move it.")
    : done.data.moving ? tr("Done. Hoard is moving what was in the old folder (see Tasks).") : tr("Done. Hoard uses the new folder now."));
  loadPlaces();
}
// Send a change to the library folders, then show them as they are. null when it didn't work.
async function libraryChange(path, body) {
  $("#libMsg").textContent = "";
  const r = await apiPost(path, body);
  if (!r.ok) { $("#libMsg").textContent = r.data.error || "That didn't work."; return null; }
  SETTINGS.libraries = r.data.libraries;
  if (typeof DATA === "object" && DATA) DATA.libraries = r.data.libraries;
  renderLibs(r.data.libraries);
  loadPlaces();   // (a library folder added or taken off)
  await T.reload();
  return r.data.libraries;
}
// Add a library folder, saying how many products Hoard found in it.
async function addLibrary(path) {
  const before = new Set((SETTINGS.libraries || []).map(l => l.path));
  const libs = await libraryChange("/api/libraries/add", { path });
  if (!libs) return false;
  const added = libs.find(l => !before.has(l.path));
  if (added) toast((added.products ? tr("Added {0}: {1} found there.", libText(added), libCount(added.products))
                                    : tr("Added {0}: nothing downloaded there yet.", libText(added))) + " " + tr("It has a tab in Downloads."));
  return true;
}
// Settings' library folders: add one (typed, or picked in Hoard's window), make one the main one, or remove one.
function wireLibs() {
  $("#libPick").addEventListener("click", async () => {   // in Hoard's window: choose it, and it's added
    const r = await apiPost("/api/pick", { kind: "folder" });
    if (!r.ok) { $("#libMsg").textContent = r.data.error || "The picker didn't open. Type the path instead."; return; }
    if (r.data.path) await addLibrary(r.data.path);
  });
  // Add the folder typed.
  const add = async () => {
    const path = $("#libPath").value.trim();
    if (path && await addLibrary(path)) $("#libPath").value = "";
  };
  $("#libAdd").addEventListener("click", add);
  $("#libPath").addEventListener("keydown", e => { if (e.key === "Enter") add(); });
  wireSyncFolder();
  $("#setPlaces").addEventListener("click", async e => {
    const c = e.target.closest("[data-place-change]");
    if (c) return changePlace(c.dataset.placeChange);   // (issue #385)
    const b = e.target.closest("[data-place]");
    if (!b) return;
    const r = await apiPost("/api/folders/open", { id: b.dataset.place });
    toast(r.ok ? tr("Opened in {0}", tr(r.data.opened_in)) : r.data.error || tr("That folder didn't open."));
    if (r.ok) loadPlaces();   // (one of Hoard's own, made as it opened)
  });
  $("#setLibs").addEventListener("click", async e => {
    const open = e.target.closest("[data-lib-open]");
    if (open) {
      const lib = (SETTINGS.libraries || []).find(l => l.n === +open.dataset.libOpen);
      if (lib) { const r = await apiPost("/api/open", { path: lib.main ? "" : `@${lib.n}/` }); toast(r.ok ? tr("Opened in {0}", tr(r.data.opened_in)) : r.data.error); }
      return;
    }
    const b = e.target.closest("[data-lib-remove]"); if (!b) return;
    const lib = (SETTINGS.libraries || []).find(l => l.n === +b.dataset.libRemove);
    if (!lib || !await ask(tr("Stop reading {0} ({1}) as part of your library?", libText(lib), lib.path) + "\n\n" +
                           tr("Its files stay where they are, and come back to your library if you add the folder again."), "Remove")) return;
    if (await libraryChange("/api/libraries/remove", { n: lib.n })) toast(tr("{0} is no longer part of your library.", libText(lib)));
  });
}
/* ---------- issue #107: before downloading new things, or updating, the list of what that gets: untick what you
   don't want this time, or Always skip it (left out of every download and sync until you stop skipping it). Left
   all ticked, the download runs as it always has; otherwise it gets just what's ticked. */
const PICK = { items: [], skipped: [], off: new Set(), go: null, verb: "Download" };
// What's new, what's updated and what's skipped, from Hoard (empty when it can't say).
async function downloadChoices() {
  try { const r = await api("/api/download-choices", { cache: "no-store" }); if (r.ok) return await r.json(); } catch (e) {}
  return { new: [], updates: [], skipped: [] };
}
// Download new (or everything new on some stores): what's in your library with nothing on disk, and the updates the
// last check found. start(keys): null when everything's left ticked.
async function pickNew(stores, start) {
  const c = await downloadChoices(), want = new Set(stores), seen = new Set();
  const items = [...c.new, ...c.updates].filter(e => want.has(e.store) && !seen.has(e.key) && seen.add(e.key));
  pickDownloads("Download new", "Download", items, start, c);
}
// Open the downloads dialog: tick the products (and their files) to download, then go(chosen) downloads them.
async function pickDownloads(title, verb, items, go, choices) {
  choices = choices || await downloadChoices();
  const skip = new Set((choices.skipped || []).map(e => e.key));
  Object.assign(PICK, { items: items.filter(e => !skip.has(e.key)), skipped: choices.skipped || [], off: new Set(), go, verb,
                        offFiles: new Map(), openFiles: new Set(), reading: new Set(), queued: new Set() });
  for (const e of PICK.items) {   // (issue #225: what your rules, or an earlier choice, leave out comes unticked)
    const out = (e.out || []).filter(n => fileNames(e).includes(n));
    if (out.length) PICK.offFiles.set(e.key, new Set(out));
    if (out.length && out.length >= fileNames(e).length) PICK.off.add(e.key);   // all of it: the product, unticked
  }
  if (!PICK.items.length && !PICK.skipped.length) { go(null); return; }   // nothing to choose from: as before
  $("#pickTitle").textContent = title;
  drawPick();
  $("#pickDialog").showModal();
}
// Each of a product's files, to untick one by one, when Hoard knows them before downloading: an update's changed
// and added files, and a new product's files where its store lists them (Booth's library does).
const fileNames = e => [...new Set(e.names || [])];   // a name two files share is one choice: both, or neither
// A product's files in the downloads dialog: what it contains, and each file to untick when there are several.
function fileChoice(e) {
  const names = fileNames(e), count = {};
  for (const n of e.names || []) count[n] = (count[n] || 0) + 1;
  if (!names.length && !PICK.off.has(e.key))   // (issue #225: its files, looked at first)
    return `<p class="pk-files">${PICK.reading.has(e.key) ? esc(tr("Looking at what it contains...")) :
      `<button class="linkish" data-pick-read="${esc(e.key)}">${esc(tr("Choose files..."))}</button>`}</p>`;
  if (names.length < 2 || PICK.off.has(e.key)) return names.length ? `<p class="pk-files muted">${esc(tr("It contains {0}.", contentsText(e.names)))}</p>` : "";
  const off = PICK.offFiles.get(e.key) || new Set();
  return `<details class="pk-files" data-files-of="${esc(e.key)}"${PICK.openFiles.has(e.key) ? " open" : ""}>` +
    `<summary>${esc(tr("Choose files ({0} of {1})", names.length - off.size, names.length))} <span class="muted">${esc(contentsText(e.names))}</span></summary>` +
    names.map(n => `<label><input type="checkbox" data-file-of="${esc(e.key)}" data-file="${esc(n)}"${off.has(n) ? "" : " checked"}>` +
      ` <span>${esc(n)}${count[n] > 1 ? ` <span class="muted">(${count[n]} files)</span>` : ""}</span></label>`).join("") + `</details>`;
}
let DL_FILES = null;   // the files chosen of each product, for the download about to start
// The files chosen for the download about to start, given once.
function takeFiles() { const f = DL_FILES; DL_FILES = null; return f; }

/* ---------- issue #225: before a product downloads, Hoard asks which of its files to save. It says what the product
   contains (2 Unity packages, a Substance Painter project, 3 compressed files...), then Download everything, or
   Choose files to tick just those. It asks again whenever you download from it later, or it gets an update: the
   files you left out before, and those a rule leaves out (Settings, Files to leave out), come unticked. Where the
   store doesn't list a product's files before downloading, Hoard looks at its download page first (no file is
   downloaded): /api/product-files. */
const CONTENT_KINDS = [   // [kind, the ends of its files' names, one, many]
  ["unitypackage", [".unitypackage"], "1 Unity package", "{0} Unity packages"],
  ["substance", [".spp", ".sbsar", ".sbs"], "1 Substance Painter project", "{0} Substance Painter projects"],
  ["pawpaint", [".pawpaint"], "1 PawPaint project", "{0} PawPaint projects"],
  ["blender", [".blend", ".blend1"], "1 Blender file", "{0} Blender files"],
  ["model", [".fbx", ".obj", ".vrm", ".glb", ".gltf", ".dae"], "1 3D model", "{0} 3D models"],
  ["layered", [".psd", ".psb", ".clip", ".kra", ".sai", ".sai2", ".xcf"], "1 layered image", "{0} layered images"],
  ["picture", [".png", ".jpg", ".jpeg", ".tga", ".tif", ".tiff", ".exr", ".webp", ".dds", ".bmp"], "1 picture", "{0} pictures"],
  ["archive", [".zip", ".7z", ".rar", ".tar", ".gz"], "1 compressed file", "{0} compressed files"],
  ["audio", [".wav", ".mp3", ".ogg", ".flac", ".m4a"], "1 sound file", "{0} sound files"],
  ["video", [".mp4", ".mov", ".webm", ".mkv", ".avi"], "1 video", "{0} videos"],
  ["document", [".pdf", ".txt", ".md", ".rtf", ".docx"], "1 document", "{0} documents"],
  ["other", [], "1 other file", "{0} other files"]];
// A file's kind (a Unity package, a compressed file...), by its name.
const kindOfFile = name => (CONTENT_KINDS.find(([, ends]) => ends.some(e => String(name).toLowerCase().endsWith(e))) || ["other"])[0];
function contentsText(names) {   // "2 Unity packages, 1 Substance Painter project and 3 compressed files"
  const n = new Map();
  for (const f of names) n.set(kindOfFile(f), (n.get(kindOfFile(f)) || 0) + 1);
  return listed(CONTENT_KINDS.filter(([k]) => n.has(k)).map(([k, , one, many]) => tr(n.get(k) === 1 ? one : many, n.get(k))));
}
const FILES = { product: null, names: null, off: new Set(), picking: false, failed: false, queued: false, go: null, timer: 0, asked: 0 };
/** Ask which of a product's files to download ({key, store, name, creator, names: its files, when known; more: only
 *  what isn't downloaded yet}), then go(the choice, for DL_FILES). With asking turned off in Settings: go(null). */
function askFiles(product, go) {
  if (typeof DATA === "object" && DATA && DATA.ask_files === false) return go(null);
  clearTimeout(FILES.timer);
  const known = [...new Set(product.names || [])];
  Object.assign(FILES, { product, names: known.length ? known : null, off: new Set(), picking: false, failed: false, queued: false, go,
                         asked: FILES.asked + 1 });
  $("#filesName").textContent = product.name;
  $("#filesBy").textContent = product.creator ? tr("by {0}", product.creator) : "";
  drawFiles();
  $("#filesDialog").showModal();
  readFiles(FILES.asked, !known.length);
}
async function readFiles(asked, read) {   // its files and what's left out of them, read from its store first if need be
  const key = FILES.product.key;
  const r = await apiPost("/api/product-files", { keys: [key], read, ...(FILES.names ? { names: { [key]: FILES.names } } : {}) });
  if (asked !== FILES.asked || !$("#filesDialog").open) return;
  const got = r.ok && r.data.files && r.data.files[key];
  if (got) {
    FILES.names = [...new Set(FILES.names && !got.read ? FILES.names : got.files)];
    FILES.off = new Set(got.out.filter(n => FILES.names.includes(n)));
    FILES.picking = FILES.names.length > 1;   // (its whole list, open: what you can choose, issue #401)
  } else if (r.ok && r.data.reading) {
    const was = FILES.queued;
    FILES.queued = !!r.data.waiting;   // (its read waits its turn behind what's running now)
    if (was !== FILES.queued) drawFiles();
    FILES.timer = setTimeout(() => readFiles(asked, false), 1500);
    return;
  } else if (!FILES.names) {
    FILES.names = []; FILES.failed = true;
  }
  drawFiles();
}
// Draw the files dialog: what the product contains, and each file to tick.
function drawFiles() {
  const names = FILES.names, p = FILES.product;
  // its list being read: nothing downloads until all of it is in (issue #401), unless the read itself waits its turn
  // behind what's running now, when Download everything waits there too
  const waiting = names === null && !FILES.queued;
  $("#filesHas").textContent = names === null ? tr("Looking at what it contains...") + " " + tr(FILES.queued
      ? "Hoard reads its list once what's running now is done (see Tasks). Download everything waits its turn too."
      : "You can download once its whole list is in.")
    : names.length ? tr(p.more ? "Not downloaded yet: {0}." : "It contains {0}.", contentsText(names))
    : p.more ? tr("Everything it has is downloaded already.")
    : FILES.failed ? tr("Hoard couldn't see its files before downloading. Download everything gets them all.")
    : tr("Hoard sees no files to choose from. Download everything gets whatever it has.");
  $("#filesPick").hidden = FILES.picking || !(names && names.length > 1);
  const list = $("#filesList");
  list.hidden = !FILES.picking;
  if (FILES.picking) list.innerHTML = CONTENT_KINDS.filter(([k]) => names.some(n => kindOfFile(n) === k)).map(([k, , one, many]) => {
    const these = names.filter(n => kindOfFile(n) === k);
    return `<p class="files-kind">${esc(tr(these.length === 1 ? one : many, these.length))}</p>` + these.map(n =>
      `<label class="check"><input type="checkbox" data-file="${esc(n)}"${FILES.off.has(n) ? "" : " checked"}> <span translate="no">${esc(n)}</span></label>`).join("");
  }).join("");
  const n = names ? names.filter(x => !FILES.off.has(x)).length : 0;
  $("#filesAll").textContent = FILES.picking && n < names.length ? tr(n === 1 ? "Download this one" : "Download these {0}", n) : tr("Download everything");
  $("#filesAll").disabled = waiting || (FILES.picking && n === 0) || (!!p.more && !!names && !names.length);
  $("#filesDialog").setAttribute("aria-busy", String(waiting));
}
// The files dialog's ticks, Download everything, and remembering the choice.
function wireFiles() {
  const d = $("#filesDialog");
  d.addEventListener("change", e => {
    const f = e.target.dataset.file;
    if (f == null) return;
    if (e.target.checked) FILES.off.delete(f); else FILES.off.add(f);
    drawFiles();
  });
  d.addEventListener("click", e => {
    const b = e.target.closest("[data-files]");
    if (!b) return;
    if (b.dataset.files === "pick") { FILES.picking = true; drawFiles(); d.querySelector("#filesList input")?.focus(); return; }
    d.close();
    clearTimeout(FILES.timer);
    if (b.dataset.files !== "go") return;
    // what it listed, and which of them to save: all of them unless you chose. Only those are your choice: a file it
    // didn't list (one an update didn't touch) stays as your earlier choices and your rules have it
    const key = FILES.product.key, names = FILES.names || [];
    const chosen = FILES.picking ? names.filter(n => !FILES.off.has(n)) : names;
    FILES.go(names.length ? { [key]: { shown: names, chosen } } : {});
  });
}
// Draw the downloads dialog: each product to tick, its files, and those skipped.
function drawPick() {
  // ", 1 file" or ", n files", or nothing.
  const files = n => n ? tr(n === 1 ? ", {0} file" : ", {0} files", n) : "";
  // One product's row in the downloads dialog (a skipped one's says so, with a button to stop skipping it).
  const row = (e, skipped) => `<li>` + (skipped
    ? `<span class="dot ${esc(e.store)}"></span><span class="pk-nm" translate="no">${esc(e.name)}</span><span class="muted" translate="no">${esc(e.creator)}</span>` +
      `<button class="linkish" data-unskip="${esc(e.key)}">Stop skipping</button>`
    : `<label><input type="checkbox" data-pick="${esc(e.key)}"${PICK.off.has(e.key) ? "" : " checked"}> <span class="dot ${esc(e.store)}"></span>` +
      `<span class="pk-nm" translate="no">${esc(e.name)}</span><span class="muted" translate="no">${esc(e.creator)}${esc(files(e.files))}</span></label>` +
      `<button class="linkish" data-skip="${esc(e.key)}">Always skip</button>` + fileChoice(e)) + `</li>`;
  $("#pickList").innerHTML = PICK.items.map(e => row(e, false)).join("") ||
    `<li class="muted">Nothing here to download, apart from what you always skip.</li>`;
  $("#pickSkipped").hidden = !PICK.skipped.length;
  $("#pickSkipN").textContent = PICK.skipped.length;
  $("#pickSkipped ul").innerHTML = PICK.skipped.map(e => row(e, true)).join("");
  const n = PICK.items.length - PICK.off.size;
  $("#pickGo").textContent = !PICK.off.size ? tr(`${PICK.verb} all`) : tr(`${PICK.verb} {0}`, n);
  // (a product's files being read: nothing downloads until its whole list is in, issue #401)
  const reading = PICK.items.some(x => PICK.reading.has(x.key) && !PICK.queued.has(x.key) && !PICK.off.has(x.key));
  $("#pickGo").disabled = (PICK.items.length > 0 && n === 0) || reading;
  $("#pickGo").title = reading ? tr("You can download once its whole list is in.") : "";
}
// Skip a product's downloads, or stop skipping them.
async function pickSkip(key, on) {
  const r = await apiPost("/api/download-skip", { keys: [key], skip: on });
  if (!r.ok) { toast(r.data.error || "That wasn't saved."); return; }
  if (on) {
    const e = PICK.items.find(x => x.key === key);
    PICK.items = PICK.items.filter(x => x.key !== key); PICK.off.delete(key);
    if (e) PICK.skipped.push(e);
  } else {
    const e = PICK.skipped.find(x => x.key === key);
    PICK.skipped = PICK.skipped.filter(x => x.key !== key);
    if (e) PICK.items.push(e);
  }
  drawPick();
}
$("#pickDialog").addEventListener("change", e => {
  const of = e.target.dataset.fileOf;
  if (of != null) {   // one file of a product
    const off = PICK.offFiles.get(of) || new Set(), item = PICK.items.find(x => x.key === of);
    if (e.target.checked) off.delete(e.target.dataset.file); else off.add(e.target.dataset.file);
    PICK.offFiles.set(of, off);
    if (item && off.size >= fileNames(item).length) { PICK.off.add(of); PICK.offFiles.delete(of); }   // none: the product's unticked
    drawPick();
    return;
  }
  const k = e.target.dataset.pick; if (k == null) return;
  if (e.target.checked) PICK.off.delete(k); else PICK.off.add(k);
  const item = PICK.items.find(x => x.key === k), off = PICK.offFiles.get(k);
  // ticked when every file of it was left out (one file, say, that a rule leaves out): all of them go, this time
  if (e.target.checked && item && off && off.size >= fileNames(item).length) PICK.offFiles.set(k, new Set());
  drawPick();
});
document.addEventListener("toggle", e => {   // a product's packages, in Projects, stay open as it's drawn again
  const k = e.target.classList && e.target.classList.contains("pj-files") ? e.target.dataset.filesOf : null;
  if (k == null) return;
  if (e.target.open) PJ.filesOpen.add(k); else PJ.filesOpen.delete(k);
}, true);
$("#pickDialog").addEventListener("toggle", e => {   // a product's files stay open as the list is drawn again
  const k = e.target.dataset && e.target.dataset.filesOf; if (k == null) return;
  if (e.target.open) PICK.openFiles.add(k); else PICK.openFiles.delete(k);
}, true);
async function pickRead(key) {   // a product's files, looked at on its store (no file downloaded), to choose from
  PICK.reading.add(key);
  drawPick();
  for (let tries = 0; tries < 200 && $("#pickDialog").open; tries++) {
    const r = await apiPost("/api/product-files", { keys: [key], read: tries === 0 });
    const got = r.ok && r.data.files && r.data.files[key], item = PICK.items.find(x => x.key === key);
    const queued = !!(r.ok && r.data.reading && r.data.waiting);   // (its read waits its turn behind what's running now)
    if (queued !== PICK.queued.has(key)) { if (queued) PICK.queued.add(key); else PICK.queued.delete(key); drawPick(); }
    if (got || !r.ok || !r.data.reading) {
      PICK.reading.delete(key); PICK.queued.delete(key);
      if (got && item) {
        item.names = got.files;
        const out = got.out.filter(n => got.files.includes(n));
        if (out.length) PICK.offFiles.set(key, new Set(out));
        PICK.openFiles.add(key);
      }
      if (!got) toast(tr("Hoard couldn't see its files before downloading."));
      drawPick();
      return;
    }
    await new Promise(res => setTimeout(res, 1500));
  }
}
$("#pickDialog").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.pickRead != null) { pickRead(b.dataset.pickRead); return; }
  if (b.dataset.skip != null) pickSkip(b.dataset.skip, true);
  else if (b.dataset.unskip != null) pickSkip(b.dataset.unskip, false);
  else if (b.dataset.pickAll) { PICK.off = b.dataset.pickAll === "on" ? new Set() : new Set(PICK.items.map(x => x.key)); drawPick(); }
  else if (b.dataset.pickGo) {
    $("#pickDialog").close();
    DL_FILES = null;   // (whatever was chosen before, and not used, is forgotten)
    if (b.dataset.pickGo !== "go") return;
    const files = {};
    for (const [k, off] of PICK.offFiles) {
      const item = PICK.items.find(x => x.key === k);
      // (one left out before and ticked again goes too, so it's no longer left out)
      if (item && (off.size || (item.out || []).length) && !PICK.off.has(k)) files[k] = { shown: fileNames(item), chosen: fileNames(item).filter(n => !off.has(n)) };
    }
    DL_FILES = Object.keys(files).length ? files : null;
    // the products chosen, even when that's all of them, so the download goes straight to each (issue #202: "all"
    // went as no list at all, which walked every product on the stores, as a whole sync does)
    PICK.go(PICK.items.length ? PICK.items.filter(x => !PICK.off.has(x.key)).map(x => x.key) : null);
  }
});

let routineShown = null;
// Show what the routine check found to download, until it's seen.
function showRoutine(found) {
  const note = $("#routineNote");
  if (!note) return;
  const key = found ? `${found.at}|${found.new}|${found.updates}` : null;
  if (key === routineShown) return;
  routineShown = key;
  note.hidden = !found;
  if (!found) return;
  // A count of what was found, in words.
  const n = (k, one, many) => `${found[k]} ${found[k] === 1 ? one : many}`;
  $("#routineText").textContent = "The routine check found " + [found.new && n("new", "new product", "new products"),
    found.updates && n("updates", "update", "updates")].filter(Boolean).join(" and ") + " to download.";
}
// Hide the routine check's note: it's been seen.
async function routineSeen() {
  $("#routineNote").hidden = true;
  await apiPost("/api/routine/seen", {});
}
$("#routineLater").addEventListener("click", routineSeen);
$("#routineChoose").addEventListener("click", () => {
  const stores = (DATA.downloadable || ["booth", "gumroad", "itch"]).slice();
  routineSeen();
  downloadNew(stores);
});

let SUPPORT_CONTEXT = {};
// Close the support report dialog.
function closeSupportReport() {
  const d = $("#supportDialog");
  if (d && d.open) d.close();
}
// Open the support report dialog, with what was happening (context) to put in the report.
function openSupportReport(context = {}) {
  const d = $("#supportDialog");
  if (!d) return;
  SUPPORT_CONTEXT = context || {};
  $("#supportResult").hidden = true;
  $("#supportStatus").textContent = "The report is made on this computer, and personal details are removed before it's saved.";
  $("#supportCreate").disabled = false;
  $("#supportNotes").value = "";
  if (d.showModal) d.showModal();
  else d.hidden = false;
}
// Make a support report, then show where it was saved.
async function createSupportReport() {
  const button = $("#supportCreate"), status = $("#supportStatus"), result = $("#supportResult");
  button.disabled = true;
  result.hidden = true;
  status.textContent = "Building the sanitized report…";
  const r = await apiPost("/api/diagnostics/report", { notes: $("#supportNotes").value, context: SUPPORT_CONTEXT });
  if (!r.ok) {
    status.textContent = r.data.error || "Hoard couldn't create the report.";
    button.disabled = false;
    return;
  }
  status.textContent = "Saved locally. Hoard did not upload anything. The report folder has been opened.";
  $("#supportFile").textContent = r.data.filename || "Support report";
  $("#supportPath").textContent = r.data.path || "";
  $("#supportPreview").textContent = r.data.preview || "";
  $("#supportIncident").textContent = r.data.id ? `Incident ID: ${r.data.id}` : "";
  result.hidden = false;
  button.disabled = false;
}
/* ---------- the details' picture: shorter, so the name and buttons show; full size when it's clicked. And Settings'
   row of its parts: each scrolls to its part of the panel */
document.addEventListener("click", e => {
  const art = e.target.closest(".d-art");
  if (art && art.querySelector("img")) art.classList.toggle("big");
  const jump = e.target.closest("[data-jump]");
  const h = jump && document.getElementById(jump.dataset.jump);
  if (!h) return;
  // the row of parts stays at the top, a line or more tall as the window's width has it: the part lands below it
  const row = jump.closest(".setjump"), across = row && getComputedStyle(row).flexDirection === "row";
  h.style.scrollMarginTop = across ? `${row.offsetHeight + 12}px` : "";
  h.scrollIntoView({ block: "start", behavior: motionOk() ? "smooth" : "auto" });
});
/* ---------- Settings, Backup (hoard/backup.py): what you've set up, in one file; and putting one back */
function wireBackup() {
  const note = $("#backupNote");
  $("#backupMake").addEventListener("click", async () => {
    const r = await apiPost("/api/backup/make");
    if (!r.ok) { toast(r.data.error || "The backup couldn't be made."); return; }
    note.innerHTML = `${esc(tr("Saved {0}.", r.data.path))} ` +
      (r.data.pin_set && !r.data.hidden ? esc(tr("Your hidden products were left out. Unlock them first to include them.")) + " " : "") +
      `<button class="linkish" id="backupShow">Show in folder</button>`;
    toast("Backup saved.");
  });
  note.addEventListener("click", async e => {
    if (!e.target.closest("#backupShow")) return;
    const r = await apiPost("/api/backup/show");
    if (!r.ok) toast(r.data.error || "Couldn't open the backups folder.");
  });
  $("#backupRestore").addEventListener("click", () => $("#backupFile").click());
  $("#backupFile").addEventListener("change", async e => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    let content;
    try { content = await file.text(); } catch (err) { toast("That file couldn't be read."); return; }
    const check = await apiPost("/api/backup/check", { content });
    if (!check.ok) { toast(check.data.error || "That isn't a Hoard backup."); return; }
    const b = check.data, when = b.made ? new Date(b.made).toLocaleString(document.documentElement.lang || undefined) : file.name;
    // A count in words, translated.
    const count = (n, one, many) => tr(n === 1 ? one : many, n.toLocaleString());
    if (!await ask(tr("Restore the backup from {0}? It has {1}, {2} and {3}.", when, count(b.tags, "{0} tag", "{0} tags"),
                      count(b.sets, "{0} set", "{0} sets"), count(b.items, "{0} product in its library list", "{0} products in its library list")) + "\n\n" +
                   tr(b.hidden ? "Your settings, tags, sets and archive choices are replaced with the backup's, and so are your hidden products and PIN."
                               : "Your settings, tags, sets and archive choices are replaced with the backup's.") + " " +
                   tr("Hoard first saves how things are now in the same folder, so you can go back."), "Restore")) return;
    const r = await apiPost("/api/backup/restore", { content });
    if (!r.ok) { toast(r.data.error || "The backup couldn't be restored."); return; }
    toast(r.data.skipped.length ? tr("Restored. Left as they are: {0}.", r.data.skipped.join("; ")) : "Restored.");
    setTimeout(() => location.reload(), 1500);
  });
}
// Open the folder support reports are saved in.
async function openSupportFolder() {
  const r = await apiPost("/api/diagnostics/open-folder");
  if (!r.ok) { toast(r.data.error || "Couldn't open the report folder."); return; }
  closeSupportReport();
}
// Copy the support report's path.
async function copySupportPath() {
  const path = $("#supportPath").textContent;
  if (!path) return;
  try { await navigator.clipboard.writeText(path); toast("Report path copied."); }
  catch (e) { toast("Couldn't copy the report path."); }
}
// Close Settings.
function closeSettings() {
  HoardUI.settings.clearFind();   // (what was typed in Find a setting goes with it)
  $("#settingsPanel").hidden = true;
  $("#settingsBtn").setAttribute("aria-expanded", "false");
}
const BROWSER_NAMES = { msedge: "Microsoft Edge", chrome: "Google Chrome", brave: "Brave", vivaldi: "Vivaldi", opera: "Opera",
                        opera_gx: "Opera GX", chromium: "Hoard's own browser" };
// The browsers found only where they're installed (Brave, Vivaldi, Opera): offered when they are, or when chosen
const FOUND_BROWSERS = ["brave", "vivaldi", "opera", "opera_gx"];
// A browser's name, as Settings says it: one chosen by its program by that program's name.
const browserName = c => c === "custom" ? (SETTINGS && SETTINGS.browser_name) || tr("The browser you chose") : BROWSER_NAMES[c];
function showBrowserInUse() {   // what the chosen browser really is on this computer (issue #20)
  const chosen = $("#setBrowser").value, used = ((SETTINGS && SETTINGS.browsers) || {})[chosen];
  $("#browserPathRow").hidden = chosen !== "custom";
  $("#browserInUse").textContent = !used ? ""
    : chosen === "custom" && used !== chosen ? tr("Choose its program (its .exe, or a Mac's .app). Until you do, Hoard signs in with its own browser.")
    : chosen && used !== chosen ? tr("{0} isn't installed on this computer, so Hoard signs in with its own browser.", browserName(chosen))
    : tr("Hoard signs in with {0}.", browserName(used));
}
// Automatic, in the list of browsers, named for the one it is on this computer (used: what each choice starts here):
// "Automatic (Microsoft Edge on Windows)" read wrong where it's Hoard's own browser, beside "Hoard signs in with
// Hoard's own browser." under it. "" when that isn't known.
function automaticBrowser(used) {
  return BROWSER_NAMES[used[""]] ? tr("Automatic ({0})", tr(BROWSER_NAMES[used[""]])) : "";
}
// Offer Brave, Vivaldi and Opera where they're installed (or chosen), and put the chosen browser and its program in.
function fillBrowser() {
  const used = SETTINGS.browsers || {}, auto = $('#setBrowser option[value=""]');
  if (auto && automaticBrowser(used)) auto.textContent = automaticBrowser(used);
  for (const c of FOUND_BROWSERS) {
    const o = $(`#setBrowser option[value="${c}"]`);
    if (o) o.hidden = used[c] !== c && SETTINGS.browser_channel !== c;
  }
  $("#setBrowser").value = SETTINGS.browser_channel;
  const box = $("#setBrowserPath"), os = navigator.userAgent;
  box.value = SETTINGS.browser_path || "";
  box.placeholder = /Windows/.test(os) ? "C:\\Program Files\\Thorium\\Application\\thorium.exe"
    : /Mac OS X|Macintosh/.test(os) ? "/Applications/Arc.app" : "/usr/bin/thorium-browser";
  showBrowserInUse();
}
// Open Settings (or close it, when it's open and open isn't given), filled with the settings as they are.
async function openSettings(open) {
  if (!(open ?? $("#settingsPanel").hidden)) return closeSettings();
  try {
    SETTINGS = await (await api("/api/settings", { cache: "no-store" })).json();
  } catch (e) {
    toast("Hoard isn't running. Open it again."); return;
  }
  HoardUI.settings.clearFind();   // (Find a setting starts empty: every card shows)
  $("#settingsPanel").hidden = false;
  $("#settingsBtn").setAttribute("aria-expanded", "true");
  winNote("settingsPanel", "");
  fillSettings();
}
// Whether Hoard can show its own file picker (in Hoard's window).
const canPick = () => !!(typeof DATA === "object" && DATA && DATA.can_pick);
// Whether this is Hoard's own window (it can be quit, kept running in the background or asked for a folder from here),
// not a tab in your browser.
const inOwnWindow = () => !!(typeof DATA === "object" && DATA && (DATA.can_quit || DATA.can_background || DATA.can_pick));
// Show the Browse buttons only where Hoard can show its own picker.
function syncBrowse() { for (const b of document.querySelectorAll("[data-browse]")) b.hidden = !canPick(); }
// The asset manifest maker (ui/ManifestMaker.svelte): for a product's folder (start {folder}, its details as prefill),
// or a folder you choose (start {}). Hoard checks and saves it (hoard/api/manifest.py).
function openManifest(start = {}, prefill = {}) {
  return HoardUI.manifest.open({ start, prefill, tr, ask, canPick: canPick(), api: {
    open: t => apiPost("/api/manifest/open", { ...t }),
    check: (t, manifest) => apiPost("/api/manifest/check", { ...t, manifest }),
    save: (t, manifest, replace) => apiPost("/api/manifest/save", { ...t, manifest, replace }),
    pick: async () => { const r = await apiPost("/api/pick", { kind: "folder" }); return r.ok ? r.data.path || "" : ""; },
  } });
}
// Pick a folder (or file) in Hoard's window, and put its path in input. False when none was picked.
async function browseInto(input, kind = "folder") {
  const r = await apiPost("/api/pick", { kind });
  if (!r.ok) { toast(r.data.error || "The picker didn't open. Type the path instead."); return false; }
  if (!r.data.path) return false;   // cancelled
  input.value = r.data.path;
  return true;
}
function fillSettings() {   // the controls, as the settings are now
  syncBrowse();
  $("#setRoot").value = SETTINGS.root;
  renderLibs(SETTINGS.libraries);
  loadPlaces();
  loadSyncFolder();
  $("#setNewDays").value = String(SETTINGS.new_days ?? 7);
  $("#setRetries").value = String(SETTINGS.download_retries ?? 2);
  $("#setPrevious").value = String(SETTINGS.keep_previous ?? 1);
  $("#setOffline").checked = SETTINGS.offline_images;
  $("#setStoreTags").checked = SETTINGS.store_tags !== false;
  $("#setAskFiles").checked = SETTINGS.ask_files !== false;
  drawFileRules();
  $("#setUpdates").checked = SETTINGS.check_for_updates;
  $("#setBetas").checked = !!SETTINGS.beta_updates;
  $("#setBackground").checked = !!SETTINGS.close_to_taskbar;
  $("#backgroundRow").hidden = !DATA.can_background;
  fillApprise();
  drawDeviceAlerts();
  showUpdate();
  fillBrowser();
  $("#setRoutine").value = String(SETTINGS.routine_hours ?? 0);
  $("#setTextSize").value = String(SETTINGS.display.text_size);
  $("#setPause").checked = SETTINGS.display.pause_animations;
  $("#setMotion").checked = SETTINGS.display.reduce_motion;
  $("#setFont").value = SETTINGS.display.font || "standard";
  $("#setSpacing").checked = !!SETTINGS.display.spacing;
  $("#setCardOutlines").checked = !!SETTINGS.display.card_outlines;
  $("#setBlurAdult").checked = SETTINGS.display.blur_adult !== false;
  $("#setGlowOn").checked = SETTINGS.display.glow;
  $("#setSeasonal").checked = SETTINGS.display.seasonal !== false;
  $("#setColours").value = SETTINGS.display.colours;
  fillColours();
  fillThemes();
  fillStyles();
  $("#setLanguage").value = SETTINGS.display.language || "system";
  $("#setShops").value = (SETTINGS.payhip_shops || []).map(s => s.replace(/^https:\/\//, "")).join("\n");
  // One of a store's choices in Settings, as a checkbox.
  const box = (store, opt, on, label, sub) =>
    `<label class="check${sub ? " sub" : ""}"><input type="checkbox" data-set-store="${store}" data-opt="${opt}"${on ? " checked" : ""}> ${label}</label>`;
  $("#setStores").innerHTML = Object.entries(SETTINGS.stores).map(([s, o]) => box(s, "enabled", o.enabled, STORE_NAMES[s]) +
    (s === "booth" ? box(s, "include_gifts", o.include_gifts, "Include gifts", true) +
                     box(s, "include_free", o.include_free, "Include free downloads", true) : "") +
    (s === "gumroad" ? box(s, "include_archived", o.include_archived, "Include archived purchases", true) : "") +
    (s === "itch" ? box(s, "skip_game_builds", o.skip_game_builds, "Skip game builds (files marked for Windows, macOS, Linux or Android)", true) : "")).join("");
}
let UPDATE = null, updTimer = null;
const verText = v => String(v || "").replace(/-beta\.(\d+)$/, " beta $1");   // "3.1.0-beta.2" as "3.1.0 beta 2"
// Show whether a new version of Hoard is out (asking Hoard when u isn't given).
async function showUpdate(u) {
  if (!u) {
    try {
      const r = await api("/api/update", { cache: "no-store" });
      if (!r.ok) return;   // not this page's key (yet), or Hoard has stopped to update
      u = await r.json();
    } catch (e) { return; }
  }
  UPDATE = u;
  markBrand();
  $("#updStatus").textContent = describeUpdate(u);
  $("#updInstall").hidden = !u.can_install || u.busy;
  $("#updInstall").textContent = u.available ? `Update to ${verText(u.latest.version)}` : "";
  $("#updCheck").disabled = !!u.busy;
  $("#updLink").hidden = !u.available;
  $("#updLink").href = u.available ? u.latest.url : u.releases_page;
  // the bar's "Update to ..." (and the Menu's, when Hoard's links are in the Menu: the bar has no room for them)
  for (const note of document.querySelectorAll("#updateNote, [data-update-note]")) {
    note.hidden = !u.available; note.textContent = u.available ? `Update to ${verText(u.latest.version)}` : "";
  }
  showMoving(u);
  clearTimeout(updTimer);
  if (u.busy) updTimer = setTimeout(() => showUpdate(), 1000);
}
/* The last Hoard built with PyInstaller (5.2.0 beta 5). The versions after it are built with Tauri and Nuitka and
   install as a new app, so this one never installs them itself: a note under the bar says to uninstall this Hoard
   first (until Got it), and once a newer one is out, says it again, with how, for good. */
const MOVING_HOW = {
  windows: "First uninstall this Hoard (in Windows Settings, go to Apps, then Installed apps, and choose Uninstall for Hoard). Then download the new Hoard's installer from its release and run it.",
  mac: "First quit Hoard and move it from Applications to the Bin, then download the new Hoard's .dmg for this Mac from its release, open it, and drag Hoard to Applications.",
  flatpak: "First uninstall this Hoard (in your software centre, or flatpak uninstall io.github.soloflighter1010.Hoard), then download the new Hoard's AppImage or .deb from its release.",
  portable: "Download the new Hoard's installer from its release and run it, then delete this folder.",
};
// Show the note for this copy of the last PyInstaller build (none for pip or source: nothing to uninstall).
function showMoving(u) {
  const note = $("#movingNote"), kind = u && u.moving_kind;
  if (!note) return;
  const out = !!(u && u.moving && u.latest);
  note.hidden = !kind || !MOVING_HOW[kind] || (!out && UI.moving_seen === true);
  if (note.hidden) return;
  $("#movingText").textContent = (out
    ? tr("Hoard {0} is out. It's built a new way (with Tauri and Nuitka) and installs as a new app, so this one can't update to it.", verText(u.latest.version))
    : tr("This is the last Hoard built this way. The next versions are built with Tauri and Nuitka, and install as a new app."))
    + " " + tr(MOVING_HOW[kind]) + " " + tr("Your library, settings, sign-ins and downloads stay. Uninstalling never removes them.");
  if (out) $("#movingHow").href = u.latest.url;
  $("#movingHow").textContent = tr(out ? "Get it" : "How");
  $("#movingOk").hidden = out;   // (once it's out: until this Hoard is uninstalled)
}
document.addEventListener("click", e => {
  if (!e.target.closest || !e.target.closest("#movingOk")) return;
  $("#movingNote").hidden = true;
  uiSave({ moving_seen: true });
});
/* ---------- the Heap, Hoard's logo (issues #277, #278): the gold box with its sparkle on a box for each store you use,
   in its colour, and the Projects box (a small cube on it), always. Drawn as hoard/heap.py draws it (the
   same text: a test holds the two to it), so the logo the page starts with is the one it draws. Each box is placed
   where it lands, around a <g class="hb"> that the animations move: stacking up, falling over, building up again. */
const HEAP = { gold: "#F0B429", spark: "#FFF8E6", cave: "#211C18",
  colours: { gumroad: "#FF8AD8", payhip: "#95A0FF", booth: "#FF6259", itch: "#7ED67A", projects: "#EDE4D3" },
  order: ["gumroad", "payhip", "booth", "itch", "projects"],   // nearest the gold first (no Jinxxy: Hoard doesn't read it)
  tilt: { gumroad: 7, payhip: -8, booth: 3, itch: -5, projects: 5, gold: -4 },
  box: 17, goldBox: 18, line: 2.6, round: 4.6, pitch: 18.8, rise: 15.4, most: 1.6 };
// How many boxes in each row, the bottom first, for n under the gold one: a pyramid, each row one fewer; a box that
// would be alone on top falls down beside the bottom row instead (heap.py's rows).
function heapRows(n) {
  let bottom = 1;
  while (bottom * (bottom + 1) / 2 - 1 < n) bottom += 1;
  let out = [];
  for (let left = n, size = bottom; left > 0; size -= 1) { out.push(Math.min(size, left)); left -= out[out.length - 1]; }
  if (out.length > 1 && out[out.length - 1] === 1) out = [out[0] + 1, ...out.slice(1, -1)];
  return out;
}
// Where each box lands in the 64 x 64 square, the bottom row first and the gold one last.
function heapLayout(boxes) {
  const chosen = HEAP.order.filter(b => boxes.includes(b)), sizes = heapRows(chosen.length), placed = [];
  const byRow = sizes.map(() => []);
  for (let r = sizes.length - 1, taken = 0; r >= 0; r -= 1) { byRow[r] = chosen.slice(taken, taken + sizes[r]); taken += sizes[r]; }
  byRow.forEach((row, r) => row.forEach((b, j) =>
    placed.push({ box: b, x: (j - (row.length - 1) / 2) * HEAP.pitch, y: -r * HEAP.rise, size: HEAP.box, tilt: HEAP.tilt[b] })));
  placed.push({ box: "gold", x: 0, y: -sizes.length * HEAP.rise - (HEAP.goldBox - HEAP.box) / 2, size: HEAP.goldBox, tilt: HEAP.tilt.gold });
  // Half a box's width as it's tilted, with its outline.
  const reach = p => { const t = p.tilt * (Math.PI / 180); return p.size / 2 * (Math.abs(Math.cos(t)) + Math.abs(Math.sin(t))) + HEAP.line / 2; };
  const left = Math.min(...placed.map(p => p.x - reach(p))), right = Math.max(...placed.map(p => p.x + reach(p)));
  const top = Math.min(...placed.map(p => p.y - reach(p))), bottom = Math.max(...placed.map(p => p.y + reach(p)));
  const scale = Math.min(60 / (right - left), 60 / (bottom - top), HEAP.most), midX = (left + right) / 2, midY = (top + bottom) / 2;
  return placed.map(p => ({ ...p, x: 32 + (p.x - midX) * scale, y: 32 + (p.y - midY) * scale, size: p.size * scale, scale }));
}
// A number as the SVG has it: two places at most, no trailing zeros.
const heapN = v => { const s = v.toFixed(2).replace(/\.?0+$/, ""); return s === "-0" ? "0" : s; };
// The gold box's sparkle, in the box's own coordinates.
function heapSparkle(s) {
  const cx = 0.2 * s, cy = -0.12 * s, a = 0.2 * s, w = 0.055 * s;
  const pts = [[cx, cy - a], [cx + w, cy - w], [cx + a, cy], [cx + w, cy + w], [cx, cy + a], [cx - w, cy + w], [cx - a, cy], [cx - w, cy - w]];
  return "M" + pts.map(([x, y]) => `${heapN(x)} ${heapN(y)}`).join(" L") + "Z";
}
// The small cube on the Projects box.
function heapCube(s) {
  const r = 0.27 * s, h = 0.27 * s * Math.cos(30 * (Math.PI / 180));
  const ring = [[0, -r], [h, -r / 2], [h, r / 2], [0, r], [-h, r / 2], [-h, -r / 2]].map(([x, y]) => `${heapN(x)} ${heapN(y)}`).join(" L");
  return `M${ring}Z M${heapN(-h)} ${heapN(-r / 2)} L0 0 L${heapN(h)} ${heapN(-r / 2)} M0 0 L0 ${heapN(r)}`;
}
// The heap's boxes as SVG, with these boxes (store names, and "projects"), outlined in the page's background.
function heapMarkup(boxes) {
  return heapLayout(boxes).map((p, i) => {
    const s = p.size, drift = p.x < 31 ? -1 : 1, stroke = ' style="stroke: var(--cave)"';
    const extra = p.box === "gold" ? `<path class="spark" d="${heapSparkle(s)}" fill="${HEAP.spark}"/>`
      : p.box === "projects" ? `<path d="${heapCube(s)}" fill="none" stroke="${HEAP.cave}" stroke-width="${heapN(1.5 * p.scale)}" stroke-linejoin="round" stroke-linecap="round"/>` : "";
    return `<g transform="translate(${heapN(p.x)} ${heapN(p.y)}) rotate(${p.tilt})">` +
      `<g class="hb" data-box="${p.box}" style="--i:${i};--fx:${drift * 9}px;--fr:${drift * 55}deg">` +
      `<rect x="${heapN(-s / 2)}" y="${heapN(-s / 2)}" width="${heapN(s)}" height="${heapN(s)}" rx="${heapN(HEAP.round * p.scale)}" ` +
      `fill="${p.box === "gold" ? HEAP.gold : HEAP.colours[p.box]}"${stroke} stroke-width="${heapN(HEAP.line * p.scale)}"/>${extra}</g></g>`;
  }).join("\n");
}
// The boxes the logo has: the stores you use (switched on in Settings), and Projects.
const heapBoxes = () => HEAP.order.filter(b => b === "projects" || (DATA.enabled || {})[b] !== false);
// Draw the logo (the bar's, and Projects' splash) with your boxes, when they've changed.
function drawHeap() {
  if (!DATA || !DATA.version) return;
  const want = heapBoxes().join(",");
  for (const g of document.querySelectorAll(".heap[data-live]")) {
    if (g.dataset.boxes === want) continue;
    g.dataset.boxes = want;
    g.innerHTML = heapMarkup(want ? want.split(",") : []);
  }
}
/* The logo glows, and shakes now and then, while an update to Hoard is waiting; choosing it then opens Updates */
function markBrand() {
  const b = $(".brand");
  if (!b) return;
  const on = !!(UPDATE && UPDATE.available);
  b.classList.toggle("has-update", on);
  if (on) b.title = `Hoard ${verText(UPDATE.latest.version)} is ready to install`; else b.removeAttribute("title");
  b.querySelector("svg").setAttribute("aria-label", on ? `Hoard: version ${verText(UPDATE.latest.version)} is ready to install` : "Hoard");
}
// Check for a new version of Hoard now.
async function checkUpdate() {
  if (!navigator.onLine) { toast("You're offline. Checking for updates needs a connection."); return; }
  $("#updCheck").disabled = true;
  $("#updStatus").textContent = "Checking";
  const r = await apiPost("/api/update/check");
  if (!r.ok) { $("#updCheck").disabled = false; $("#updStatus").textContent = r.data.error || "Couldn't check for updates."; return; }
  showUpdate(r.data);
}
// Download and install the new version, once you say so.
async function installUpdate() {
  if (!UPDATE || !UPDATE.available) return;
  if (!await ask(tr("Update to Hoard {0}?", verText(UPDATE.latest.version)) + " " + tr("Hoard downloads it, closes, installs it and opens again.") + " " +
               tr("Your library, settings, sign-ins and downloads stay as they are."), "Update")) return;
  const r = await apiPost("/api/update/install");
  if (!r.ok) { toast(r.data.error || "The update didn't start."); return; }
  showUpdate({ ...UPDATE, busy: true, message: "Starting", error: "" });
}

let dlFade;
/** The bar's Sync (issue #214): what it does, and on which stores, before it starts. */
async function confirmSync() {
  const data = (typeof DATA === "object" && DATA) || {};   // (not a store Hoard no longer reaches: 5.2.1)
  const on = Object.keys(STORE_NAMES).filter(s => (data.enabled || {})[s] !== false && !(data.retired || { jinxxy: true })[s]);
  if (!on.length) { toast("No stores are switched on in Settings."); return; }
  if (!await ask(tr("Sync reads what you own on {0}, then downloads anything new.", listed(on.map(s => STORE_NAMES[s]))) + "\n\n" +
                 tr("It can take a while. You can keep using Hoard, and stop it from Tasks."), "Start")) return;
  startSync();
}
// Start a sync.
async function startSync() {
  if (!navigator.onLine) { toast("You're offline. Syncing needs a connection."); return; }
  const r = await apiPost("/api/sync", {});
  if (!r.ok) { toast(r.data.error || "Syncing didn't start."); return; }
  if (queuedToast(r)) return;
  dlActive = true;
  showDownload({ running: true, sync: true, task: "sync", message: "Starting", log: [] });
  pollDownload();
}

// Make room at the bottom of the page for the download and import panels that are showing.
function dockPanels() {
  const shown = [...document.querySelectorAll(".dlpanel")].filter(p => !p.hidden);
  const dl = shown.find(p => !p.classList.contains("imppanel")), imp = shown.find(p => p.classList.contains("imppanel"));
  const s = document.body.style;
  s.setProperty("--dl-h", (dl ? dl.offsetHeight : 0) + "px");
  s.setProperty("--dl-all", shown.reduce((n, p) => n + p.offsetHeight + 12, 0) + "px");
  document.body.classList.toggle("dl-showing", shown.length > 0);
  document.body.classList.toggle("dl-both", !!(dl && imp));
}
// Make room for the panels again whenever one shows, hides or changes size.
function wireDock() {
  const sizes = typeof ResizeObserver === "function" ? new ResizeObserver(dockPanels) : null;
  for (const p of document.querySelectorAll(".dlpanel")) {
    new MutationObserver(dockPanels).observe(p, { attributes: true, attributeFilter: ["hidden"] });
    if (sizes) sizes.observe(p);
  }
  dockPanels();
}
const GLOW_COLORS = ["booth", "gumroad", "jinxxy", "payhip", "itch"];
let glowShown = null;
// The glow at the top of the page, in the colours of the store (or stores) being looked at.
function setGlow(store, stores) {
  const el = $("#glow");
  if (!el) return;
  const list = store ? [store] : (stores || []).filter(s => GLOW_COLORS.includes(s));
  // light as the page shows it: Settings' Light or Dark, or the computer's
  const light = getComputedStyle(document.documentElement).colorScheme.includes("light");
  const key = (light ? "light:" : "dark:") + (store ? "one:" : "all:") + list.join(",");
  if (key === glowShown) return;
  glowShown = key;
  const strength = light ? 32 : 48;
  // A store's colour, faded to the glow's strength.
  const tint = c => `color-mix(in srgb, var(--${c}) ${strength}%, transparent)`;
  const inner = el.firstElementChild;
  if (list.length <= 1) {   // one colour, the width of the window
    const c = list[0];
    el.classList.remove("flow");
    inner.style.backgroundImage = c
      ? `radial-gradient(ellipse 120% 95% at 50% 115%, ${tint(c)} 0%, transparent 75%)`
      : `radial-gradient(ellipse 120% 95% at 50% 115%, color-mix(in srgb, var(--gold) ${strength - 16}%, transparent) 0%, transparent 75%)`;
  } else {   // each colour in turn along twice the window's width, drifting left and around again
    el.classList.add("flow");
    const spots = [...list, ...list], step = 100 / spots.length;
    inner.style.backgroundImage = spots.map((c, i) =>
      `radial-gradient(ellipse ${Math.max(step * 1.9, 22)}% 95% at ${(i + 0.5) * step}% 115%, ${tint(c)} 0%, transparent 75%)`).join(", ");
  }
  if (!document.body.classList.contains("less-motion") && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 450, easing: "ease-out" });
  }
}
const WINDOWS = { tagPanel: () => openTagPanel(false), stores: () => { if (typeof openStores === "function") openStores(false); },
                  settingsPanel: () => closeSettings(), tasksWin: () => openTasks(false),
                  newsWin: () => { $("#newsWin").hidden = true; } };
/* How you left the pages: windows' places, the sidebar, the tile size. Kept in Hoard's settings (config.json),
   not the page's own storage, which goes with the server's address, and that's new each time Hoard starts. */
let UI = { windows: {}, sections: {} }, uiPending = null, uiTimer = null, uiApplied = false;
const SECTIONS = {};   // each sidebar section's fold, by name
let setSideFold = null;
// Remember part of how you left the pages, saved shortly with any other changes.
function uiSave(part) {
  uiPending = uiPending || {};
  for (const [k, v] of Object.entries(part)) {
    const obj = v && typeof v === "object" && !Array.isArray(v);   // (a list, as the sets used last, is one value)
    UI[k] = obj ? { ...(UI[k] || {}), ...v } : v;
    uiPending[k] = obj ? { ...(uiPending[k] || {}), ...v } : v;
  }
  clearTimeout(uiTimer);
  uiTimer = setTimeout(uiFlush, 300);
}
// The sort a page shows: the link's, else the one last chosen on either page (kept with the other layout choices, so
// it stays between launches, and between the Library and Downloads), when this page has it; else by name
function sortFrom(given, sorts) {
  if (given === "newest") given = "added";   // (Downloads' own name for it, before 5.0)
  return sorts[given] ? given : sorts[UI.sort] ? UI.sort : "name";
}
function uiFlush() {   // also as the page is left (to the other view, or closing), so nothing just changed is lost
  clearTimeout(uiTimer);   // (gives the save, to wait for: what needs it kept first, and the tests, which waited a fixed
  if (!uiPending || !ACCESS.key) return Promise.resolve();   //  300 ms that a busy Windows runner's save outlasted)
  const ui = uiPending; uiPending = null;
  return api("/api/settings", { method: "POST", keepalive: true, body: JSON.stringify({ ui }),   // keepalive: sent even as the page goes
                                headers: { "Content-Type": "application/json" } }).then(() => {}, () => {});
}
addEventListener("pagehide", uiFlush);
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") uiFlush(); });
function winOpened(el) {   // one panel at a time: the others close as this one opens
  let from = document.activeElement;
  if (from && from.closest && from.closest("#barMenu")) from = $("#menuBtn");   // (the Menu closes as its item opens a panel)
  for (const other of document.querySelectorAll(".win:not([hidden])")) if (other !== el) WINDOWS[other.id]();
  winShade();
  el.scrollTop = 0;
  // The keyboard goes with it: into the panel now, and back to what opened it when it closes
  if (from && from !== document.body && !el.contains(from)) el._opener = from.closest(".win") ? from.closest(".win")._opener : from;
  addressNow();
  requestAnimationFrame(() => {
    if (el.hidden || el.contains(document.activeElement) || document.querySelector("dialog[open]")) return;
    const first = winFocusables(el).find(n => !n.classList.contains("win-x")) || el.querySelector(".win-x");
    if (first) first.focus({ preventScroll: true });
  });
}
// After a window closes: the page behind back in use, the address updated, and focus back where it was.
function winClosed(el) {
  winShade();
  addressNow();
  const back = el._opener;
  el._opener = null;
  const lost = !document.activeElement || document.activeElement === document.body || el.contains(document.activeElement);
  if (lost && back && back.isConnected && !back.closest(".win[hidden]") && !document.querySelector(".win:not([hidden])"))
    back.focus({ preventScroll: true });
}
const FOCUSABLE = "a[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), select:not([disabled]), " +
                  "textarea:not([disabled]), summary, [tabindex]:not([tabindex='-1'])";
// What can be focused in a window, in order.
function winFocusables(el) {
  return [...el.querySelectorAll(FOCUSABLE)].filter(n => n.getClientRects().length && !n.closest("[hidden], [inert]"));
}
// Tab stays in the open panel, as it would in a window of its own (the page behind is dimmed, not in use)
document.addEventListener("keydown", e => {
  if (e.key !== "Tab" || document.querySelector("dialog[open]")) return;
  const el = document.querySelector(".win:not([hidden])");
  if (!el) return;
  const all = winFocusables(el);
  if (!all.length) return;
  const at = all.indexOf(document.activeElement);
  if (at === -1 || (e.shiftKey && at === 0) || (!e.shiftKey && at === all.length - 1)) {
    e.preventDefault();
    (e.shiftKey ? all[all.length - 1] : all[0]).focus();
  }
});
function winShade() {   // the page behind an open panel is dimmed, and a click on it closes the panel
  let shade = document.getElementById("winShade");
  const open = !!document.querySelector(".win:not([hidden])");
  if (!shade) {
    if (!open) return;
    shade = document.createElement("div");
    shade.id = "winShade"; shade.className = "win-shade";
    shade.addEventListener("click", closeTopWindow);
    document.body.appendChild(shade);
  }
  shade.hidden = !open;
  document.body.classList.toggle("win-open", open);
}
// Make a panel a window: a bar to move it by, a close button, and its place and size remembered.
function makeWindow(el) {
  if (!el || el.classList.contains("win")) return;
  el.classList.add("win");
  const bar = document.createElement("div"), body = document.createElement("div");
  bar.className = "win-bar"; body.className = "win-body";
  const title = el.querySelector(":scope > h2");
  while (el.firstChild) body.appendChild(el.firstChild);
  if (title) bar.appendChild(title);
  const extra = document.createElement("span"); extra.className = "win-extra"; extra.setAttribute("aria-live", "polite");
  const x = document.createElement("button"); x.className = "win-x"; x.textContent = "×";
  x.setAttribute("aria-label", title ? tr("Close {0}", title.textContent.trim()) : tr("Close panel"));
  bar.append(extra, x);
  el.append(bar, body);
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-modal", "true");
  if (title) { title.id = title.id || el.id + "Title"; el.setAttribute("aria-labelledby", title.id); }
  x.addEventListener("click", () => WINDOWS[el.id]());
  new MutationObserver(() => { if (!el.hidden) winOpened(el); else winClosed(el); })
    .observe(el, { attributes: true, attributeFilter: ["hidden"] });
  if (!el.hidden) winOpened(el);
}
// Escape closes the open panel
function closeTopWindow() {
  const open = document.querySelector(".win:not([hidden])");
  if (!open) return false;
  WINDOWS[open.id]();
  return true;
}
function winNote(id, text, ok = false) {   // a word in a panel's title bar: "Saved", "Saving..."
  const n = document.querySelector(`#${id} .win-extra`);
  if (n) { n.textContent = text; n.classList.toggle("ok", ok); }
}
function refitWindows() {}   // the panel is sized by the page's own styles, at any text size

// The sidebar's sections, each folded open or closed (remembered), and folding the sidebar away.
function wireSidebar() {
  const side = $("#filters");
  if (!side || side.dataset.wired) return;
  side.dataset.wired = "1";
  for (const h of [...side.children].filter(n => n.tagName === "H2")) {
    const sec = document.createElement("section"), body = document.createElement("div");
    sec.className = "sec"; body.className = "sec-body";
    const rest = [];
    for (let n = h.nextSibling; n && !(n.nodeType === 1 && n.tagName === "H2"); n = n.nextSibling) rest.push(n);
    h.before(sec); sec.append(h, body); body.append(...rest);
    const text = h.firstChild && h.firstChild.nodeType === 3 ? h.firstChild : null;
    const name = (text ? text.textContent : h.textContent).trim();
    const key = h.dataset.sec || name.toLowerCase().replace(/\W+/g, "-").slice(0, 40);   // data-sec: the same in every language
    const btn = document.createElement("button");
    btn.className = "sec-toggle"; btn.innerHTML = `<span class="chev" aria-hidden="true"></span>`;
    btn.append(document.createTextNode(name));
    if (text) text.remove(); else h.textContent = "";
    h.prepend(btn);
    // Open or close a section, remembering it unless keep is false.
    const set = (open, keep = true) => {
      sec.classList.toggle("closed", !open); btn.setAttribute("aria-expanded", String(open));
      if (keep) uiSave({ sections: { [key]: open } });
    };
    btn.addEventListener("click", () => set(sec.classList.contains("closed")));
    SECTIONS[key] = set;
    set((UI.sections || {})[key] !== false, false);
  }
  const fold = document.createElement("button");
  fold.className = "side-fold"; fold.id = "sideFold";
  fold.innerHTML = `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3 5 8l5 5"/></svg><span>Hide filters</span>`;
  side.prepend(fold);
  // Fold the sidebar away, or show it, remembering it unless keep is false.
  const setFold = (folded, keep = true) => {
    document.body.classList.toggle("side-folded", folded);
    fold.setAttribute("aria-expanded", String(!folded));
    fold.title = folded ? "Show filters" : "Hide filters";
    fold.setAttribute("aria-label", fold.title);
    if (keep) uiSave({ side_folded: folded });
  };
  fold.addEventListener("click", () => setFold(!document.body.classList.contains("side-folded")));
  setSideFold = setFold;
  setFold(!!UI.side_folded, false);
}

// What this device can show, as Apprise's choices name them (issue #457): [event, its words, the feature it needs].
const DEVICE_EVENTS = [["new", "New products the routine check finds"], ["updates", "Updates the routine check finds"],
  ["prices", "Products on my wishlists that got cheaper", "prices"], ["tasks", "Tasks that finish or fail"],
  ["routine", "The routine check, when it's done"],
  ["other", "Other news: a new version of Hoard, files the check of my downloads found changed or missing"]];
// Notifications on this device (issue #457; ui/DeviceAlerts.svelte): what the system itself shows while Hoard's app
// runs (no Apprise address needed), samples of them, and Counts only (theirs and Apprise's).
function drawDeviceAlerts() {
  const box = $("#deviceAlerts");
  if (!box || !SETTINGS) return;
  HoardUI.device.show(box, { canNotify: !!DATA.can_notify, chosen: SETTINGS.device_events || [], countsOnly: !!SETTINGS.notify_counts_only,
    events: DEVICE_EVENTS.filter(([, , needs]) => !needs || featureOn(needs)).map(([key, label]) => ({ key, label: tr(label) })),
    save: part => savePart(part), tr,
    test: async sample => {
      const r = await apiPost("/api/notify/test", { sample });
      toast(r.ok && r.data.ok ? tr("Shown. Check that it appeared.") : tr(r.data.error || "That can't be done."));
    } });
}
// Notifications through Apprise (issues #230, #287): its addresses go to /api/apprise (kept as API keys are, and never
// shown again: Settings learns each one's service and what tells it apart, and an id to name it by), each tested,
// changed or removed on its own; what's sent is a setting like any other
let APPRISE_REPLACING = "";   // the id of the address being changed (the builder's Add it puts the new one in its place)
// Settings' notifications as they are: each address kept with its buttons, what's sent ticked, and Change...'s note.
function fillApprise() {
  const a = SETTINGS.apprise || {}, chosen = new Set(a.events || []), list = a.addresses || [];
  for (const b of document.querySelectorAll("[data-apprise-event]")) b.checked = chosen.has(b.dataset.appriseEvent);
  $("#appriseKept").textContent = !a.available ? tr("Apprise, which sends Hoard's news to Discord, Telegram, email and more, isn't part of this copy of Hoard. The Hoard app comes with it. Running Hoard from its source? Run Setup.bat (on Windows) or setup.sh again in Hoard's folder to install it.")
    : list.length ? tr(list.length === 1 ? "1 address is kept." : "{0} addresses are kept.", list.length)
    : tr("No addresses yet, so nothing is sent.");
  $("#appriseList").innerHTML = list.map(x => `<li data-apprise-id="${esc(x.id)}"><b>${esc(tr(x.service))}</b>` +
    (x.label ? ` <span class="muted" translate="no">${esc(x.label)}</span>` : "") +
    `<span class="row"><button class="ghost sm" data-apprise-do="test">${esc(tr("Send a test"))}</button>` +
    `<button class="ghost sm" data-apprise-do="replace">${esc(tr("Change..."))}</button>` +
    `<button class="ghost sm" data-apprise-do="remove">${esc(tr("Remove"))}</button></span></li>`).join("");
  $("#appriseTest").disabled = $("#appriseForget").hidden = !list.length;
  $("#appriseTest").hidden = list.length < 2;   // (one: its own Send a test)
  for (const b of document.querySelectorAll("[data-apprise-sample]")) b.hidden = !list.length;   // (issue #457)
  $("#appriseEvents").setAttribute("aria-disabled", String(!list.length));
  const was = list.find(x => x.id === APPRISE_REPLACING);
  if (!was) APPRISE_REPLACING = "";
  $("#appriseReplacing").hidden = $("#appriseNoReplace").hidden = !was;
  if (was) $("#appriseReplacing").textContent = tr("A new address for {0} ({1}). Choose Put it in its place to replace the old one.", tr(was.service), was.label || "");
  $("#appriseAdd").textContent = tr(was ? "Put it in its place" : "Add it");
  drawNotifyWhen();   // (the places the news goes: this device, and these addresses)
}
// When the news comes (issue #457; ui/NotifyWhen.svelte): this device and each address, right away, in the daily
// digest or not at all; the digest's time, what's waiting for it and Send it now; and which price drops are news.
function drawNotifyWhen() {
  const box = $("#notifyWhen");
  if (!box || !SETTINGS) return;
  const a = SETTINGS.apprise || {};
  const places = [...(DATA.can_notify ? [{ id: "device", name: tr("This device"), label: "" }] : []),
    ...(a.addresses || []).map(x => ({ id: x.id, name: tr(x.service), label: x.label || "" }))];
  HoardUI.notifywhen.show(box, { places, chosen: SETTINGS.notify_delivery || {}, digestAt: SETTINGS.notify_digest_at || "09:00",
    waiting: SETTINGS.digest_waiting || 0, prices: featureOn("prices"), rule: SETTINGS.price_rule || "any",
    minPct: SETTINGS.price_min_pct || 10, save: part => savePart(part), tr,
    sendNow: async () => {
      const r = await apiPost("/api/notify/digest", {});
      toast(r.ok && r.data.ok ? tr("The digest is on its way.") : tr(r.data.error || "That can't be done."));
      if (r.ok) { SETTINGS.digest_waiting = r.data.waiting || 0; drawNotifyWhen(); }
    } });
}
// Keep a change to the addresses (add, replace or remove one), then show them as they are now.
async function appriseChange(body, said) {
  const r = await apiPost("/api/apprise", body);
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return false; }
  SETTINGS.apprise = { ...(SETTINGS.apprise || {}), kept: r.data.kept, addresses: r.data.addresses };
  if (body.action !== "remove" || body.id === APPRISE_REPLACING) APPRISE_REPLACING = "";
  fillApprise();
  if (said) toast(said);
  return true;
}
/* Building an Apprise address (issue #239): a service and its fields, made into the address Apprise takes (as its
   documentation has each one: https://appriseit.com/services/), and put in the box with the others. Nothing it builds
   goes anywhere until you keep the addresses, as one typed there. Each service links its page there (issue #286). */
const APPRISE_DOCS = "https://appriseit.com/services/";
const APPRISE_SERVICES = [   // {id, name, doc: its page, fields: [[field, label, example, "password"?]], build(the fields) -> address or null}
  { id: "discord", name: "Discord", doc: "discord", fields: [["hook", "Webhook URL", "https://discord.com/api/webhooks/..."]],
    build: f => { const m = f.hook.match(/^https:\/\/(?:ptb\.|canary\.)?discord(?:app)?\.com\/api\/webhooks\/(\d+)\/([\w-]+)/);
                  return m && `discord://${m[1]}/${m[2]}`; } },
  { id: "telegram", name: "Telegram", doc: "telegram", fields: [["token", "Bot token", "123456:ABC-def..."], ["chat", "Chat ID", "123456789"]],
    build: f => /^\d+:[\w-]+$/.test(f.token) && /^(-?\d+|@\w+)$/.test(f.chat) ? `tgram://${f.token}/${f.chat}` : null },
  { id: "ntfy", name: "ntfy", doc: "ntfy", fields: [["topic", "Topic", "my-hoard"], ["server", "Your own server (empty for ntfy.sh)", "https://ntfy.example.com"]],
    build: f => {
      if (!/^[\w-]{1,64}$/.test(f.topic)) return null;
      if (!f.server) return `ntfy://${f.topic}`;
      const u = urlOf(f.server);   // (a server under a path can't be one: Apprise reads an address's path as its topics)
      return u && !u.pathname.replace(/\/$/, "") ? `${u.protocol === "https:" ? "ntfys" : "ntfy"}://${u.host}/${f.topic}` : null;
    } },
  { id: "email", name: "Email", doc: "email", fields: [["from", "Your address", "you@gmail.com"], ["password", "Password (for Gmail, an app password)", "", "password"],
      ["to", "Send to (empty for yourself)", "me@example.com"], ["smtp", "Mail server (empty to let Apprise find it)", "smtp.example.com"]],
    build: f => {
      const m = f.from.match(/^([^@\s]+)@([^@\s]+\.[^@\s]+)$/);
      if (!m || !f.password || (f.to && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.to)) || (f.smtp && !/^[\w.-]+$/.test(f.smtp))) return null;
      const q = [f.to && "to=" + encodeURIComponent(f.to), f.smtp && "smtp=" + encodeURIComponent(f.smtp)].filter(Boolean);
      return `mailtos://${encodeURIComponent(m[1])}:${encodeURIComponent(f.password)}@${m[2]}` + (q.length ? "?" + q.join("&") : "");
    } },
  { id: "pushover", name: "Pushover", doc: "pushover", fields: [["user", "User key", ""], ["token", "Application token", ""]],
    build: f => /^\w+$/.test(f.user) && /^\w+$/.test(f.token) ? `pover://${f.user}@${f.token}` : null },
  { id: "slack", name: "Slack", doc: "slack", fields: [["hook", "Webhook URL", "https://hooks.slack.com/services/..."]],
    build: f => { const m = f.hook.match(/^https:\/\/hooks\.slack\.com\/services\/(\w+)\/(\w+)\/(\w+)/); return m && `slack://${m[1]}/${m[2]}/${m[3]}`; } },
  { id: "matrix", name: "Matrix", doc: "matrix", fields: [["server", "Homeserver", "matrix.org"], ["user", "User", "hoard-bot"],
      ["password", "Password", "", "password"], ["room", "Room", "#hoard:matrix.org"]],
    build: f => {
      const host = (urlOf(/^https?:/.test(f.server) ? f.server : "https://" + f.server) || {}).host;
      return host && f.user && f.password && /^[#!]\S+:\S+$/.test(f.room)
        ? `matrixs://${encodeURIComponent(f.user)}:${encodeURIComponent(f.password)}@${host}/${encodeURIComponent(f.room)}` : null;
    } },
  { id: "gotify", name: "Gotify", doc: "gotify", fields: [["server", "Server", "https://gotify.example.com"], ["token", "Application token", ""]],
    build: f => { const u = urlOf(f.server); return u && /^[\w.-]+$/.test(f.token) ? `${u.protocol === "https:" ? "gotifys" : "gotify"}://${u.host}${u.pathname.replace(/\/$/, "")}/${f.token}` : null; } },
  { id: "webhook", name: "A webhook (JSON)", doc: "json", fields: [["url", "Its address", "https://example.com/hook"]],
    build: f => {   // (its own ?parameters go to it as they are: Apprise's -name=value)
      const u = urlOf(f.url);
      if (!u) return null;
      const q = [...u.searchParams].map(([k, v]) => `-${encodeURIComponent(k)}=${encodeURIComponent(v)}`).join("&");
      const login = u.username ? `${u.username}${u.password ? ":" + u.password : ""}@` : "";   // (a webhook behind a sign-in)
      return `${u.protocol === "https:" ? "jsons" : "json"}://${login}${u.host}${u.pathname}` + (q ? "?" + q : "");
    } },
];
// An http(s) address as typed, or null.
function urlOf(text) {
  try { const u = new URL(String(text).trim()); return /^https?:$/.test(u.protocol) && u.hostname ? u : null; } catch (e) { return null; }
}
// The services to choose from, as a select's options.
const appriseServiceOptions = () => APPRISE_SERVICES.map(x => `<option value="${x.id}">${esc(tr(x.name))}</option>`).join("");
// A service's fields, and its page in Apprise's documentation (the builder in Settings, and the setup assistant's).
function appriseFieldsHTML(id) {
  const sv = APPRISE_SERVICES.find(x => x.id === id) || APPRISE_SERVICES[0];
  return sv.fields.map(([k, label, eg, kind]) => `<label class="field-row"><span>${esc(tr(label))}</span>` +
    `<input data-apprise-field="${k}" type="${kind || "text"}" autocomplete="off" spellcheck="false"${eg ? ` placeholder="${esc(eg)}"` : ""}></label>`).join("") +
    `<p class="hint"><a href="${APPRISE_DOCS}${sv.doc}/" target="_blank" rel="noopener noreferrer">${esc(tr("{0} in Apprise's documentation", tr(sv.name)))}</a></p>`;
}
// The address a service's fields (in box) make, or null.
function appriseBuilt(id, box) {
  const sv = APPRISE_SERVICES.find(x => x.id === id);
  const f = Object.fromEntries([...box.querySelectorAll("[data-apprise-field]")].map(i => [i.dataset.appriseField, i.value.trim()]));
  return sv ? sv.build(f) || null : null;
}
// The builder's fields, for the service chosen.
function fillAppriseBuilder() {
  const pick = $("#appriseService");
  if (!pick) return;
  if (!pick.options.length) pick.innerHTML = appriseServiceOptions();
  $("#appriseFields").innerHTML = appriseFieldsHTML(pick.value);
  $("#appriseBuilt").textContent = "";
}
// The address Settings' builder makes, or null.
const buildApprise = () => appriseBuilt($("#appriseService").value, $("#appriseFields"));
document.addEventListener("change", e => { if (e.target.id === "appriseService") fillAppriseBuilder(); });
document.addEventListener("toggle", e => { if (e.target.id === "appriseBuild" && e.target.open) fillAppriseBuilder(); }, true);
document.addEventListener("click", async e => {   // the builder's Add it: kept at once, on its own (issue #287)
  if (!e.target.closest("#appriseAdd")) return;
  const made = buildApprise();
  if (!made) { $("#appriseBuilt").textContent = tr("Fill in the fields with what the service gives you. That isn't an address yet."); return; }
  const replacing = APPRISE_REPLACING;
  const ok = await appriseChange(replacing ? { action: "replace", id: replacing, urls: made } : { action: "add", urls: made },
                                 tr(replacing ? "Changed. Send it a test to check it." : "Added. Send it a test to check it."));
  if (!ok) return;
  for (const i of $("#appriseFields").querySelectorAll("[data-apprise-field]")) i.value = "";
  $("#appriseBuilt").textContent = "";
});
document.addEventListener("click", e => {   // Change...'s Cancel: the builder adds again
  if (!e.target.closest("#appriseNoReplace")) return;
  APPRISE_REPLACING = "";
  fillApprise();
});
document.addEventListener("click", async e => {   // one address's Send a test, Change... or Remove
  const b = e.target.closest("[data-apprise-do]");
  if (!b) return;
  const li = b.closest("[data-apprise-id]"), id = li.dataset.appriseId, x = ((SETTINGS.apprise || {}).addresses || []).find(a => a.id === id) || {};
  const named = `${tr(x.service || "")}${x.label ? ` (${x.label})` : ""}`;
  if (b.dataset.appriseDo === "test") {
    winNote("settingsPanel", tr("Sending a test..."));
    const r = await apiPost("/api/apprise/test", { id });
    winNote("settingsPanel", "");
    toast(r.ok && r.data.ok ? tr("Sent. Check that it arrived.") : (r.data.error || tr("That can't be done.")));
  } else if (b.dataset.appriseDo === "remove") {
    if (!await ask(tr("Remove {0}? Nothing more is sent to it.", named), tr("Remove"))) return;
    appriseChange({ action: "remove", id }, tr("Removed."));
  } else {   // Change...: the builder makes the new one, to put in its place
    APPRISE_REPLACING = id;
    const svc = { Discord: "discord", Telegram: "telegram", ntfy: "ntfy", Email: "email", Pushover: "pushover", Slack: "slack",
                  Matrix: "matrix", Gotify: "gotify", Webhook: "webhook" }[x.service];
    $("#appriseBuild").open = true;
    if (svc) { $("#appriseService").value = svc; fillAppriseBuilder(); }
    fillApprise();
    const first = $("#appriseFields input");
    if (first) first.focus();
  }
});
// Acknowledgements (issue #227): everything Hoard uses or ships, with its license (/api/credits), read the first time
// it's opened; a license's text where Hoard has it, in a dialog
async function showAcks() {
  const box = $("#acksList");
  if (box.dataset.read) return;
  const r = await api("/api/credits");
  if (!r.ok) { box.textContent = tr("That can't be done."); return; }
  box.dataset.read = "1";
  box.innerHTML = (await r.json()).groups.map(g => `<h4>${esc(tr(g.title))}</h4><ul>${g.items.map(i =>
    `<li><a href="${esc(safeUrl(i.url))}" target="_blank" rel="noopener noreferrer" translate="no">${esc(i.name)}</a>` +
    (i.about ? `<span class="lic">${esc(tr(i.about))}</span>` : `<span class="lic" translate="no">${esc(i.license)}</span>`) +   // (a tool Hoard works with: what it does with it)
    (i.text ? `<button class="linkish" data-ack="${esc(i.name)}">${esc(tr("License"))}</button>` : "") + `</li>`).join("")}</ul>`).join("");
}
// Show one of the Acknowledgements' license texts.
async function showAckText(name) {
  const r = await api(`/api/credits/license?name=${encodeURIComponent(name)}`);
  const data = await r.json();
  if (!r.ok) { toast(data.error || tr("That can't be done.")); return; }
  askForm({ width: "wide", icon: "info", title: name, nameTitle: true, cancel: "", ok: tr("Close"),
            blocks: [{ type: "pre", cls: "ack-text", text: data.text }] });
}
document.addEventListener("toggle", e => { if (e.target.id === "acks" && e.target.open) showAcks(); }, true);
document.addEventListener("click", e => { const b = e.target.closest("[data-ack]"); if (b) showAckText(b.dataset.ack); });
// Settings' Apprise buttons: send a test, add an address, or remove one.
async function appriseAct(id) {
  if (id === "appriseTest") {
    winNote("settingsPanel", tr("Sending a test..."));
    const r = await apiPost("/api/apprise/test", {});
    winNote("settingsPanel", "");
    toast(r.ok && r.data.ok ? tr("Sent. Check that it arrived.") : (r.data.error || tr("That can't be done.")));
    return;
  }
  const forget = id === "appriseForget";
  // (pasted ones are added to those kept; the box is empty once they are, as they're never shown)
  if (!forget && !$("#setApprise").value.trim()) { toast(tr("Type an address first, one a line.")); $("#setApprise").focus(); return; }
  if (forget && !await ask(tr("Forget the Apprise addresses? Nothing is sent until you add one again."), tr("Forget"))) return;
  const ok = await appriseChange(forget ? { forget: true } : { action: "add", urls: $("#setApprise").value });
  if (!ok) return;
  $("#setApprise").value = "";
  const n = ((SETTINGS.apprise || {}).addresses || []).length;
  toast(forget ? tr("Forgotten.") : tr(n === 1 ? "Kept 1 address." : "Kept {0} addresses.", n));
}
document.addEventListener("click", e => {
  const b = e.target.closest("#appriseSave, #appriseTest, #appriseForget");
  if (b) appriseAct(b.id);
});
document.addEventListener("click", async e => {   // a sample of a kind of news, sent to every address (issue #457)
  const b = e.target.closest("[data-apprise-sample]");
  if (!b) return;
  winNote("settingsPanel", tr("Sending a test..."));
  const r = await apiPost("/api/apprise/test", { sample: b.dataset.appriseSample });
  winNote("settingsPanel", "");
  toast(r.ok && r.data.ok ? tr("Sent. Check that it arrived.") : (r.data.error || tr("That can't be done.")));
});
// The part of the settings a control changes, as it's saved (null for one that isn't saved on its own).
function settingsPart(el) {
  if (el.dataset.appriseEvent) return { apprise_events: [...document.querySelectorAll("[data-apprise-event]:checked")].map(b => b.dataset.appriseEvent) };
  if (el.dataset.colour) {   // all of them, so what's saved is what you see
    const mine = {};
    for (const i of document.querySelectorAll("#customColours input[data-colour]")) mine[i.dataset.colour] = i.value;
    return { display: { colours: "custom", custom_colours: mine } };
  }
  if (el.dataset.setStore) return { stores: { [el.dataset.setStore]: { [el.dataset.opt]: el.checked } } };
  if (el.name === "setTheme") return { display: { theme: el.value } };
  if (el.id === "setLanguage") return { display: { language: el.value } };
  if (el.name === "setMode") return { display: { mode: el.value } };
  if (el.name === "setStyle") return { display: { style: el.value } };
  switch (el.id) {
    case "setRoot": { const root = el.value.trim(); return { root: root === SETTINGS.default_root ? "" : root }; }
    case "setOffline": return { offline_images: el.checked };
    case "setStoreTags": return { store_tags: el.checked };
    case "setAskFiles": DATA.ask_files = el.checked; return { ask_files: el.checked };
    case "setUpdates": return { check_for_updates: el.checked };
    case "setBetas": return { beta_updates: el.checked };
    case "setBackground": return { close_to_taskbar: el.checked };
    case "setBrowser": return { browser_channel: el.value };
    case "setBrowserPath": return { browser_path: el.value.trim() };
    case "setRoutine": return { routine_hours: Number(el.value) };
    case "setNewDays": return { new_days: Number(el.value) };
    case "setRetries": return { download_retries: Number(el.value) };
    case "setPrevious": return { keep_previous: Number(el.value) };
    case "setGlowOn": return { display: { glow: el.checked } };
    case "setSeasonal": return { display: { seasonal: el.checked } };
    case "setColours": return { display: { colours: el.value } };
    case "setFont": return { display: { font: el.value } };
    case "setSpacing": return { display: { spacing: el.checked } };
    case "setCardOutlines": return { display: { card_outlines: el.checked } };
    case "setBlurAdult": return { display: { blur_adult: el.checked } };
    case "setTextSize": case "setPause": case "setMotion":
      return { display: { text_size: Number($("#setTextSize").value), pause_animations: $("#setPause").checked,
                          reduce_motion: $("#setMotion").checked } };
    case "setShops": return { payhip_shops: el.value.split("\n").map(x => x.trim()).filter(Boolean) };
  }
  return null;
}
const RELOAD_AFTER = ["root", "stores", "payhip_shops", "new_days", "offline_images"];
let saving = Promise.resolve();
// Save the setting a control changes, as soon as it changes.
function autosave(el) {
  const part = SETTINGS && settingsPart(el);
  if (part) savePart(part);
}
// Save part of the settings, one change at a time in the order they were made, saying when it's saved.
function savePart(part) {
  saving = saving.then(async () => {   // one at a time, in the order they were made
    winNote("settingsPanel", "Saving…");
    const r = await apiPost("/api/settings", part);
    if (!r.ok) {
      toast(r.data.error || "That setting wasn't saved.");
      winNote("settingsPanel", "Not saved");
      if (r.data.settings) { SETTINGS = r.data.settings; fillSettings(); }   // put back as it is
      return;
    }
    SETTINGS = r.data.settings;
    if (part.display && "language" in part.display) { location.reload(); return; }   // the page comes again in it
    applyDisplay(SETTINGS.display);
    if ("display" in part) refitWindows();
    if (part.display && "colours" in part.display) fillColours();
    if (part.display && ("theme" in part.display || "mode" in part.display)) fillThemes();   // (the tick, and its pictures' mode)
    if ("browser_channel" in part || "browser_path" in part) fillBrowser();
    if ("beta_updates" in part) showUpdate();   // a beta found earlier shows, or stops showing, as an update
    if ("file_rules" in part) drawFileRules();
    winNote("settingsPanel", "Saved", true);
    if (Object.keys(part).some(k => RELOAD_AFTER.includes(k))) T.reload();
  });
}
// Files to leave out of every download (issue #225): rules by kind of file, or words in its name, for every store or
// one; each product's own are chosen in Download new's list, and remembered (hoard/downloader.py: left_out)
const FILE_KINDS = { unitypackage: "Unity packages", archive: "Archives (ZIP, 7z, RAR)",
  layered: "Layered images (Photoshop, Clip Studio, Krita, SAI)", picture: "Pictures and textures", blender: "Blender files",
  substance: "Substance Painter projects", pawpaint: "PawPaint projects",
  model: "3D models (FBX, OBJ, VRM, glTF)", audio: "Sound", video: "Video", document: "Documents (PDF, text)" };
// (the stores Hoard downloads from: not Payhip, nor Jinxxy, which Hoard no longer reaches: stores/policy.py)
const RULE_STORES = { all: "from every store", booth: "from Booth", gumroad: "from Gumroad", itch: "from itch.io" };
// Draw the rules for which files to download.
function drawFileRules() {
  const box = $("#fileRules");
  if (!box || !SETTINGS) return;
  const rules = SETTINGS.file_rules || [];
  box.innerHTML = rules.map((r, i) => `<li><span>${esc(r.kind ? tr(FILE_KINDS[r.kind] || r.kind) : tr("Files named with {0}", r.words))}, ` +
    `${esc(tr(RULE_STORES[r.store] || r.store))}</span><button class="linkish" data-rule-out="${i}">${esc(tr("Remove"))}</button></li>`).join("") ||
    `<li class="none">${esc(tr("None: every file is downloaded."))}</li>`;
  const what = $("#ruleWhat");
  if (!what.options.length) {
    what.innerHTML = Object.entries(FILE_KINDS).map(([k, label]) => `<option value="kind:${k}">${esc(tr(label))}</option>`).join("") +
      `<option value="words">${esc(tr("Files named with..."))}</option>`;
    $("#ruleStore").innerHTML = Object.entries(RULE_STORES).map(([k, label]) => `<option value="${k}">${esc(tr(label))}</option>`).join("");
  }
  $("#ruleWords").hidden = what.value !== "words";
}
// Add a rule for which files to download, or remove one.
function wireFileRules() {
  // the rules as they are now, shown at once, then saved: a second change before the first is saved builds on it
  const setRules = rules => { SETTINGS.file_rules = rules; drawFileRules(); savePart({ file_rules: rules }); };
  $("#ruleWhat").addEventListener("change", () => { $("#ruleWords").hidden = $("#ruleWhat").value !== "words"; if (!$("#ruleWords").hidden) $("#ruleWords").focus(); });
  $("#ruleAdd").addEventListener("click", () => {
    const what = $("#ruleWhat").value, store = $("#ruleStore").value, words = $("#ruleWords").value.trim();
    if (what === "words" && !words) { toast(tr("Type the words to leave out, such as quest or android.")); $("#ruleWords").focus(); return; }
    const rule = what === "words" ? { store, words } : { store, kind: what.slice(5) };
    $("#ruleWords").value = "";
    setRules([...(SETTINGS.file_rules || []), rule]);
  });
  $("#fileRules").addEventListener("click", e => {
    const b = e.target.closest("[data-rule-out]");
    if (b) setRules((SETTINGS.file_rules || []).filter((_, i) => i !== +b.dataset.ruleOut));
  });
}
/* ---------- Settings' frame (issues #421 and #422, ui/Settings.svelte): its parts as cards, each setting a row in one,
   Find a setting, and Features: the parts of Hoard you can turn off, so what you don't use is out of your way. A part
   turned off leaves the bar, the menus and the pages (html's data-off names it; each of its pieces has data-feature),
   and the lists leave out what's its own; nothing it keeps is deleted, and turning it on brings it all back. */
// The parts of Hoard you can turn off ({key, title, about, needs}: ui/settings.js has the list).
const featureList = () => HoardUI.settings.FEATURES;
// The part of Hoard a part is in ("" for none), which turned off turns it off too.
const featureNeeds = key => (featureList().find(f => f.key === key) || {}).needs || "";
// Whether a part of Hoard is on: it, and the part it's in (a wishlist is one of Sets and Wishlists; a price, a
// wishlist's).
const featureOn = key => (UI.features || {})[key] !== false && (!featureNeeds(key) || featureOn(featureNeeds(key)));
// Whether a product is left out of the pages because a part of Hoard it's in is turned off: Local's own, or one for
// adults.
const featureHides = a => (a.store === "Local" && !featureOn("local")) || (!!a.adult && !featureOn("adult"));
// Whether a set is left out: every set with Sets and Wishlists off, a wishlist with Wishlists off, one for adults.
const featureHidesSet = s => !featureOn("sets") || (isWish(s) && !featureOn("wishlists")) || (!!s.adult && !featureOn("adult"));
// The parts of Hoard turned off, in a word (to tell whether what's left out has changed).
const featuresOff = () => featureList().map(f => f.key).filter(k => !featureOn(k)).join(" ");
const FEATURE_VIEWS = new WeakMap();   // the app's data for a view -> {off, data}: that data, with what's off left out
// A view's data (field: its products' list) with what's turned off left out. It's the same object each time for the
// same data and the same parts off, so what's read for it (its sets) isn't read again as you go between the views; with
// nothing off, it's the app's own. The app's copy is never changed: turned on again, it's all there.
function featureData(response, field) {
  const off = featuresOff();
  if (!off || !response) return response;
  const was = FEATURE_VIEWS.get(response);
  if (was && was.off === off) return was.data;
  const data = { ...response, [field]: (response[field] || []).filter(a => !featureHides(a)) };
  if (Array.isArray(response.sets)) data.sets = response.sets.filter(x => !featureHidesSet(x));
  FEATURE_VIEWS.set(response, { off, data });
  return data;
}
// The sets and wishlists as /api/sets has them, with what's turned off left out: the sets left out of the views, and
// the products in them that are (for adults, or Local's).
function featureSets(got) {
  if (!got || !Array.isArray(got.sets) || !featuresOff()) return got;
  return { ...got, sets: got.sets.filter(x => !featureHidesSet(x)).map(x => ({ ...x,
    items: (x.items || []).filter(i => !(i.adult && !featureOn("adult")) && !(i.local && !i.placeholder && !featureOn("local"))) })) };
}
// Draw Settings' frame, once, as the page starts (its switches show the parts turned off once the page has them).
function wireSettingsFrame() {
  HoardUI.settings.frame($("#settingsPanel"), { on: UI.features || {}, change: setFeature, tr });
}
// Show and hide the parts of Hoard as they're turned on and off.
function applyFeatures() {
  const off = featureList().map(f => f.key).filter(k => !featureOn(k));
  if (off.length) document.documentElement.dataset.off = off.join(" ");
  else delete document.documentElement.dataset.off;
  HoardUI.settings.features(UI.features || {});
  if (!featureOn("projects") && $("#projectsWin") && !$("#projectsWin").hidden) openProjects(false);
  // (the page it was on has gone: its view's own page, all of it)
  if ((!featureOn("sets") && inSets()) || (!featureOn("local") && state.store === "Local")) { state.store = ""; state.set = ""; }
}
// A part of Hoard turned on or off, in Settings' Features.
function setFeature(key, on) {
  uiSave({ features: { [key]: on } });
  applyFeatures();
  load(false, true);   // (each view's products again, from what the app has: what's turned off left out)
}
// The part of Hoard to ask about turning on for this one: it, or the part it's in, as far up as is turned off.
function featureAsked(key) {
  let want = key;
  while (featureNeeds(want) && !featureOn(featureNeeds(want))) want = featureNeeds(want);
  return want;
}
// Something asked for a part of Hoard that's turned off (a hoard:// link, a file dropped): it says so, and turns it on
// if you say so. Resolves whether it's on now.
async function featureNeeded(key) {
  if (featureOn(key)) return true;
  const want = featureAsked(key);   // (the part it's in first, when that's off)
  const f = featureList().find(x => x.key === want);
  if (!await ask(tr("{0} is turned off in Settings, under Features. Turn it on?", tr(f.title)), "Turn it on")) return false;
  setFeature(want, true);
  return featureNeeded(key);
}

// Save each setting as it changes.
function wireAutosave() {
  wireFileRules();
  $("#setBrowser").addEventListener("change", showBrowserInUse);   // at once, before it's saved
  $("#setBrowserBrowse").addEventListener("click", async () => {   // another Chromium browser: its program
    const box = $("#setBrowserPath");
    if (await browseInto(box, "file")) autosave(box);
  });
  $("#settingsPanel").addEventListener("change", e => { if (e.target.matches("input, select, textarea")) autosave(e.target); });
  $("#setRootBrowse").addEventListener("click", async () => {
    if (SETTINGS && await browseInto($("#setRoot"))) autosave($("#setRoot"));
  });
  $("#setRootDefault").addEventListener("click", () => {
    if (!SETTINGS) return;
    $("#setRoot").value = SETTINGS.default_root;
    autosave($("#setRoot"));
  });
}

// A size in bytes, KB, MB or GB.
function sizeText(n) {
  const units = ["bytes", "KB", "MB", "GB"];
  let i = 0;
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
  return i ? `${n.toFixed(1)} ${units[i]}` : tr("{0} bytes", Math.round(n));
}
// A time in seconds, minutes or hours and minutes (the minutes rounded first, so never "60 min" or "1 h 60 min").
function timeLeft(s) {
  s = Math.max(0, Math.round(s));
  const m = Math.round(s / 60);
  return s < 60 ? tr("{0} s", s) : m < 60 ? tr("{0} min", m) : tr("{0} h {1} min", Math.floor(m / 60), m % 60);
}
// Issue #475: about how long a task's own count has left ("" before Hoard can tell, and while it waits).
function paceText(p) {
  if (!p || p.left == null || p.waiting) return "";
  return p.left < 10 ? tr("almost done") : tr("about {0} left", timeLeft(p.left));
}
// What a running task says, with about how long its count has left: the bar's pill.
const jobSaid = j => [j.message || "", paceText(j.pace)].filter(Boolean).join(" · ");
// A task's own count (jobs.pace: "7 of 40" in what it says), as a bar with how far and about how long is left. While
// it waits (a store slowing Hoard down, a big file), its message says what for, and the bar is dimmed.
function paceHtml(p) {
  if (!p || !p.total) return "";
  const of = tr("{0} of {1}", p.done.toLocaleString(), p.total.toLocaleString());
  return `<div class="xfer pace${p.waiting ? " waiting" : ""}"><div class="xfer-bar" role="progressbar" aria-label="${esc(of)}" ` +
    `aria-valuemin="0" aria-valuemax="${p.total}" aria-valuenow="${p.done}"><span style="width: ${Math.min(100, p.done * 100 / p.total).toFixed(1)}%"></span></div>` +
    `<div class="xfer-stats"><span>${esc(of)}</span><span>${esc(paceText(p))}</span></div></div>`;
}
// A file's transfer: its name, a bar, how much of it, how fast and how long is left.
function transferHtml(t) {
  if (!t || !t.file) return "";
  const pct = t.total ? Math.min(100, (t.got || 0) * 100 / t.total) : null;
  const stats = [t.total ? tr("{0} of {1}", sizeText(t.got || 0), sizeText(t.total)) : tr("{0} so far", sizeText(t.got || 0))];
  if (t.speed != null) stats.push(`${sizeText(t.speed)}/s`);
  if (t.eta != null) stats.push(tr("{0} left", timeLeft(t.eta)));
  const bar = pct == null
    ? `<div class="xfer-bar unknown" role="progressbar" aria-label="${esc(t.file)}"><span></span></div>`
    : `<div class="xfer-bar" role="progressbar" aria-label="${esc(t.file)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.floor(pct)}"><span style="width: ${pct.toFixed(1)}%"></span></div>`;
  return `<div class="xfer"><div class="xfer-file" title="${esc(t.file)}" translate="no">${esc(t.file)}</div>${bar}` +
    `<div class="xfer-stats"><span>${pct == null ? "" : Math.floor(pct) + "%"}</span><span>${esc(stats.join(" · "))}</span></div></div>`;
}
function showTransfer(box, t) {   // updates the bar in place, so it slides rather than jumps
  if (!t || !t.file) { box.hidden = true; box.innerHTML = ""; box.dataset.file = ""; return; }
  box.hidden = false;
  const fresh = document.createElement("div");
  fresh.innerHTML = transferHtml(t);
  const bar = box.querySelector(".xfer-bar"), next = fresh.querySelector(".xfer-bar");
  if (box.dataset.file !== t.file || !bar || bar.className !== next.className) {
    box.dataset.file = t.file;
    box.replaceChildren(...fresh.childNodes);
    return;
  }
  bar.firstElementChild.style.width = next.firstElementChild.style.width;
  if (next.hasAttribute("aria-valuenow")) bar.setAttribute("aria-valuenow", next.getAttribute("aria-valuenow"));
  box.querySelector(".xfer-stats").replaceWith(fresh.querySelector(".xfer-stats"));
}

// Issue #420: the bar marks one tab, what's in front: Projects or Tasks while its window is open over the page (one
// window at a time: winOpened), else the page the view is on (Library, Downloads, Local, or Sets and Wishlists, by its
// link). The views say which page they're on, and the windows mark the bar as they open and close; nothing else marks
// a tab, so one marked by the page before can't stay marked.
let barPage = null;
// Mark the bar's tab for what's in front (page: the view's page, by its link, when it's changed).
function markBar(page) {
  if (page) barPage = page;
  for (const a of document.querySelectorAll(".apptabs a"))
    if (a.getAttribute("href") === barPage) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  const bar = $(".bar"), front = ["projects", "tasks"].find(w => $(`#${w}Win`) && !$(`#${w}Win`).hidden);
  if (bar && front) bar.dataset.front = front; else if (bar) delete bar.dataset.front;
}

let tasksTimer = null, tasksShown = "";
// Open the tasks window or close it (open: which; else the other way).
function openTasks(open) {
  const w = $("#tasksWin"), show = open ?? w.hidden;
  w.hidden = !show;
  $("#tasksTab").setAttribute("aria-expanded", String(show));
  markBar();
  clearTimeout(tasksTimer);
  if (show) { tasksShown = ""; loadTasks(); }
}
// Read the tasks (each lane's job, what's waiting and what's done), again shortly while the window's open.
async function loadTasks() {
  clearTimeout(tasksTimer);
  if ($("#tasksWin").hidden) return;
  try {
    const r = await api("/api/tasks", { cache: "no-store" });
    if (r.ok) renderTasks(await r.json());
  } catch (e) { /* Hoard stopped: the page says so elsewhere */ }
  tasksTimer = setTimeout(loadTasks, 1500);
}
const OUTCOMES = { done: "Done", partial: "Partly done", failed: "Failed", stopped: "Stopped" };
const STOPPABLE = ["download", "check-updates", "sync", "konoasset", "bblm"];   // (another tool's library: between products)
// A time, as this computer writes one.
function whenDone(iso) { const d = new Date(iso); return isNaN(d) ? "" : d.toLocaleString(document.documentElement.lang || undefined, { dateStyle: "medium", timeStyle: "short" }); }
// How long it took from a to b, in seconds, minutes or hours.
function tookTime(a, b) {
  const s = (Date.parse(b) - Date.parse(a)) / 1000;
  return isNaN(s) ? "" : s < 60 ? `${Math.max(0, Math.round(s))} s` : s < 3600 ? `${Math.round(s / 60)} min` : `${(s / 3600).toFixed(1)} h`;
}
// Draw the tasks window: what's running in each lane, what's waiting, and what's done (only when it's changed).
function renderTasks(t) {
  const json = JSON.stringify(t);
  if (json === tasksShown) return;
  tasksShown = json;
  const open = new Set([...document.querySelectorAll("#tasksBody details[open]")].map(d => d.dataset.id));
  // where each log was scrolled to, and the panel: drawn again, they'd start from the top on every new line
  const place = new Map([...document.querySelectorAll("#tasksBody details[data-id] pre")].map(pre =>
    [pre.closest("details").dataset.id, { top: pre.scrollTop, atEnd: pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 4 }]));
  const win = $("#tasksWin"), winTop = win ? win.scrollTop : 0;
  // (Projects' tasks run in a lane of their own, beside the rest; so do small tasks that don't get in the way of
  // what the main lane runs: the side lane, issue #403)
  const cur = t.current, pj = t.project, side = t.side;
  // The problems a finished task reported.
  const problems = h => ((h.report && h.report.problems) || []);
  // A running task, with its progress and its Stop and Force stop buttons.
  const running = (c, lane) => `<div class="task run"><div class="task-top"><span class="spin" aria-hidden="true"></span><b>${esc(c.label)}</b>` +
      (lane === "projects" ? `<button class="ghost sm" data-task="stop" data-lane="${lane}" title="${esc(tr("Stop it at its next step. Anything it was changing is put back as it was"))}">Stop</button>`
        : (STOPPABLE.includes(c.task) ? `<button class="ghost sm" data-task="stop" data-lane="${lane || ""}">Stop</button>` : "") +
          `<button class="ghost sm" data-task="force" data-lane="${lane || ""}" title="End it now, whatever it's doing">Force stop</button>`) + `</div>` +
      (c.transfer ? transferHtml(c.transfer) : `<p class="task-msg">${esc(c.message || "Starting")}</p>`) + paceHtml(c.pace) +
      `<details class="live" data-id="${esc(c.id)}"${open.has(c.id) ? " open data-kept" : ""}><summary>Progress</summary><pre>${esc((c.log || []).join("\n"))}</pre></details></div>`;
  $("#tasksBody").innerHTML =
    `<h3>Running</h3>` + (cur || pj || side ? (cur ? running(cur) : "") + (side ? running(side, "side") : "") + (pj ? running(pj, "projects") : "")
      : `<p class="none">Nothing is running.</p>`) +
    `<h3>Waiting <span class="n">${t.queue.length || ""}</span>${t.queue.length > 1 ? `<button class="linkish" data-task="clear-queue">Clear</button>` : ""}</h3>` +
    (t.queue.length
      ? `<ol class="tasklist">${t.queue.map(q => `<li class="task"><span>${esc(q.label)}</span>` +
          `<button class="untag" data-task="remove" data-id="${esc(q.id)}" aria-label="Take ${esc(q.label)} off the queue">×</button></li>`).join("")}</ol>`
      : `<p class="none">Nothing is waiting. Anything you start while something else is running waits here for its turn.</p>`) +
    `<h3>Finished${t.history.length ? `<button class="linkish" data-task="clear-history">Clear</button>` : ""}</h3>` +
    (t.history.length ? t.history.map(h =>
      `<details class="task done-${esc(h.outcome)}" data-id="${esc(h.id)}"${open.has(h.id) ? " open" : ""}>` +
      `<summary><span class="outcome">${OUTCOMES[h.outcome] || "Done"}</span><b>${esc(h.label)}</b>` +
      `<span class="when">${esc(whenDone(h.ended))}${h.started ? ` · took ${esc(tookTime(h.started, h.ended))}` : ""}</span></summary>` +
      (h.message ? `<p class="task-msg">${esc(h.message)}</p>` : "") +
      (problems(h).length ? `<ul class="problems">${problems(h).map(p => `<li>${esc(p)}</li>`).join("")}</ul>` : "") +
      ((h.log || []).length ? `<pre>${esc(h.log.join("\n"))}</pre>` : "") + `</details>`).join("")
      : `<p class="none">Nothing yet. Each refresh, sync and download is listed here when it's done.</p>`);
  renderBackgroundTasks(t.background || []);
  for (const pre of document.querySelectorAll("#tasksBody details[data-id] pre")) {
    const d = pre.closest("details"), was = place.get(d.dataset.id);
    // what's running follows its newest lines, unless you've scrolled up to read; the rest stay where they were
    pre.scrollTop = d.classList.contains("live") && (!was || was.atEnd) ? pre.scrollHeight : was ? was.top : 0;
  }
  if (win) win.scrollTop = winTop;
  taskCount((cur ? 1 : 0) + (pj ? 1 : 0) + (side ? 1 : 0) + t.queue.length);
}
// Background readers keep a quiet, separate group and use text nodes for all progress.
function renderBackgroundTasks(tasks) {
  if (!tasks.length) return;
  const group = document.createElement("section"); group.className = "background-tasks";
  const heading = document.createElement("h3"); heading.textContent = tr("Background work"); group.append(heading);
  const note = document.createElement("p"); note.className = "none";
  note.textContent = tr("Background work pauses while your tasks run. Completed work is kept when Hoard closes."); group.append(note);
  const labels = { "package-reader": tr("Reading packages"), "routine-check": tr("Routine check"),
    "hoard-update-check": tr("Checking Hoard updates"), "picture-matching": tr("Matching pictures") };
  const maintenance = { "Checking Unity catalog": tr("Checking Unity catalog"), "Updating Unity catalog": tr("Updating Unity catalog"),
    "Caching store pictures": tr("Caching store pictures"), "Forgetting old share links": tr("Forgetting old share links") };
  const statuses = { running: tr("Running"), waiting: tr("Waiting"), paused: tr("Paused"), stopped: tr("Stopped"), complete: tr("Done") };
  for (const task of tasks) {
    const row = document.createElement("div"); row.className = "task background-task"; row.dataset.backgroundId = task.id;
    const top = document.createElement("div"); top.className = "task-top";
    const title = document.createElement("b"); title.textContent = labels[task.id] || maintenance[task.label] || task.label; top.append(title);
    const status = document.createElement("span"); status.textContent = statuses[task.status] || ""; top.append(status);
    const paused = task.status === "paused" || task.status === "stopped";
    for (const action of paused ? ["resume"] : ["pause", "stop"]) {
      const button = document.createElement("button"); button.className = "ghost sm";
      button.dataset.backgroundAction = action; button.dataset.backgroundId = task.id;
      button.textContent = action === "resume" ? tr("Resume") : action === "pause" ? tr("Pause") : tr("Stop");
      top.append(button);
    }
    row.append(top);
    const progress = task.progress || {};
    if (Number.isFinite(progress.total) && progress.total > 0) {
      const bar = document.createElement("progress"); bar.max = progress.total; bar.value = Math.min(progress.done || 0, progress.total);
      bar.setAttribute("aria-label", title.textContent); row.append(bar);
      const count = document.createElement("span"); count.textContent = tr("{0} of {1}", progress.done || 0, progress.total); row.append(count);
    }
    if (task.error) {
      const error = document.createElement("p"); error.className = "err";
      error.textContent = tr("A background task couldn't finish. Try again, or create a support report."); row.append(error);
    }
    group.append(row);
  }
  $("#tasksBody").append(group);
}
// Add packages: a repository folded away stays so while you're in Projects
document.addEventListener("toggle", e => {
  const d = e.target;
  if (!d.matches || !d.matches(".pj-repo") || PJ.pkFind) return;
  if (d.open) PJ.repoShut.delete(d.dataset.repo); else PJ.repoShut.add(d.dataset.repo);
}, true);
// opening what's running shows its newest lines (while it was closed, it had no size to scroll)
document.addEventListener("toggle", e => {
  const d = e.target;
  if (!d.matches || !d.matches("#tasksBody details.live[open]")) return;
  if (d.hasAttribute("data-kept")) { d.removeAttribute("data-kept"); return; }   // open before it was drawn again: left in place
  const pre = d.querySelector("pre");
  if (pre) pre.scrollTop = pre.scrollHeight;
}, true);
// What's running and waiting, in every lane: Projects' tasks have a lane of their own (/api/status's project_job), and
// so do small tasks beside the main lane's (side_job, issue #403)
const jobCount = st => [st.job || {}, st.project_job || {}, st.side_job || {}].reduce((n, j) => n + (j.running ? 1 : 0) + (j.queue || []).length, 0);
// A job the page was watching has ended: what it changed is read again (both pages' watchers call this)
function jobEnded(was, j) {
  if ((was === "wishlists" || was === "links") && j.task !== was) loadSets();   // (the wishlists read, or the products a link added, show without a reload)
}
// The count on the Tasks button: how many are running or waiting.
function taskCount(n) {
  const b = $("#tasksCount");
  if (b) { b.hidden = !n; b.textContent = n || ""; }
}
// A name for something new (a set), or a tag: Hoard's own pop-up, the name chosen, or "" when it's cancelled. opts:
// {max: longest, hint: a line under the title, icon, ok: its button; suggest: [{name, count}] to choose from as you
// type (your tags), create: whether a name that isn't one of them can be given, prefix: shown before each ("#");
// fill: what goes in the title's {0}, {1}, put in once it's cut into its title and the line under it, so a name with a
// colon in it ("Q&A: Test") stays whole}.
function askName(title, value = "", opts = {}) {
  const head = HoardUI.dialogs.heading(tr(title), true), fill = s => opts.fill ? tr(s, ...opts.fill) : s;
  return HoardUI.dialogs.open({ kind: "text", inputId: "askName", title: fill(head.title), detail: opts.hint ? tr(opts.hint) : fill(head.detail),
    paras: head.more.map(fill), value, max: opts.max || 60, icon: opts.icon || "pencil", ok: tr(opts.ok || "OK"),
    suggest: opts.suggest || null, create: opts.create !== false, prefix: opts.prefix || "", norm, tr });
}
/* ---------- Bring in a KonoAsset library (issue #305): its data folder, what bringing it in would do, then Bring in
   or Cancel. Hoard only reads KonoAsset's folder; what it brings in is a task (Tasks), and bringing in again adds only
   what's new. */
// Ask for a folder: a box for its path, and Browse in Hoard's window. Its path, or "" when cancelled.
function askFolder(title, hint, value = "") {
  return HoardUI.dialogs.open({ kind: "folder", inputId: "askFolder", title: tr(title), detail: hint ? tr(hint) : "",
    value, max: 1000, icon: "folder", ok: tr("Next"), browse: canPick() ? input => browseInto(input) : null, norm, tr });
}
// What bringing in a KonoAsset library would do (/api/konoasset/preview), in words.
function konoSummary(s) {
  const lines = [tr("In KonoAsset: {0}.", tr(s.total === 1 ? "1 product" : "{0} products", s.total))];
  if (s.matched) lines.push(tr("Already in your library, by their BOOTH item: {0}. Their tags and notes go on those products.", s.matched));
  if (s.local) lines.push(tr("New Local products: {0}. Their files stay where they are, in KonoAsset's folder.", s.local));
  if (s.tags) lines.push(tr("Tags: {0}, of which {1} are new to you (its tags, categories and the avatars a wearable fits).", s.tags, s.new_tags));
  if (s.notes) lines.push(tr("Notes, from its memos and what each needs: {0}. A note you've written already stays.", s.notes));
  if (s.before) lines.push(tr("Brought in before, and left as they are: {0}.", s.before));
  if (s.left_out) lines.push(tr("Left out, with no files and not in your library: {0} ({1}).", s.left_out, s.left_out_names.join(", ")));
  return lines.join("\n\n");
}
// Settings' Bring in from KonoAsset...: choose its data folder, see what it would do, then bring it in.
async function konoBringIn(path = "") {
  path = await askFolder("KonoAsset's data folder", "The folder with metadata, data and images in it. KonoAsset's Settings say where it is. Hoard only reads it.", path);
  if (!path) return;
  const r = await apiPost("/api/konoasset/preview", { path });
  if (!r.ok) { toast(tr(r.data.error || "That folder couldn't be read.")); return konoBringIn(path); }
  const s = r.data;
  if (!s.matched && !s.local) {
    await ask(tr("Nothing new to bring in from KonoAsset.") + "\n\n" + konoSummary(s), "OK", false, "");
    return;
  }
  if (!await ask(konoSummary(s) + "\n\n" + tr("Nothing in KonoAsset's folder is changed."), "Bring in")) return;
  if (s.local && !await featureNeeded("local")) return;   // (what it makes Local products of needs Local on)
  const go = await apiPost("/api/konoasset/bring-in", { path, confirm: true });
  if (!go.ok) { toast(go.data.error || "It didn't start."); return; }
  toast(go.data.queued ? "Bringing in from KonoAsset once what's running has finished. Follow it in Tasks." : "Bringing in from KonoAsset. Follow it in Tasks.");
}
document.addEventListener("click", e => { if (e.target.closest("[data-konoasset]")) konoBringIn(); });
/* ---------- Bring in a BB's Library Manager library (issue #416), as KonoAsset's is: its root folder, what bringing it
   in would do, then Bring in or Cancel. Hoard only reads its folder. */
// What bringing in a BB's Library Manager library would do (/api/bblm/preview), in words.
function bblmSummary(s) {
  const lines = [tr("In BB's Library Manager: {0}.", tr(s.total === 1 ? "1 product" : "{0} products", s.total))];
  if (s.matched) lines.push(tr("Already in your library, by their BOOTH item: {0}. Their tags go on those products.", s.matched));
  if (s.in_local) lines.push(tr("Already in Local, from its folder: {0}. Their tags go on those products.", s.in_local));
  if (s.local) lines.push(tr("New Local products: {0}. Their files stay where they are, in its folder, and each keeps the page it came from.", s.local));
  if (s.tags) lines.push(tr("Tags: {0}, of which {1} are new to you.", s.tags, s.new_tags));
  if (s.adult) lines.push(tr("Marked for adults (18+), as BB's Library Manager marks them: {0}.", s.adult) +   // (unless you said one isn't)
    (featureOn("adult") ? "" : " " + tr("They're hidden while Products for adults is turned off.")));
  if (s.before) lines.push(tr("Brought in before, and left as they are: {0}.", s.before));
  if (s.left_out) lines.push(tr("Left out, with no files and not in your library: {0} ({1}).", s.left_out, s.left_out_names.join(", ")));
  if (s.pending) lines.push(tr("Left out, still downloading in BB's Library Manager: {0} ({1}).", s.pending, s.pending_names.join(", ")));
  if (s.refused) lines.push(tr("Can't be brought in: {0} ({1}).", s.refused, s.refused_names.join("; ")));
  if (s.unreadable) lines.push(tr("Left out, with a meta.json that can't be read: {0}.", s.unreadable));
  return lines.join("\n\n");
}
// Settings' Bring in from BB's Library Manager...: choose its root folder, see what it would do, then bring it in.
async function bblmBringIn(path = "") {
  path = await askFolder("BB's Library Manager's root folder", "The folder that holds a folder for each product, each with its own meta.json. BB's Library Manager's Settings show where it is. Hoard only reads it.", path);
  if (!path) return;
  const r = await apiPost("/api/bblm/preview", { path });
  if (!r.ok) { toast(tr(r.data.error || "That folder couldn't be read.")); return bblmBringIn(path); }
  const s = r.data;
  if (!s.matched && !s.local && !s.in_local) {
    await ask(tr("Nothing new to bring in from BB's Library Manager.") + "\n\n" + bblmSummary(s), "OK", false, "");
    return;
  }
  if (!await ask(bblmSummary(s) + "\n\n" + tr("Nothing in its folder is changed."), "Bring in")) return;
  // (what it makes Local products of needs Local on: asked once you've said to bring it in, so saying no to that leaves
  // Local as it was)
  if (s.local && !await featureNeeded("local")) return;
  const go = await apiPost("/api/bblm/bring-in", { path, confirm: true });
  if (!go.ok) { toast(go.data.error || "It didn't start."); return; }
  toast(go.data.queued ? "Hoard will bring in your library from BB's Library Manager once what's running is done. You can follow it in Tasks."
                       : "Bringing in your library from BB's Library Manager. You can follow it in Tasks.");
}
document.addEventListener("click", e => { if (e.target.closest("[data-bblm]")) bblmBringIn(); });

/* ---------- Projects (hoard/vpm): your Unity projects, shared with ALCOM and the VRChat Creator Companion (one list in
   all three), with their VPM packages, and your library in them: a new project made from a template with the packages
   and the products you choose (or a preset of them), and products put into a project later. What Hoard for Unity
   reports about a project (what it uses, its credits) shows with it. Changes are shown before they're made, and made
   as a task, so they show in Tasks and Stop stops them. */
const PJ = { view: "list", data: null, project: null, find: "", form: null, assets: null, busy: false, watching: false,
  reports: [], report: null, hiddenLeftOut: false,
  filesOpen: new Set(),  // From your library: the products whose packages you opened, kept open as Projects is drawn again
  sub: "packages",       // a project's tab: packages, add (Add packages), library (From your library) or report
  pick: new Map(),       // Add packages: the ones ticked, each with the version chosen ("" for the newest)
  pkgs: null, pkFind: "", vers: {},   // the packages there are to add (for one Unity), and each one's versions
  repoShut: new Set(),   // Add packages' repositories you folded away
  job: {},               // what Projects' own lane is doing (it runs beside the rest of Hoard's tasks)
  folder: null, tag: "",   // issue #190: the list's folder shown (null: all of them, "": those in none) and tag
  selected: null,          // issue #246: the project whose details are open beside the list (its path)
  about: null, aboutError: false,   // its size on disk, packages and backups, as /api/vpm/about read them
  updates: null };         // issue #253: each project's packages with newer versions, by path (/api/vpm/updates)
const PJ_KINDS = { 0: "Unknown", 1: "Legacy SDK2", 2: "Legacy Worlds", 3: "Legacy Avatars", 4: "UPM Worlds", 5: "UPM Avatars",
  6: "UPM Starter", 7: "Worlds", 8: "Avatars", 9: "VPM Starter" };
const PJ_WHY = { requested: "Removed", legacy: "Replaced by a newer package", unused: "Nothing uses it any more" };
const PROJECT_STATUS = { yes: "In the project", partly: "Partly in the project", imported: "Imported, but not found now" };
const CREDIT_STYLES = { List: "List", Markdown: "Markdown", ByCreator: "By creator" };
// A project's kind, in words.
const pjKind = n => tr(PJ_KINDS[n] || "Unknown");
// issue #198: Projects in the Library's colours: each kind of project a colour of its own (avatars, worlds, others),
// shown down its row's side and on its chip, with its Unity beside it
const pjHue = n => [3, 5, 8].includes(n) ? "avatars" : [2, 4, 7].includes(n) ? "worlds" : "other";
// A project's chips: its kind, in its colour, and its Unity version.
const pjChips = p => `<span class="pj-chip k-${pjHue(p.type)}">${esc(pjKind(p.type))}</span>` +
  (p.unity ? ` <span class="pj-chip unity" translate="no">Unity ${esc(p.unity)}</span>` : "");
// A project's path, for a request's address.
const pjQ = path => `?path=${encodeURIComponent(path)}`;
// The project opened last (issue #294): the one with the latest time opened, from Hoard, the Creator Companion or ALCOM.
const pjLastOpened = () => (PJ.data && PJ.data.projects || []).reduce((a, p) => p.opened && (!a || p.opened > a.opened) ? p : a, null);
// Its mark: "Last opened", beside its name.
const pjLastMark = p => p === pjLastOpened() ? `<span class="pj-last">${esc(tr("Last opened"))}</span>` : "";
// A project's name, by its path (the list's, or the project open).
const pjNamed = path => ((PJ.data && PJ.data.projects || []).find(x => x.path === path) || PJ.project || {}).name || "";
function openProjects(open) {   // Projects takes the whole window below the bar, until it's closed
  const w = $("#projectsWin"), show = (open ?? w.hidden) && featureOn("projects");   // (turned off in Settings: #422)
  w.hidden = !show;
  $("#projectsTab").setAttribute("aria-expanded", String(show));
  markBar();
  if (show) { loadProjects(); pjWatch(); }
}
let pjSplashing = null;
// Read Projects' list (showing the logo the first time), then draw the view asked for.
async function loadProjects(view) {
  if (view) PJ.view = view;
  const body = $("#projectsBody"), logo = $("#pjSplash");
  // the logo over Projects the first time it's opened on this page, until it's read them (as the page shows it while
  // it reads your library); then it's gone
  if (logo && !pjSplashing) pjSplashing = splash(logo, "hoard-projects-opened", "projects");
  try {
    // the shared list, and what Hoard for Unity reported (projects opened in Unity with Hoard, listed or not)
    const [r, rep] = await Promise.all([api("/api/vpm", { cache: "no-store" }), api("/api/projects", { cache: "no-store" })]);
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || String(r.status));
    PJ.data = data;
    const reported = rep.ok ? await rep.json() : {};
    PJ.reports = reported.projects || [];
    PJ.hiddenLeftOut = !!reported.hidden_left_out;
    if (PJ.view === "report") PJ.report = PJ.reports.find(x => x.id === (PJ.report || {}).id) || null;
    if (PJ.view === "report" && !PJ.report) PJ.view = "list";
    if (PJ.view === "project" && PJ.project) return openProject(PJ.project.path);
    if (PJ.view === "new" && !PJ.form) PJ.view = "list";
    if (PJ.view === "backups") await pjLoadBackups();
    drawProjects();
    pjLoadUpdates();   // (issue #253: read after the list, which shows at once)
    if (PJ.selected && PJ.view === "list") pjLoadAbout(PJ.selected);   // (its details: what a task may have changed)
  } catch (e) { body.innerHTML = `<p class="none">${esc(tr("Projects couldn't be read just now."))} ${esc(e.message || "")}</p>`; }
  finally { if (pjSplashing) pjSplashing(); }
}
let pjDrawn = "";
// Whether a control is a checkbox (its change is saved at once, not as it's typed).
const pjTicks = el => el.type === "checkbox";
// Draw Projects' view as it is now: the list, a project, a new one, repositories, settings, a report, backups or the
// log.
function drawProjects() {
  addressNow();   // (a project open, or the list: a place)
  const body = $("#projectsBody");
  const views = { list: pjList, project: pjProject, new: pjNew, repos: pjRepos, settings: pjSettings, report: pjReportView, backups: pjBackups,
                  addnew: pjAddNew, logs: pjLogs };
  // what you've typed or ticked in Repositories or Unity and folders and not saved yet stays when it's drawn again
  // (as it is when a task ends, or a save is refused)
  const typed = pjDrawn === PJ.view && (PJ.view === "repos" || PJ.view === "settings")
    ? [...body.querySelectorAll("input[id], textarea[id]")].filter(el => pjTicks(el) ? el.checked !== el.defaultChecked : el.value !== el.defaultValue)
      .map(el => [el.id, pjTicks(el) ? el.checked : el.value]) : [];
  // a tag being typed in a project's details, too: the list is drawn again as updates and details come in (and the box
  // keeps where you are while it's still empty: what's typed just then went nowhere, and Enter added nothing)
  const tagBox = $("#pjTagInput"), tagFocused = !!tagBox && document.activeElement === tagBox;
  const picFocused = !!(document.activeElement && document.activeElement.matches("#projectsBody .pj-d-art"));   // (its picture: there again)
  const tagTyped = tagBox && (tagBox.value || tagFocused) ? [tagBox.value, tagFocused] : null;
  PJ.folderTiles = []; PJ.side = null; PJ.picture = null;
  body.innerHTML = (views[PJ.view] || pjList)();
  HoardUI.projects.folders(body, PJ.folderTiles, tr);   // (the folders' tiles in their places, before Find looks at them)
  HoardUI.projects.sidebar(body, PJ.side, tr);   // (and their sidebar: issue #437)
  HoardUI.projects.picture(body, PJ.picture, tr);   // (and a project's picture in its details)
  pjDrawn = PJ.view;
  for (const [id, v] of typed) {
    const el = document.getElementById(id);
    if (el) pjTicks(el) ? (el.checked = v) : (el.value = v);
  }
  const tagAgain = tagTyped && $("#pjTagInput");
  if (tagAgain) { tagAgain.value = tagTyped[0]; if (tagTyped[1]) tagAgain.focus(); }
  if (picFocused) { const pic = body.querySelector(".pj-d-art"); if (pic) pic.focus({ preventScroll: true }); }
  if (PJ.view === "new") pjFillNew();
  if (PJ.view === "logs") pjLogWire();
  const find = $("#pjFind");
  if (find) { find.value = PJ.find; find.addEventListener("input", () => { PJ.find = find.value; pjFilter(); }); pjFilter(); }
  const pkFind = $("#pjPkFind");
  if (pkFind) { pkFind.addEventListener("input", () => { PJ.pkFind = pkFind.value; pjPkFilter(); }); pjPkFilter(); }
}
// Projects' views, as tabs along its top; a project, a new one, and Add packages open below them, with a way back
const PJ_TABS = [["list", "Projects"], ["repos", "Repositories"], ["backups", "Backups"], ["settings", "Unity and folders"], ["logs", "Logs"]];
// Projects' tabs, the one shown marked.
const pjTabs = () => `<nav class="pj-tabs" aria-label="${esc(tr("Projects"))}">${PJ_TABS.map(([v, label]) =>
  `<button class="pj-tab t-${v}" data-pj="${v === "list" ? "back" : v}"${PJ.view === v ? ' aria-current="page"' : ""}><span class="dot" aria-hidden="true"></span>${esc(tr(label))}</button>`).join("")}</nav>`;
// What Projects' own lane is doing now, above every view: its task, with Stop (what it was changing is put back)
function pjShowJob() {
  const box = $("#pjJob"), j = PJ.job || {};
  if (!box) return;
  const waiting = (j.queue || []).length;
  box.hidden = !j.running && !waiting;
  box.innerHTML = box.hidden ? "" : (j.running ? `<span class="spin" aria-hidden="true"></span><span class="pj-job-msg">${esc(j.message || j.job_label || "")}</span>` +
      `<button class="ghost sm" data-pj="stopjob">${esc(tr("Stop"))}</button>` : "") +
    (waiting ? `<span class="muted">${esc(tr("{0} more waiting", waiting))}</span>` : "");
}
// The link back to all projects.
const pjBack = () => `<button class="linkish pj-back" data-pj="back">${esc(tr("‹ All projects"))}</button>`;
// Projects' list: favourites first, each with its kind, Unity, folder and tags, found by what's typed.
function pjList() {
  const d = PJ.data, list = d.projects || [], tiles = UI.pj_layout === "tiles";
  const top = pjTabs() + `<div class="pj-top"><input type="search" id="pjFind" placeholder="${esc(tr("Find a project"))}" aria-label="${esc(tr("Find a project"))}">` +
    `<button class="primary sm" data-pj="new">${esc(tr("New project"))}</button>` +
    `<button class="ghost sm" data-pj="add" title="${esc(tr("A project you have, or a folder of them to add at once"))}">${esc(tr("Add a project..."))}</button>` +
    `<button class="ghost sm" data-pj="gitclone">${esc(tr("Get from a Git address..."))}</button>` +   // (issue #299)
    `<span class="pj-layout" role="radiogroup" aria-label="${esc(tr("Show projects as"))}">` +
    [["list", "List"], ["tiles", "Tiles"]].map(([v, label]) => `<button class="ghost sm" role="radio" data-pj="layout" data-v="${v}" ` +
      `aria-checked="${(v === "tiles") === tiles}">${esc(tr(label))}</button>`).join("") + `</span></div>`;
  const bk = d.backups || {}, room = bk.room || {};
  const note = (room.low && bk.old_count ? `<p class="pj-warn pj-low">${esc(tr(bk.old_count === 1
      ? "The drive your project backups are on has {0} left, and {1} old backup takes {2}." : "The drive your project backups are on has {0} left, and {1} old backups take {2}.",
      sizeText(room.free), bk.old_count, sizeText(bk.old_size)))} <button class="linkish" data-pj="backups">${esc(tr("Delete or move them"))}</button></p>` : "");
  const others = pjUnlisted();
  if (!list.length) return top + note + `<p class="none">${esc(tr("No projects yet. Make one with New project, or add one you have."))}</p>` + others;
  const shown = pjOrganised(list), fav = shown.filter(p => p.favorite), rest = shown.filter(p => !p.favorite);
  const ordered = [...fav, ...rest];
  if (PJ.selected && !list.some(p => p.path === PJ.selected)) PJ.selected = null;   // (taken off the list since)
  // What Find a project looks at: its name, path, folder and tags.
  const hay = p => esc(norm([p.name, p.path, p.folder || "", ...(p.tags || [])].join(" ")));
  let body;
  if (tiles) {   // issue #250: each project a tile, and (all of them shown) each folder one tile of its own
    const grouped = PJ.folder == null && !PJ.tag;
    const folders = grouped ? pjFolders(list) : [];
    const loose = grouped ? ordered.filter(p => !p.folder) : ordered;
    // a folder's tile is Svelte's (ui/FolderTile.svelte, issue #424): a place for it here, filled once it's drawn
    PJ.folderTiles = folders.map(([f, n], i) => {
      const inside = list.filter(p => p.folder === f);
      return { name: f, index: i, count: n, hay: norm([f, ...inside.map(p => p.name)].join(" ")),
               projects: inside.slice(0, 3).map(p => ({ initials: initials(p.name), hue: pjHue(p.type), src: pjPictureUrl(p) })),
               updates: inside.reduce((t, p) => t + pjUpdateCount(p), 0) };
    });
    body = `<div class="pj-tiles">` + folders.map((f, i) => `<span data-folder-slot="${i}" hidden></span>`).join("") + loose.map(p => `<button class="pj-tile k-${pjHue(p.type)}${p.exists ? "" : " gone"}${PJ.selected === p.path ? " on" : ""}${pjLastMark(p) ? " last" : ""}" ` +
        `data-pj="details" data-path="${esc(p.path)}" data-hay="${hay(p)}" aria-pressed="${PJ.selected === p.path}" draggable="true">` +
        `<span class="pj-tile-art${pjPictureUrl(p) ? " has-pic" : ""}">${p.favorite ? `<i class="pj-fav" aria-label="${esc(tr("Favourite"))}">★</i>` : ""}<b translate="no">${esc(initials(p.name))}</b>` +
          (pjPictureUrl(p) ? `<img class="pj-pic" src="${esc(pjPictureUrl(p))}" data-pic="${esc(p.picture)}" alt="" loading="lazy" decoding="async" draggable="false">` : "") + `</span>` +
        `<span class="nm-t" translate="no">${esc(p.name)}</span>${pjLastMark(p)}<span class="cr">${p.exists ? pjChips(p) : esc(tr("The folder isn't there"))}</span>` +
        pjUpdateMarks(p) + `</button>`).join("") + `</div>`;
  } else {   // issue #246: a row says what you need at a glance; choosing it opens its details
    body = `<ul class="pj-list">${ordered.map(p => `<li class="pj-row k-${pjHue(p.type)}${p.exists ? "" : " gone"}${PJ.selected === p.path ? " on" : ""}${pjLastMark(p) ? " last" : ""}" ` +
      `data-path="${esc(p.path)}" data-hay="${hay(p)}" draggable="true">` +
      `<button class="pj-star" data-pj="star" aria-pressed="${p.favorite}" title="${esc(tr("Favourite"))}" aria-label="${esc(tr("Favourite"))}">★</button>` +
      `<button class="pj-open" data-pj="details" aria-pressed="${PJ.selected === p.path}">` +
      `<span class="pj-main"><span class="pj-name"><b translate="no">${esc(p.name)}</b>${pjLastMark(p)}</span><span class="meta" translate="no">${esc(p.path)}</span></span>` +
      `<span class="pj-what">${p.folder && PJ.folder == null ? `<span class="pj-in">${FOLDER_ICON}<span translate="no">${esc(p.folder)}</span></span> · ` : ""}` +
        `${p.exists ? `${pjChips(p)}${p.opened ? ` · ${esc(tr("opened {0}", ago(new Date(p.opened).toISOString())))}` : ""}` : esc(tr("The folder isn't there"))}</span>` +
      pjUpdateMarks(p) + `</button></li>`).join("")}</ul>`;
  }
  const chosen = PJ.selected && list.find(p => p.path === PJ.selected), side = pjFolderBar(list);
  // (the folders in a sidebar at the list's left, issue #437)
  return top + note + `<div class="pj-area${side ? " with-side" : ""}">${side}<div class="pj-pane">` +
    (shown.length ? "" : `<p class="none">${esc(tr("No projects here."))}</p>`) +
    `<div class="pj-split${chosen ? " with-detail" : ""}"><div class="pj-items">${body}</div>${chosen ? pjDetail(chosen) : ""}</div></div></div>` + others;
}
/* Issue #253: what's new for a project, two ways apart: its VPM packages with newer versions (Projects reads them for
   the list: /api/vpm/updates), and products from your library in it with updates (Hoard for Unity's report of it) */
// The report Hoard for Unity made of a listed project, if there is one.
const pjReportOf = p => PJ.reports.find(r => r.path && pjSame(r.path, p.path)) || null;
// How many of the project's packages have newer versions, and how many of its products have updates.
const pjUpdates = p => ({ packages: ((PJ.updates || {})[p.path] || {}).packages || 0,
                          products: ((pjReportOf(p) || {}).assets || []).filter(a => a.update).length });
// Both, added up (a folder tile says there are some inside).
const pjUpdateCount = p => { const u = pjUpdates(p); return u.packages + u.products; };
// A project's update marks: packages, and products, each its own way.
function pjUpdateMarks(p) {
  const u = pjUpdates(p);
  return (u.packages || u.products ? `<span class="pj-ups">` : "") +
    (u.packages ? `<span class="pj-up pkg" title="${esc(tr(u.packages === 1 ? "1 package has a newer version" : "{0} packages have newer versions", u.packages))}">` +
      `${esc(tr(u.packages === 1 ? "1 package update" : "{0} package updates", u.packages))}</span>` : "") +
    (u.products ? `<span class="pj-up prod" title="${esc(tr(u.products === 1 ? "1 product in it has an update" : "{0} products in it have updates", u.products))}">` +
      `${esc(tr(u.products === 1 ? "1 product updated" : "{0} products updated", u.products))}</span>` : "") +
    (u.packages || u.products ? `</span>` : "");
}
/* A project's details (issue #246), beside the list as a product's are beside the Library: its picture (its letters,
   in its kind's colour), what it is and where, what's new, what to do, its folder and tags (changed right there), and
   what /api/vpm/about reads once it's open: its size on disk, its packages, what Hoard put in it, and its backups */
function pjDetail(p) {
  const u = pjUpdates(p), rep = pjReportOf(p), folders = pjFolders(PJ.data.projects || []).map(([f]) => f);
  PJ.picture = { name: p.name, initials: initials(p.name), favorite: !!p.favorite, src: pjPictureUrl(p),
                 pick: file => pjPicture(p.path, file), say: toast };
  return `<aside class="pj-detail k-${pjHue(p.type)}" data-path="${esc(p.path)}"${rep ? ` data-report="${esc(rep.id)}"` : ""} aria-label="${esc(p.name)}">` +
    `<button class="win-x" data-pj="undetail" aria-label="${esc(tr("Close details"))}">×</button>` +
    `<div data-pj-picture hidden></div>` +   // (its picture: ui/ProjectPicture.svelte, put in its place by drawProjects)
    `<h2 class="pj-d-name" translate="no">${esc(p.name)}</h2>${pjLastMark(p)}<p class="pj-d-path" translate="no">${esc(p.path)}</p>` +
    `<p class="pj-d-kind">${p.exists ? pjChips(p) : esc(tr("The folder isn't there"))}</p>` +
    pjFacts(p) +
    (u.packages ? `<p class="pj-d-new"><button class="linkish pj-up-go" data-pj="manage">${esc(tr(u.packages === 1 ? "1 package has a newer version" : "{0} packages have newer versions", u.packages))}</button></p>` : "") +
    (u.products ? `<p class="pj-d-new"><button class="linkish pj-up-go" data-pj="report">${esc(tr(u.products === 1 ? "1 product in it has an update" : "{0} products in it have updates", u.products))}</button></p>` : "") +
    `<div class="actions">${p.exists ? `<button class="primary" data-pj="unity">${esc(tr("Open in Unity"))}</button>` +
      `<button class="ghost" data-pj="manage">${esc(tr("Manage"))}</button>` +
      `<button class="ghost" data-pj="folder">${esc(tr("Show in folder"))}</button>` : ""}</div>` +
    `<h3>${esc(tr("Organise"))}</h3><div class="marks">` +
      `<button class="ghost sm" data-pj="star" aria-pressed="${p.favorite}">${esc(tr(p.favorite ? "Favourite" : "Make it a favourite"))}</button>` +
      (p.exists ? `<button class="ghost sm" data-pj="backup">${esc(tr("Back up..."))}</button>` +
        `<button class="ghost sm" data-pj="rename">${esc(tr("Rename..."))}</button>` : "") +
      `<button class="ghost sm" data-pj="forget">${esc(tr("Take off the list"))}</button></div>` +
    `<h3><label for="pjDFolder">${esc(tr("Folder"))}</label></h3>` +
    `<select id="pjDFolder" class="pj-d-folder"><option value="">${esc(tr("Not in a folder"))}</option>` +
      folders.map(f => `<option value="${esc(f)}"${f === p.folder ? " selected" : ""} translate="no">${esc(f)}</option>`).join("") +
      `<option value="+" data-new>${esc(tr("New folder..."))}</option></select>` +
    `<h3>${esc(tr("Tags"))}</h3><div class="chips">${(p.tags || []).map(t => `<span class="tagpill">` +
      `<button class="chip" data-pj="tagpick" data-tag="${esc(t)}" aria-pressed="${PJ.tag === t}" translate="no">${esc(t)}</button>` +
      `<button class="untag" data-pj="untag" data-tag="${esc(t)}" aria-label="${esc(tr("Remove the tag {0}", t))}">×</button></span>`).join("") ||
      `<span class="none">${esc(tr("No tags yet"))}</span>`}</div>` +
    `<div class="tagadd"><input id="pjTagInput" maxlength="40" placeholder="${esc(tr("Add a tag"))}" aria-label="${esc(tr("Add a tag"))}">` +
      `<button class="ghost sm" data-pj="tagadd">${esc(tr("Add"))}</button></div>` +
    `<div class="pj-d-about">${pjAboutHTML(p)}</div></aside>`;
}
// The pictures that couldn't be shown this time, so they aren't asked for again at each drawing.
const PJ_NO_PICTURE = new Set();
// The address of the picture you chose for a project's tile (hoard/vpm/listing.py keeps it), or "" for none (or one
// in PJ_NO_PICTURE).
const pjPictureUrl = p => p.picture && !PJ_NO_PICTURE.has(p.picture) ? keyed("/projectpic/" + encodeURIComponent(p.picture)) : "";
// Keep a picture (a file chosen, dropped or pasted: made smaller first) for a project's tile, or take it off (null):
// in its turn with Projects' other changes (one at a time, as a rename's is), and the list drawn again.
async function pjPicture(path, file) {
  const image = file ? await pictureData(file) : null;
  if (file && !image) return;
  await new Promise(done => pjWhenFree(async () => {
    PJ.busy = true;
    try {
      const r = await apiPost("/api/vpm/picture", { path, image });
      if (!r.ok) { toast(r.data.error || tr("That picture couldn't be kept.")); return; }
      toast(tr(image ? "Its tile shows that picture now." : "Took the picture off."));
      await loadProjects();
    } finally { PJ.busy = false; done(); }
  }));
}
// What a project's details say at a glance: its size on disk, when it was opened and made, its packages and backups.
function pjFacts(p) {
  const a = PJ.about && PJ.about.path === p.path ? PJ.about : null, reading = tr("Reading...");
  const size = !a ? reading : a.size.complete ? sizeText(a.size.total) : tr("over {0}", sizeText(a.size.total));
  return `<dl class="pj-facts">` + [["Size on disk", size],
    ["Opened", p.opened ? ago(new Date(p.opened).toISOString()) : "—"], ["Made", p.created ? shortDay(new Date(p.created).toISOString()) : "—"],
    ["Packages", a ? String(a.packages.length + a.own_packages) : reading], ["Backups", a ? String(a.backups.count) : reading],
    ["Source control", a ? pjGitWords(a.git) : reading]]
    .map(([k, v]) => `<div><dt>${esc(tr(k))}</dt><dd>${esc(v)}</dd></div>`).join("") + `</dl>`;
}
// A project's source control, in a few words (issue #296): not set up, Git missing, or its branch and changes.
function pjGitWords(g) {
  if (!g || g.state === "none") return tr("Not set up");
  if (g.state === "missing") return tr("Git isn't installed");
  if (g.state === "old" || g.state === "error") return tr("Git can't read it");
  if (g.state === "untrusted") return tr("Its Git settings need a look");
  const sync = g.ahead || g.behind ? ` · ${tr("{0} ahead, {1} behind", g.ahead, g.behind)}` : "";
  return `${g.branch || tr("(no branch)")} · ${g.state === "conflicts" ? tr("Conflicts") : g.changes ? tr(g.changes === 1 ? "1 change" : "{0} changes", g.changes) : tr("No changes")}${sync}`;
}
// The rest of a project's details, once they're read: what takes its room, its packages, what Hoard put in it from your
// library (and what Hoard for Unity found there), and its backups.
function pjAboutHTML(p) {
  const a = PJ.about && PJ.about.path === p.path ? PJ.about : null;
  if (!p.exists) return "";
  if (!a) return `<p class="muted">${esc(tr(PJ.aboutError ? "Its size and packages couldn't be read just now." : "Reading its size and packages..."))}</p>`;
  const s = a.size, most = Math.max(1, s.assets, s.packages, s.cache, s.other);
  const parts = [["Assets", s.assets], ["Packages", s.packages], ["Unity's cache", s.cache], ["Everything else", s.other]];
  const newer = a.packages.filter(x => x.latest), shown = [...newer, ...a.packages.filter(x => !x.latest)].slice(0, 12);
  const rep = pjReportOf(p), updated = ((rep || {}).assets || []).filter(x => x.update);
  const put = [...new Map(a.preloaded.filter(x => x.name).map(x => [x.tag_key || x.name, x])).values()].reverse();
  const b = a.backups;
  return `<h3>${esc(tr("Size on disk"))}</h3><ul class="pj-sizes">` + parts.map(([k, n]) =>
      `<li><span>${esc(tr(k))}</span><b>${esc(sizeText(n))}</b><i style="--w:${(100 * n / most).toFixed(1)}%" aria-hidden="true"></i></li>`).join("") + `</ul>` +
    `<p class="sub">${esc(tr("Unity's cache (Library and Temp) is rebuilt when the project is opened, so it isn't backed up."))}</p>` +
    `<h3>${esc(tr("Packages"))}</h3>` + (shown.length ? `<ul class="pj-d-list">` + shown.map(x => `<li><span translate="no">${esc(x.label || x.name)}</span>` +
      `<span class="v" translate="no">${esc(x.version)}${x.latest ? ` <b class="pj-up pkg">→ ${esc(x.latest)}</b>` : ""}</span></li>`).join("") + `</ul>` +
      (a.packages.length > shown.length ? `<p class="sub"><button class="linkish" data-pj="manage">${esc(tr("All {0} in Manage", a.packages.length))}</button></p>` : "")
      : `<p class="none">${esc(tr("No packages from repositories"))}</p>`) +
    (a.own_packages ? `<p class="sub">${esc(tr(a.own_packages === 1 ? "and 1 package of its own" : "and {0} packages of its own", a.own_packages))}</p>` : "") +
    `<h3>${esc(tr("From your library"))}</h3>` + (put.length ? `<ul class="pj-d-list">` + put.slice(0, 10).map(x => `<li><span translate="no">${esc(x.name)}</span>` +
      `<span class="v">${esc(shortDay(x.when))}</span></li>`).join("") + `</ul>` : `<p class="none">${esc(tr("Nothing put in by Hoard yet"))}</p>`) +
    (put.length > 10 ? `<p class="sub">${esc(tr("and {0} more", put.length - 10))}</p>` : "") +
    (rep ? `<p class="sub"><button class="linkish" data-pj="report">${esc(tr(updated.length ? "What Hoard for Unity found in it, with updates" : "What Hoard for Unity found in it"))}</button></p>` : "") +
    `<h3>${esc(tr("Backups"))}</h3><p>${esc(b.count ? tr(b.count === 1 ? "1 backup, {1}, made {2}" : "{0} backups, {1}, the newest made {2}", b.count, sizeText(b.size), shortDay(b.newest))
      : tr("No backups yet"))}${b.moved ? ` ${esc(tr(b.moved === 1 ? "(and 1 moved to another drive)" : "(and {0} moved to another drive)", b.moved))}` : ""}</p>` +
    `<div class="marks"><button class="ghost sm" data-pj="backup">${esc(tr("Back up..."))}</button>` +
      `<button class="ghost sm" data-pj="backups">${esc(tr("See backups"))}</button></div>`;
}
// Read a project's size, packages and backups for its details, then show them (if it's still the one open).
async function pjLoadAbout(path) {
  PJ.aboutError = false;
  const r = await api("/api/vpm/about" + pjQ(path), { cache: "no-store" }).catch(() => null);
  const data = r && r.ok ? await r.json().catch(() => null) : null;
  if (PJ.selected !== path) return;
  if (data) PJ.about = data; else PJ.aboutError = true;
  const panel = $("#projectsBody .pj-detail"), p = (PJ.data.projects || []).find(x => x.path === path);
  if (!panel || !p || panel.dataset.path !== path) return;
  panel.querySelector(".pj-facts").outerHTML = pjFacts(p);
  panel.querySelector(".pj-d-about").innerHTML = pjAboutHTML(p);
}
// Run something once Projects isn't busy with a change: what's asked meanwhile isn't lost, however long that takes (a
// slow drive, a big project); after 10 seconds it says it's waiting.
async function pjWhenFree(run) {
  for (let n = 0; PJ.busy; n++) {
    if (n === 200) toast(tr("Projects is still saving a change. What you asked for will happen once it's done."));
    await new Promise(ok => setTimeout(ok, 50));
  }
  run();
}
// A project's folder or tags, changed in its details: saved, and the list drawn again.
async function pjOrganizeSome(path, change) {   // (true once it's saved and the list read again)
  const r = await apiPost("/api/vpm/organize", { path, ...change });
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return false; }
  if (r.data.folder && PJ.folder != null && PJ.folder !== r.data.folder) PJ.folder = r.data.folder;   // (shown where it went)
  await loadProjects();
  return true;
}
// Read each project's packages with newer versions, once the list is shown (then draw it again with them).
async function pjLoadUpdates() {
  const r = await api("/api/vpm/updates", { cache: "no-store" }).catch(() => null);
  if (!r || !r.ok) return;
  PJ.updates = (await r.json()).projects || {};
  if (PJ.view === "list" && !$("#projectsWin").hidden) drawProjects();
}
// Issue #190: Hoard's own folders and tags for the projects on the list (the Creator Companion and ALCOM have only a
// favourite): one folder shown at a time, or all of them, and a tag on a project shows those that have it
function pjFolders(list) {   // [[folder, how many projects]], by name
  const n = new Map();
  for (const p of list) if (p.folder) n.set(p.folder, (n.get(p.folder) || 0) + 1);
  return [...n].sort((a, b) => a[0].localeCompare(b[0]));
}
// The projects in the folder and with the tag chosen.
const pjOrganised = list => list.filter(p => (PJ.folder == null || (p.folder || "") === PJ.folder) && (!PJ.tag || (p.tags || []).includes(PJ.tag)));
// The folders to choose from, with how many projects each has: a place for their sidebar, which is Svelte's
// (ui/ProjectFolders.svelte, issue #437), filled once the list is drawn (PJ.side: what it shows).
function pjFolderBar(list) {
  const folders = pjFolders(list), loose = list.filter(p => !p.folder).length;
  if (PJ.folder && !folders.some(([f]) => f === PJ.folder)) PJ.folder = null;   // (its last project was moved out)
  if (PJ.folder === "" && (!loose || !folders.length)) PJ.folder = null;
  if (PJ.tag && !list.some(p => (p.tags || []).includes(PJ.tag))) PJ.tag = "";
  if (!folders.length && !PJ.tag) return "";
  PJ.side = { folders: folders.map(([name, count], index) => ({ name, count, index })), all: list.length, loose,
              current: PJ.folder == null ? null : PJ.folder, tag: PJ.tag || "" };
  return `<div data-pj-side hidden></div>`;
}
// Issue #437: a folder renamed (each of its projects moved to the new name), or its projects taken out of it (so it
// goes), from a right-click on it in the sidebar or on its tile.
async function pjFolderChange(name, to) {
  const inside = (PJ.data.projects || []).filter(p => p.folder === name);
  for (const p of inside) {
    const r = await apiPost("/api/vpm/organize", { path: p.path, folder: to });
    if (!r.ok) { toast(r.data.error || tr("That can't be done.")); break; }
  }
  if (PJ.folder === name) PJ.folder = to || null;
  return loadProjects();
}
// A folder of projects renamed, as you name it (Rename folder... on a right-click: issue #437).
async function pjRenameFolder(name) {
  const to = (await askName("Rename the folder", name, { max: 60 })).trim();
  if (to && to !== name) await pjFolderChange(name, to);
}
// Projects Hoard for Unity reported (opened in Unity with Hoard's window) that aren't on the list: what's in them,
// and their credits, with a button to list them
const pjSame = (a, b) => String(a).replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase() === String(b).replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase();
// Hoard for Unity's reports from projects that aren't in the list, to add.
function pjUnlisted() {
  const listedPaths = (PJ.data.projects || []).map(p => p.path);
  const rest = PJ.reports.filter(r => !listedPaths.some(p => pjSame(p, r.path)));
  if (!rest.length) return "";
  return `<h4>${esc(tr("Opened in Unity with Hoard, not on the list"))}</h4>` +
    (PJ.hiddenLeftOut ? `<p class="hint">${esc(tr("Hidden items are left out while your hidden library is locked."))}</p>` : "") +
    `<ul class="pj-list">${rest.map(r => {
      const used = r.assets.length, updates = r.assets.filter(a => a.update).length;
      return `<li class="pj-row" data-report="${esc(r.id)}" data-path="${esc(r.path)}" data-hay="${esc(norm(r.name + " " + r.path))}">` +
        `<span class="pj-main"><b translate="no">${esc(r.name)}</b><span class="meta" translate="no">${esc(r.path)}</span></span>` +
        `<span class="pj-what">${esc(tr(used === 1 ? "{0} asset from Hoard" : "{0} assets from Hoard", used))}` +
        `${updates ? ` · ${esc(tr(updates === 1 ? "{0} with an update" : "{0} with updates", updates))}` : ""}` +
        `${r.updated ? ` · ${esc(tr("opened {0}", ago(r.updated)))}` : ""}</span>` +
        `<span class="pj-acts"><button class="ghost sm" data-pj="list">${esc(tr("Add to the list"))}</button>` +
        `<button class="ghost sm" data-pj="report">${esc(tr("Credits"))}</button>` +
        `<button class="ghost sm" data-pj="forgetreport">${esc(tr("Forget"))}</button></span></li>`;
    }).join("")}</ul>`;
}
// A report from a project that isn't in the list.
function pjReportView() {
  const r = PJ.report;
  return pjBack() + `<h3 class="pj-h" translate="no">${esc(r.name)}</h3><p class="meta" translate="no">${esc(r.path)}</p>` +
    `<div class="row"><button class="ghost sm" data-pj="list" data-path="${esc(r.path)}">${esc(tr("Add to the list"))}</button></div>` + pjReport(r);
}
// The report showing: a project's, or one from outside the list.
const pjShownReport = () => PJ.view === "report" ? PJ.report : (PJ.project || {}).report;
// Show only the projects whose details have every word typed.
function pjFilter() {
  const words = norm(PJ.find).split(/\s+/).filter(Boolean);
  for (const li of document.querySelectorAll(".pj-row[data-hay], .pj-tile[data-hay]")) li.hidden = !words.every(w => li.dataset.hay.includes(w));
}
// Read one project and show it.
async function openProject(path) {
  const r = await api(`/api/vpm/project${pjQ(path)}`, { cache: "no-store" });
  const data = await r.json();
  if (!r.ok) { toast(data.error || tr("That project couldn't be read.")); PJ.view = "list"; drawProjects(); return; }
  PJ.project = data; PJ.view = "project";
  drawProjects();
}
// One project: open it in Unity, its packages (to update, add or remove), its report, and backing it up.
document.addEventListener("change", async e => {
  if (!e.target.matches("#pjAutoUpdate") || !PJ.project) return;
  const project = PJ.project, mode = e.target.value;
  e.target.disabled = true;
  try {
    const r = await apiPost("/api/vpm/auto-update", {path: project.path, mode});
    if (!r.ok) { toast(r.data.error); e.target.value = project.auto_update || "off"; }
    else project.auto_update = r.data.mode;
  } finally { e.target.disabled = false; }
});
// Save the chosen automatic project update mode and redraw project details.
function pjAutoUpdate(p) {
  return `<div class="pj-field pj-auto"><label for="pjAutoUpdate">${esc(tr("Keep this project up to date"))}</label><select id="pjAutoUpdate">${[["off",tr("Off")],["packages",tr("Packages only")],["assets",tr("Assets only")],["both",tr("Assets and packages")]].map(([value,label]) => `<option value="${value}"${(p.auto_update || "off") === value ? " selected" : ""}>${esc(label)}</option>`).join("")}</select></div>` +
    `<p class="hint">${esc(tr("Hoard checks every hour while it's open, and waits until Unity is closed to make changes. Your own edits are kept. Earlier imports are tracked only if they match the package exactly. Results appear in Tasks."))}</p>`;
}
// Show a project with its packages, imported assets and update preferences.
function pjProject() {
  const p = PJ.project;
  const editors = p.editors || [];
  const unity = p.editor ? `<button class="primary sm" data-pj="unity">${esc(tr("Open in Unity"))}</button>`
    : `<span class="pj-warn">${esc(tr("Unity {0} isn't installed. Install it with Unity Hub.", p.unity || "?"))}</span>` +
      (editors.length ? ` <select id="pjOther" aria-label="${esc(tr("Open in another version"))}"><option value="">${esc(tr("Open in another version…"))}</option>` +
        editors.map(e => `<option value="${esc(e.path)}" translate="no">Unity ${esc(e.version)}</option>`).join("") + `</select>` : "");
  const pk = p.packages || [], updates = pk.filter(x => x.latest).length;
  const rows = pk.map(x => `<tr data-name="${esc(x.name)}"><td><b translate="no">${esc(x.label)}</b><br><span class="muted" translate="no">${esc(x.name)}</span>` +
      (x.own ? ` <span class="pj-tag">${esc(tr("The project's own"))}</span>` : "") +
      (x.missing ? ` <span class="pj-tag warn">${esc(tr("Not installed"))}</span>` : "") + `</td>` +
    `<td class="v">${x.own || x.missing ? `<span translate="no">${esc(x.version)}</span>`
      : `<button class="ghost sm pj-ver" data-pj="versions" data-version="${esc(x.version)}" aria-label="${esc(tr("{0}, version {1}: choose another version", x.label, x.version))}">` +
        `<span translate="no">${esc(x.version)}</span> <span aria-hidden="true">▾</span></button>`}</td>` +
    `<td class="v">${x.latest ? `<button class="ghost sm" data-pj="update" data-version="${esc(x.latest)}">${esc(tr("Update to {0}", x.latest))}</button>` : ""}</td>` +
    `<td class="from" translate="no">${x.own ? "" : esc(x.repo || "")}</td>` +
    `<td class="v">${x.own ? "" : `<button class="ghost sm" data-pj="remove">${esc(tr("Remove"))}</button>`}</td></tr>`).join("");
  const head = `<thead><tr><th scope="col">${esc(tr("Package"))}</th><th scope="col" class="v">${esc(tr("Installed"))}</th>` +
    `<th scope="col" class="v">${esc(tr("Update"))}</th><th scope="col">${esc(tr("Comes from"))}</th>` +
    `<th scope="col" class="v"><span class="visually-hidden">${esc(tr("Remove"))}</span></th></tr></thead>`;
  const pre = (p.preloaded || []).slice().reverse();
  const subs = [["packages", tr("Packages")], ["add", tr("Add packages")], ["library", tr("From your library")],
                ...(p.report ? [["report", tr("What Hoard for Unity found")]] : []), ["git", tr("Source control")]];
  if (!subs.some(([k]) => k === PJ.sub)) PJ.sub = "packages";
  const part = {
    packages: () => (p.needs_repair ? `<p class="pj-warn">${esc(tr("Some packages aren't installed the way the project says."))} <button class="ghost sm" data-pj="repair">${esc(tr("Put it right"))}</button></p>` : "") +
      (updates ? `<div class="row"><button class="ghost sm" data-pj="updateall">${esc(tr(updates === 1 ? "Update {0} package" : "Update {0} packages", updates))}</button></div>` : "") +
      (pk.length ? `<table class="pj-pk">${head}<tbody>${rows}</tbody></table>` : `<p class="none">${esc(tr("No VPM packages in it yet. Add some in Add packages."))}</p>`),
    add: () => pjAddList(p.unity, new Set(pk.map(x => x.name))),
    library: () => pre.length ? `<div class="row"><button class="ghost sm" data-pj="addprod">${esc(tr("Add assets"))}</button>` +
      `<button class="ghost sm" data-pj="importlist">${esc(tr("Show the list in the project"))}</button></div>` + pjPutInTiles(pre)
      : pjNothingYet(),   // (issue #283: empty, it reads as the Library does)
    report: () => pjReport(p.report),
    git: () => pjGitHTML(p) };   // (issues #296 to #299)
  return pjBack() + `<h3 class="pj-h" translate="no">${esc(p.name)}</h3><p class="meta" translate="no">${esc(p.path)}</p>` +
    `<p class="pj-facts">${pjChips(p)}</p>` +
    (p.open_in_unity ? `<p class="pj-warn">${esc(tr("Unity has this project open. Close it before changing packages, so nothing it's using gets replaced underneath it."))}</p>` : "") +
    `<div class="row">${unity}<button class="ghost sm" data-pj="folder">${esc(tr("Open folder"))}</button>` +
    `<button class="ghost sm" data-pj="backup">${esc(tr("Back up"))}</button>` +
    `<button class="ghost sm" data-pj="forget">${esc(tr("Take off the list"))}</button>` +
    `<button class="ghost sm danger" data-pj="delete">${esc(tr("Delete from this computer..."))}</button></div>` + pjAutoUpdate(p) +
    `<nav class="pj-tabs pj-subs" aria-label="${esc(tr("This project"))}">${subs.map(([k, label]) =>
      `<button class="pj-tab" data-pj="sub" data-sub="${k}"${PJ.sub === k ? ' aria-current="page"' : ""}>${esc(label)}${k === "packages" ? ` <span class="n">${pk.length}</span>` : ""}</button>`).join("")}</nav>` +
    `<div class="pj-part">${part[PJ.sub]()}</div>`;
}
// ---- Add packages: a tab of its own (a project's, or New project's), every package from your repositories that works
// in its Unity, each with a tick and, once ticked, the version to put in (the newest unless you choose another, #160)
const pjPkgKey = unityVersion => `${unityVersion || ""}|${(PJ.data.settings || {}).prerelease ? 1 : 0}`;
// Read the packages that can be added to a project in that Unity version, once.
async function pjLoadPkgs(unityVersion) {
  const key = pjPkgKey(unityVersion);
  if (PJ.pkgs && (PJ.pkgs.for === key || PJ.pkgs.loading === key)) return;
  PJ.pkgs = { loading: key };
  const r = await api(`/api/vpm/packages?unity=${encodeURIComponent(unityVersion || "")}&pre=${(PJ.data.settings || {}).prerelease ? 1 : 0}`);
  PJ.pkgs = { for: key, list: r.ok ? (await r.json()).packages : [] };
  if (PJ.view === "addnew" || (PJ.view === "project" && PJ.sub === "add")) drawProjects();
}
// The packages to add to a project, by repository, found by what's typed.
function pjAddList(unityVersion, have) {
  const k = PJ.pkgs;
  if (!k || k.for !== pjPkgKey(unityVersion)) { pjLoadPkgs(unityVersion); return `<p class="none">${esc(tr("Reading the packages..."))}</p>`; }
  if (!k.list.length) return `<p class="none">${esc(tr("No packages yet. Refresh the repositories first (Repositories, Refresh them all)."))}</p>`;
  const chosen = PJ.pick.size;
  // issue #375: the packages your projects ask for most, first, in a group of their own (each once: not in its
  // repository's group too); not those a project has already, nor VRChat's own that its template gives it
  const used = pjPackagesUsed();
  const most = k.list.filter(x => used.get(x.name) && !have.has(x.name) && !PJ_TEMPLATE_PACKAGES.has(x.name))
    .sort((a, b) => used.get(b.name) - used.get(a.name) || coll.compare(a.label, b.label)).slice(0, PJ_MOST_USED);
  const mostNames = new Set(most.map(x => x.name));
  // in groups by where they come from (a repository is usually one creator's): VRChat's own first, then yours by name,
  // then your package folders; each folds away, and stays as you left it
  const groups = new Map();
  for (const x of k.list) {
    if (mostNames.has(x.name)) continue;
    if (!groups.has(x.repo)) groups.set(x.repo, []);
    groups.get(x.repo).push(x);
  }
  // VRChat's repository first, then the others, then folders.
  const rank = r => ({ vrchat: 0, repo: 1, folder: 2 })[groups.get(r)[0].source] ?? 1;
  // A package to tick (one the project has already can't be).
  const row = x => {
    const on = PJ.pick.has(x.name), already = have.has(x.name);
    return `<li data-hay="${esc(norm([x.label, x.name, x.author, x.repo, x.description, ...(x.keywords || [])].join(" ")))}" data-name="${esc(x.name)}">` +
      `<label class="check"><input type="checkbox" value="${esc(x.name)}"${on ? " checked" : ""}${already ? " disabled" : ""}> <span><b translate="no">${esc(x.label)}</b> <span class="muted" translate="no">${esc(x.version)}</span>` +
      (already ? ` <span class="pj-tag">${esc(tr("In it already"))}</span>` : "") +
      (mostNames.has(x.name) ? ` <span class="pj-tag">${esc(tr(used.get(x.name) === 1 ? "In 1 of your projects" : "In {0} of your projects", used.get(x.name)))}</span>` : "") + `<br>` +
      `<span class="muted" translate="no">${esc(x.name)}${x.author ? ` · ${esc(x.author)}` : ""}</span>` +
      (x.description ? `<br><span class="pj-desc">${esc(x.description)}</span>` : "") + `</span></label>` +
      (on ? pjVerPick(x.name, x.label) : "") + `</li>`;
  };
  return `<div class="pj-top"><input type="search" id="pjPkFind" value="${esc(PJ.pkFind)}" placeholder="${esc(tr("Find a package"))}" aria-label="${esc(tr("Find a package"))}"></div>` +
    (most.length ? `<details class="pj-repo pj-most" data-repo="${esc(PJ_MOST_GROUP)}"${PJ.repoShut.has(PJ_MOST_GROUP) ? "" : " open"}><summary><b>${esc(tr("Used most in your projects"))}</b> ` +
      `<span class="n">${most.length}</span></summary><ul class="pj-picklist pj-rows pj-addlist">${most.map(row).join("")}</ul></details>` : "") +
    [...groups.keys()].sort((a, b) => rank(a) - rank(b) || coll.compare(a, b)).map(r =>
      `<details class="pj-repo" data-repo="${esc(r)}"${PJ.repoShut.has(r) ? "" : " open"}><summary><b translate="no">${esc(r)}</b> ` +
      `<span class="n">${groups.get(r).length}</span></summary><ul class="pj-picklist pj-rows pj-addlist">${groups.get(r).map(row).join("")}</ul></details>`).join("") +
    `<div class="pj-addbar"><span class="muted" id="pjChosen">${esc(tr(chosen === 1 ? "{0} chosen" : "{0} chosen", chosen))}</span>` +
    `<button class="primary sm" data-pj="addchosen"${chosen ? "" : " disabled"}>${esc(tr("Add the chosen packages"))}</button></div>`;
}
const PJ_MOST_USED = 8;   // (Add packages' Used most: at most this many, issue #375)
const PJ_MOST_GROUP = "hoard:used-most";   // (its group's name for folding, as a repository's label never is)
const PJ_TEMPLATE_PACKAGES = new Set(["com.vrchat.base", "com.vrchat.avatars", "com.vrchat.worlds"]);   // (a template's own)
// Issue #375: how many of your projects ask for each package themselves (from the list's own reading of each
// project's manifest), {name: count}
function pjPackagesUsed() {
  const used = new Map();
  for (const p of (PJ.data && PJ.data.projects) || []) for (const n of p.packages || []) used.set(n, (used.get(n) || 0) + 1);
  return used;
}
function pjVerPick(name, label) {   // which version of a ticked package: the newest, unless you choose another
  const versions = PJ.vers[name] || [], picked = PJ.pick.get(name) || "";
  return `<select class="pj-pick-ver" data-name="${esc(name)}" aria-label="${esc(tr("Version of {0}", label))}"><option value="">${esc(tr("Newest"))}</option>` +
    versions.map(v => `<option value="${esc(v.version)}"${v.version === picked ? " selected" : ""} translate="no">${esc(v.version)}${v.pre ? ` (${esc(tr("prerelease"))})` : ""}</option>`).join("") + `</select>`;
}
function pjPkFilter() {   // (a repository with nothing found in it is left out while you look)
  const words = norm(PJ.pkFind).split(/\s+/).filter(Boolean);
  for (const li of document.querySelectorAll(".pj-addlist li")) li.hidden = !words.every(w => li.dataset.hay.includes(w));
  for (const g of document.querySelectorAll(".pj-repo")) {
    const shown = g.querySelectorAll(".pj-addlist li:not([hidden])").length;
    g.hidden = !shown;
    if (words.length && shown) g.open = true;   // (what you look for is shown, wherever it is)
  }
}
async function pjPickChanged(box) {   // a package ticked or not, in place (the list isn't drawn again, so it keeps its place)
  const li = box.closest("li"), name = box.value, unityVersion = PJ.view === "addnew" ? PJ.form.unity : PJ.project.unity;
  if (box.checked) {
    PJ.pick.set(name, "");
    li.insertAdjacentHTML("beforeend", pjVerPick(name, li.querySelector("b").textContent));
    if (!PJ.vers[name]) {
      PJ.vers[name] = await pjVersions(name, unityVersion);
      const sel = li.querySelector(".pj-pick-ver");
      if (sel && PJ.pick.has(name)) sel.outerHTML = pjVerPick(name, li.querySelector("b").textContent);
    }
  } else {
    PJ.pick.delete(name);
    li.querySelector(".pj-pick-ver")?.remove();
  }
  const n = PJ.pick.size, go = $("[data-pj=addchosen]");
  $("#pjChosen").textContent = tr(n === 1 ? "{0} chosen" : "{0} chosen", n);
  if (go) go.disabled = !n;
}
function pjAddNew() {   // New project's Add packages
  const f = PJ.form;
  return `<button class="linkish pj-back" data-pj="backnew">${esc(tr("‹ The new project"))}</button><h3 class="pj-h">${esc(tr("Add packages"))}</h3>` +
    `<p class="hint">${esc(tr("For Unity {0}. Everything you tick goes into the new project, along with what it needs.", f.unity || "?"))}</p>` +
    pjAddList(f.unity, new Set(Object.keys(f.packages)));
}
// What Hoard for Unity reported about the project: what it uses, with updates, and its credits list
const inSet = p => [...new Set(p.assets.filter(a => a.tag_key && (a.status === "yes" || a.status === "partly")).map(a => a.tag_key))];
// ---- products as their library tiles, in Projects (what went into a project, and what Hoard for Unity found in one):
// the page's own item for each, found by its tag key and drawn as its tile is (its picture, name and creator, its
// store's colour), with a word beneath; choosing one shows it on the page. One that isn't in your library now is drawn
// from what's known of it, and only shown.
function pjItemsByKey() {
  const by = new Map();
  for (const a of T.all() || []) if (a.tag_key && !by.has(a.tag_key)) by.set(a.tag_key, a);
  return by;
}
// A product's tile in a report: its picture, name and creator, from your library when it's there.
function pjTile(item, known, below, attrs = "") {
  const name = item ? item.name : known.name || "", creator = item ? item.creator : known.creator || "";
  const fromKey = String(known.tag_key || "").split("/")[0];   // (one not in your library now: its store, from its key)
  const store = String((item || known).store || (STRIPE_STORES.includes(fromKey) ? fromKey : "local")).toLowerCase();
  const inner = `<span class="art">${item ? T.art(item) : setPlaceholder(name, creator)}${notch(store, [])}</span>` +
    `<span class="nm-t" translate="no">${esc(name)}</span><span class="cr" translate="no">${esc(creator)}</span>`;   // (as the Library's: #198)
  return `<div class="slot ext pj-tile ${esc(store)}"${attrs}>` + (item ? `<button class="ext-main" data-pj="showitem" data-id="${esc(T.id(item))}">${inner}</button>`
    : `<span class="ext-main">${inner}</span>`) + (below ? `<span class="pj-below">${below}</span>` : "") + `</div>`;
}
// What went into a project from your library, newest first: a tile for each product, with its files and when beneath
// (and the folders each added, for a pointer that rests on it). Files you opened stay open when Projects is drawn
// again (as it is when a task of its own ends), as Download's chooser keeps them.
function pjPutInTiles(pre) {
  const items = pjItemsByKey(), by = new Map();
  for (const x of pre) { if (!by.has(x.tag_key)) by.set(x.tag_key, []); by.get(x.tag_key).push(x); }
  return `<div class="grid pj-tiles">${[...by.values()].map(xs => pjTile(items.get(xs[0].tag_key), xs[0],
    `<details class="pj-files" data-files-of="${esc(xs[0].tag_key)}"${PJ.filesOpen.has(xs[0].tag_key) ? " open" : ""}>` +
      `<summary>${esc(tr(xs.length === 1 ? "1 package" : "{0} packages", xs.length))}` +
      `${xs[0].when ? ` · ${esc(ago(xs[0].when))}` : ""}</summary>` +
    xs.map(x => `<span class="pj-file" translate="no"${(x.added || []).length ? ` title="${esc(tr("Added:") + " " + x.added.join(", "))}"` : ""}>${esc(x.label || x.file)}</span>`).join("") +
    `</details><button class="ghost sm" data-pj="takeout" data-key="${esc(xs[0].tag_key)}">${esc(tr("Take out..."))}</button>`,   // (#378)
    ` data-takeout="${esc(xs[0].tag_key)}"`)).join("")}</div>`;
}
// Issue #378: a product taken out of a project again. What would go is said first: the files Hoard put in for it (from
// its record of them, so nothing that was in the project before is named), those you changed since kept unless you
// tick them too; a backup first; never while Unity has the project open. Its packages stay: others may need them.
async function pjTakeOut(path, key) {
  const r = await apiPost("/api/vpm/take-out", { path, key });
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return; }
  const p = r.data.plan, list = files => files.slice(0, 300).join("\n") + (files.length > 300 ? "\n" + tr("and {0} more", files.length - 300) : "");
  if (p.open_in_unity) { toast(tr("Unity has this project open. Close it, then take the product out.")); return; }
  if (!p.unchanged.length && !p.changed.length) {
    await askForm({ icon: "info", title: tr("Take {0} out of this project?", p.name), ok: tr("OK"), cancel: "", blocks: [
      { type: "text", text: tr("Hoard has no record of the files it put in for it (it went in before Hoard kept one), so it can't tell them from the project's own. Delete its folders in Unity instead.") }] });
    return;
  }
  const res = await askForm({ cls: "pj-dlg", icon: "trash", tone: "warn", danger: true, title: tr("Take {0} out of this project?", p.name),
    ok: tr("Take it out"), blocks: [
      ...(p.unchanged.length ? [{ type: "text", text: tr(p.unchanged.length === 1 ? "1 file Hoard put in for it will be deleted, along with its .meta file:" : "{0} files Hoard put in for it will be deleted, each along with its .meta file:", p.unchanged.length) },
                                { type: "pre", cls: "pj-diff-text pj-plan", text: list(p.unchanged) }] : []),
      ...(p.changed.length ? [{ type: "text", tone: "warn", text: tr(p.changed.length === 1 ? "1 file you've changed since then will be kept:" : "{0} files you've changed since then will be kept:", p.changed.length) },
                              { type: "pre", cls: "pj-diff-text pj-plan", text: list(p.changed) },
                              { type: "check", id: "pjOutChanged", label: tr("Delete those too") }] : []),
      ...(p.packages.length ? [{ type: "text", tone: "hint", text: tr("Its packages ({0}) stay. Remove them in Packages if nothing else needs them.", p.packages.join(", ")) }] : []),
      { type: "check", id: "pjOutBackup", checked: true, label: tr("Back it up first, into your backups folder") }] });
  if (!res.ok) return;
  await pjRun("/api/vpm/take-out", { path, key, confirm: true, backup: res.fields.pjOutBackup, changed_too: !!res.fields.pjOutChanged });
}
// New project's From your library (issue #376): a tile for each product, as a project's own tab shows them, with
// Leave out for the whole product on it; its files beneath, where it has several, each one left out on its own
function pjPickTiles(picks) {
  const items = pjItemsByKey(), by = new Map();
  picks.forEach((x, i) => { if (!by.has(x.key)) by.set(x.key, []); by.get(x.key).push([x, i]); });
  return `<div class="grid pj-tiles">${[...by].map(([key, xs]) => pjTile(items.get(key), { name: xs[0][0].product || "", tag_key: key },
    (xs.length > 1
      ? `<details class="pj-files"><summary>${esc(tr("{0} packages", xs.length))}</summary><span class="pj-chips">` +
        xs.map(([x, i]) => `<button class="pill" data-pj="unpick" data-i="${i}" title="${esc(tr("Leave out"))}"><span translate="no">${esc(x.label || x.file)}</span><span aria-hidden="true">×</span></button>`).join("") +
        `</span></details>`
      : `<span class="pj-file" translate="no">${esc(xs[0][0].label || xs[0][0].file)}</span>`) +
    `<button class="ghost sm" data-pj="unpickall" data-key="${esc(key)}">${esc(tr("Leave out"))}</button>`)).join("")}</div>`;
}
// What Hoard for Unity found in a project: its products, and the credits to give.
function pjReport(p) {
  const used = p.assets.length, style = p.credits.style, items = pjItemsByKey();
  return `<div class="proj"><h4>${esc(tr("What Hoard for Unity found in it"))}</h4>` +
    (used ? `<div class="grid pj-tiles">${p.assets.map(a => pjTile(items.get(a.tag_key), a,
        `<span class="st ${esc(a.status)}">${esc(tr(PROJECT_STATUS[a.status] || ""))}</span>${a.update ? ` <span class="upd">${esc(tr("Update"))}</span>` : ""}`)).join("")}</div>`
      : `<p class="none">${esc(tr("Nothing from Hoard is in it yet."))}</p>`) +
    `<h4>${esc(tr("Credits"))}</h4><div class="row"><select data-proj-style aria-label="${esc(tr("Credits style"))}">${Object.entries(CREDIT_STYLES).map(([k, v]) =>
      `<option value="${k}"${k === style ? " selected" : ""}>${esc(tr(v))}</option>`).join("")}</select>` +
    `<button class="ghost sm" data-proj="copy">${esc(tr("Copy"))}</button>` +
    (inSet(p).length ? `<button class="ghost sm" data-proj="set">${esc(tr("Make a set"))}</button>` : "") + `</div>` +
    `<textarea readonly aria-label="${esc(tr("Credits"))}">${esc(p.credits_text[style])}</textarea>` +
    `<p class="hint">The same list as <strong>Create Credits List</strong> in Unity, with what you changed there.</p></div>`;
}
// ---- a new project
function pjNewForm(preset) {
  const d = PJ.data, t = (d.templates || []).filter(x => x.available);
  const base = preset ? preset.template : (t.find(x => x.id.endsWith(".vrchat.avatars")) || t[0] || {}).id;
  const hoard = (d.hoard_for_unity || {}).package;   // Hoard for Unity: in every new project, unless you leave it out
  return { name: "", location: d.settings.projects_folder, template: base, unity: preset ? preset.unity : null,
           packages: { ...(preset ? preset.packages : hoard ? { [hoard]: "*" } : {}) }, picks: (preset ? preset.products : []).map(x => ({ ...x })),
           preset: preset ? preset.id : "" };
}
// The New project form: its template, Unity version, name, where it goes, and packages and products to put in.
function pjNew() {
  const d = PJ.data, f = PJ.form;
  const templates = (d.templates || []).filter(x => x.available);
  const t = templates.find(x => x.id === f.template) || templates[0] || { unity: [] };
  const installed = new Set((d.editors || []).map(e => e.version));
  const presets = d.presets || [];
  return pjBack() + `<h3 class="pj-h">${esc(tr("New project"))}</h3>` +
    (presets.length ? `<div class="pj-field"><label for="pjPreset">${esc(tr("Start from a preset"))}</label><select id="pjPreset"><option value="">${esc(tr("None"))}</option>` +
      presets.map(x => `<option value="${esc(x.id)}"${x.id === f.preset ? " selected" : ""}>${esc(x.name)}</option>`).join("") + `</select></div>` : "") +
    `<div class="pj-field"><label for="pjName">${esc(tr("Name"))}</label><input id="pjName" maxlength="200" value="${esc(f.name)}"></div>` +
    `<p class="hint" id="pjNameNote" aria-live="polite"></p>` +
    `<div class="pj-field"><label for="pjWhere">${esc(tr("In the folder"))}</label><input id="pjWhere" value="${esc(f.location)}" translate="no">` +
    `<button class="ghost sm" data-browse data-pj="browse">${esc(tr("Browse…"))}</button></div>` +
    `<div class="pj-field"><label for="pjTemplate">${esc(tr("Template"))}</label><select id="pjTemplate">${templates.map(x =>
      `<option value="${esc(x.id)}"${x.id === t.id ? " selected" : ""}>${esc(tr(x.name))}</option>`).join("")}</select></div>` +
    `<div class="pj-field"><label for="pjUnity">${esc(tr("Unity"))}</label><select id="pjUnity">${(t.unity || []).map(u =>
      `<option value="${esc(u)}"${u === f.unity ? " selected" : ""} translate="no">${esc(u)}${installed.has(u) ? "" : " ✕"}</option>`).join("")}</select></div>` +
    `<p class="hint">${esc(tr("✕: not installed here. The project is created either way. To open it, install that version of Unity with Unity Hub."))}</p>` +
    `<h4>${esc(tr("Packages"))}</h4><div class="pj-chips">${Object.entries(f.packages).map(([n, v]) =>
      `<button class="pill" data-pj="unpkg" data-name="${esc(n)}" title="${esc(tr("Leave out"))}"><span translate="no">${esc(n === (d.hoard_for_unity || {}).package ? "Hoard for Unity" : n)}</span> <b translate="no">${esc(v)}</b><span aria-hidden="true">×</span></button>`).join("") ||
      `<span class="muted">${esc(tr("Only the template's own."))}</span>`}</div>` +
    `<div class="row"><button class="ghost sm" data-pj="addpkg">${esc(tr("Add packages"))}</button></div>` +
    `<div id="pjSuggest"></div>` +
    `<h4>${esc(tr("From your library"))}</h4>` +
    (f.picks.length ? pjPickTiles(f.picks) : `<p class="none">${esc(tr("Nothing yet."))}</p>`) +
    `<div class="row"><button class="ghost sm" data-pj="addprod">${esc(tr("Add assets"))}</button>` +
    `<button class="ghost sm" data-pj="addset">${esc(tr("Put in a set"))}</button></div>` +
    `<div class="row pj-go"><button class="ghost sm" data-pj="savepreset">${esc(tr("Save as a preset"))}</button>` +
    (f.preset ? `<button class="ghost sm" data-pj="exportpreset">${esc(tr("Save it for ALCOM too"))}</button><button class="ghost sm" data-pj="delpreset">${esc(tr("Delete the preset"))}</button>` : "") +
    `<button class="primary" data-pj="make">${esc(tr("Make the project"))}</button></div>`;
}
// Fill and wire the New project form, checking the name as it's typed.
function pjFillNew() {
  const f = PJ.form;
  syncBrowse();
  const name = $("#pjName"), where = $("#pjWhere");
  // Check the name typed: whether a project can be made with it there.
  const check = async () => {
    f.name = name.value; f.location = where.value;
    const note = $("#pjNameNote");
    if (!f.name.trim()) { note.textContent = ""; return; }
    const r = await apiPost("/api/vpm/check-name", { name: f.name, location: f.location });
    note.textContent = r.ok ? tr(r.data.problem || r.data.warning || "") : "";
    note.classList.toggle("bad", !!(r.ok && r.data.problem));
  };
  name.addEventListener("input", check);
  where.addEventListener("change", check);
  $("#pjTemplate").addEventListener("change", e => { f.template = e.target.value; f.unity = null; drawProjects(); });
  $("#pjUnity").addEventListener("change", e => { f.unity = e.target.value; });
  if (!f.unity && $("#pjUnity").value) f.unity = $("#pjUnity").value;
  if ($("#pjPreset")) $("#pjPreset").addEventListener("change", e => {
    const p = (PJ.data.presets || []).find(x => x.id === e.target.value);
    const keep = { name: f.name, location: f.location };
    PJ.form = { ...pjNewForm(p), ...keep };
    drawProjects();
  });
  pjSuggest();
  name.focus();
}
// the VPM packages the chosen products need (lilToon, Modular Avatar...), to add with a tick
async function pjSuggest() {
  const box = $("#pjSuggest"), f = PJ.form;
  if (!box || !f.picks.length) return;
  const found = new Map();
  for (const key of [...new Set(f.picks.map(x => x.key))]) {
    const r = await api(`/api/vpm/product?key=${encodeURIComponent(key)}`);
    if (!r.ok) continue;
    for (const s of (await r.json()).suggested || []) if (!(s.package in f.packages)) found.set(s.package, s);
  }
  if (!found.size || !$("#pjSuggest")) return;
  box.innerHTML = `<p class="hint">${esc(tr("What you're putting in needs these:"))}</p><div class="pj-chips">` +
    [...found.values()].map(s => `<button class="chip pj-sugg" data-pj="sugg" data-name="${esc(s.package)}" data-repo="${esc(s.repo || "")}" data-added="${s.repo_added}" translate="no">${esc(s.package)}</button>`).join("") + `</div>`;
}
// ---- repositories, and Unity and folders
function pjRepos() {
  const rs = PJ.data.repos || [];
  return pjTabs() + `<h4>${esc(tr("Add a repository"))}</h4><div class="pj-field"><label for="pjRepoUrl">${esc(tr("Its address"))}</label>` +
    `<input id="pjRepoUrl" placeholder="https://" translate="no"><button class="primary sm" data-pj="addrepo">${esc(tr("Add"))}</button></div>` +
    `<details class="pj-more"><summary>${esc(tr("For a private repository"))}</summary><p class="hint">${esc(tr("Headers it asks for, one a line (Name: value). They're sent to its own address only."))}</p>` +
    `<textarea id="pjRepoHeaders" rows="3" translate="no"></textarea></details>` +
    `<h4>${esc(tr(rs.length === 1 ? "{0} repository" : "{0} repositories", rs.length))}</h4>` +
    `<ul class="pj-list">${rs.map(r => `<li class="pj-row"><span class="pj-main"><b translate="no">${esc(r.label)}</b><span class="meta" translate="no">${esc(r.url || r.path)}</span>` +
      (r.error ? `<span class="pj-warn">${esc(r.error)}</span>` : "") + `</span>` +
      `<span class="pj-what">${r.loaded ? esc(tr(r.packages === 1 ? "{0} package" : "{0} packages", r.packages)) : esc(tr("Not fetched yet"))}</span>` +
      `<span class="pj-acts">${r.builtin ? `<span class="muted">${esc(tr("VRChat's"))}</span>` : `<button class="ghost sm" data-pj="unrepo" data-path="${esc(r.path)}">${esc(tr("Remove"))}</button>`}</span></li>`).join("")}</ul>` +
    `<div class="row"><button class="ghost sm" data-pj="refresh">${esc(tr("Refresh them all"))}</button></div>`;
}
// Projects' settings: the Unity editors found, and where projects and backups go.
function pjSettings() {
  const d = PJ.data, s = d.settings, eds = d.editors || [];
  return pjTabs() +
    `<h4>${esc(tr("Unity editors"))}</h4>` + (eds.length ? `<ul class="pj-pre">${eds.map(e => `<li translate="no"><b>Unity ${esc(e.version)}</b> <span class="muted">${esc(e.path)}</span></li>`).join("")}</ul>`
      : `<p class="none">${esc(tr("No Unity found. Install Unity with Unity Hub (the VRChat SDK's own version is 2022.3.22f1)."))}</p>`) +
    `<p class="hint">${esc(tr("Found the same way ALCOM finds them: the ones Unity Hub installed or knows about."))}</p>` +
    `<h4>${esc(tr("Folders"))}</h4>` +
    `<div class="pj-field"><label for="pjProjectsFolder">${esc(tr("New projects go in"))}</label><input id="pjProjectsFolder" value="${esc(s.projects_folder)}" translate="no"></div>` +
    `<div class="pj-field"><label for="pjBackupsFolder">${esc(tr("Backups go in"))}</label><input id="pjBackupsFolder" value="${esc(s.backups_folder)}" translate="no"></div>` +
    `<label class="check"><input type="checkbox" id="pjPrerelease"${s.prerelease ? " checked" : ""}> ${esc(tr("Offer prerelease versions of packages"))}</label>` +
    `<div class="row"><button class="primary sm" data-pj="savesettings">${esc(tr("Save"))}</button></div>` +
    `<p class="hint">${esc(tr("Kept in the Creator Companion's settings, so ALCOM and the Creator Companion use them too."))}</p>`;
}
// ---- backups (vpm/backup.py): every project backup, which are old (past the newest few of a project, and older
// than some days), and the room left on their drive, to delete the old ones or move them to a drive with more room
const PJ_KEEP = [1, 2, 3, 5, 10], PJ_DAYS = { 7: "a week", 14: "2 weeks", 30: "a month", 90: "3 months", 180: "6 months", 365: "a year" };
// Read the project backups. False when they couldn't be read.
async function pjLoadBackups() {
  const r = await apiPost("/api/vpm/backups", {});
  if (!r.ok) { toast(r.data.error || tr("Your backups couldn't be read just now.")); return false; }
  PJ.backups = r.data;
  return true;
}
// One backup, to tick.
function pjBackupRow(b) {
  return `<li class="pj-row pj-bk${b.old ? " old" : ""}"><label class="pj-main check"><input type="checkbox" class="pj-bkpick" value="${esc(b.path)}">` +
    `<span><b translate="no">${esc(b.project)}</b><span class="meta">${esc(whenDone(b.when))} · ${esc(sizeText(b.size))}</span></span></label>` +
    `<span class="pj-what">${b.old ? esc(tr("Old")) : ""}</span>` +
    `<span class="pj-acts"><button class="ghost sm" data-pj="bkproject" data-backup="${esc(b.path)}">${esc(tr("New project from this..."))}</button></span></li>`;   // (#386)
}
// Issue #386: a new project from a backup: a name (the project's, with the backup's date) and a folder (New projects
// by default), then unpacked there as a task, with its Git history and packages; never over the original project or
// any folder that's there.
async function pjFromBackup(b) {
  const where = (PJ.data.settings || {}).projects_folder || "";
  const res = await askForm({ cls: "pj-dlg", icon: "archive", title: tr("New project from this backup"), ok: tr("Make it"), keep: [b.name],
    detail: tr("Unpacks the backup into a new folder and adds it to the list, with its Git history if the backup has one, then installs the packages the backup lists. The project it was made from isn't touched."),
    blocks: [{ type: "text", text: b.name, translate: false },
             { type: "field", id: "pjBkName", label: tr("Its folder's name"), value: `${b.project} ${String(b.when).slice(0, 10)}`, max: 255 },
             { type: "field", id: "pjBkWhere", label: tr("In the folder"), value: where, max: 1000 }] });
  if (!res.ok) return;
  const name = res.fields.pjBkName.trim(), location = res.fields.pjBkWhere.trim();
  if (!name || !location) return;
  if (await pjRun("/api/vpm/from-backup", { backup: b.path, name, location })) { PJ.view = "list"; drawProjects(); }
}
// ---- Logs, as ALCOM's Logs page and the Creator Companion's Logs tab have theirs: what Hoard did to your projects,
// packages and repositories since it started, and what went wrong (hoard/vpm/logbook.py), oldest first, found by its
// words and its level. New entries come in while it's open; each start of Hoard writes its own to the logs folder.
const PJ_LEVELS = [["info", "Info"], ["warning", "Warnings"], ["error", "Errors"]];
const PJ_LEVEL_NAMES = { info: "Info", warning: "Warning", error: "Error" };
const PJLOG = { run: null, entries: [], last: 0, find: "", follow: true, levels: new Set(["info", "warning", "error"]), timer: 0, gen: 0 };
try {   // (which levels you show is kept, in this browser)
  const kept = JSON.parse(localStorage.getItem("hoard-pj-log-levels") || "null");
  if (Array.isArray(kept)) PJLOG.levels = new Set(kept.filter(k => PJ_LEVEL_NAMES[k]));
} catch (e) { /* every level, then */ }
// Projects' log, found by words and by level.
function pjLogs() {
  return pjTabs() + `<div class="pj-top pj-logtop"><input type="search" id="pjLogFind" placeholder="${esc(tr("Find in the log"))}" aria-label="${esc(tr("Find in the log"))}">` +
    `<span class="pj-levels">${PJ_LEVELS.map(([k, label]) => `<label class="check lv-${k}"><input type="checkbox" data-pjlevel="${k}"` +
      `${PJLOG.levels.has(k) ? " checked" : ""}> ${esc(tr(label))}</label>`).join("")}</span>` +
    `<button class="ghost sm" data-pj="logfollow" aria-pressed="${PJLOG.follow}">${esc(tr("Follow new entries"))}</button>` +
    `<button class="ghost sm" data-pj="logfolder">${esc(tr("Open logs folder"))}</button></div>` +
    `<p class="hint">${esc(tr("What Hoard has done to your projects, packages and repositories since it started, and anything that went wrong, just as ALCOM and the Creator Companion each keep a log of their own. Each time Hoard starts, it also writes these to a log in the logs folder."))}</p>` +
    `<div class="pj-logbox" id="pjLogBox" tabindex="0" role="region" aria-label="${esc(tr("Logs"))}"><table class="pj-log">` +
    `<thead><tr><th>${esc(tr("Time"))}</th><th>${esc(tr("Level"))}</th><th>${esc(tr("Message"))}</th></tr></thead>` +
    `<tbody id="pjLogRows"></tbody></table><p class="none" id="pjLogNone" hidden></p></div>`;
}
// The log's search box and its levels' ticks.
function pjLogWire() {
  const find = $("#pjLogFind");
  find.value = PJLOG.find;
  find.addEventListener("input", () => { PJLOG.find = find.value; pjLogRows(); });
  for (const box of document.querySelectorAll("[data-pjlevel]")) box.addEventListener("change", () => {
    if (box.checked) PJLOG.levels.add(box.dataset.pjlevel); else PJLOG.levels.delete(box.dataset.pjlevel);
    try { localStorage.setItem("hoard-pj-log-levels", JSON.stringify([...PJLOG.levels])); } catch (e) { /* kept for now */ }
    pjLogRows();
  });
  pjLogRows(true);
  pjLogPoll();
}
// One line of the log.
const pjLogRow = e => `<tr class="lv-${e.level}"><td class="t">${esc(new Date(e.time).toLocaleString(document.documentElement.lang || undefined))}</td>` +
  `<td class="lv">${esc(tr(PJ_LEVEL_NAMES[e.level] || "Info"))}</td><td class="m" translate="no">${esc(e.message)}</td></tr>`;
// Draw the log's lines that match (scrolled to the end when asked).
function pjLogRows(toEnd = false) {
  const rows = $("#pjLogRows"), box = $("#pjLogBox");
  if (!rows) return;
  const words = norm(PJLOG.find).split(/\s+/).filter(Boolean);
  const shown = PJLOG.entries.filter(e => PJLOG.levels.has(e.level) && words.every(w => norm(e.message).includes(w)));
  rows.innerHTML = shown.map(pjLogRow).join("");
  const none = $("#pjLogNone");
  none.hidden = shown.length > 0;
  none.textContent = tr(PJLOG.entries.length ? "Nothing in the log matches." : "Nothing has been logged since Hoard started.");
  if (toEnd || PJLOG.follow) box.scrollTop = box.scrollHeight;
}
async function pjLogPoll() {   // while Logs is open: what's new, every second or so
  clearTimeout(PJLOG.timer);
  const mine = ++PJLOG.gen, open = () => !$("#projectsWin").hidden && PJ.view === "logs";
  if (!open()) return;
  try {
    const r = await api(`/api/vpm/logs?after=${PJLOG.last}`, { cache: "no-store" });
    const got = r.ok ? await r.json() : null;
    if (got && mine === PJLOG.gen) {
      if (got.run !== PJLOG.run) {   // Hoard started again: its log starts again too
        if (PJLOG.run !== null && PJLOG.last) { PJLOG.run = got.run; PJLOG.entries = []; PJLOG.last = 0; return pjLogPoll(); }
        PJLOG.run = got.run;
      }
      if (got.entries.length) {
        PJLOG.entries.push(...got.entries);
        PJLOG.entries.splice(0, Math.max(0, PJLOG.entries.length - 2000));
        PJLOG.last = got.entries[got.entries.length - 1].n;
        pjLogRows();
      }
    }
  } catch (e) { /* Hoard's away for now: tried again */ }
  if (mine === PJLOG.gen && open()) PJLOG.timer = setTimeout(pjLogPoll, 1500);
}
// The project backups: how much room they take, and deleting or moving them.
function pjBackups() {
  const k = PJ.backups;
  if (!k) return pjTabs() + `<p class="none">${esc(tr("Reading your backups..."))}</p>`;
  const room = k.room || {}, list = k.backups || [], moved = k.moved || [];
  // A dropdown, its value chosen.
  const sel = (id, opts, value) => `<select id="${id}">${opts.map(([v, label]) => `<option value="${v}"${v === value ? " selected" : ""}>${esc(label)}</option>`).join("")}</select>`;
  return pjTabs() +
    `<p class="hint">${esc(tr(list.length === 1 ? "{0} backup, {1}, in" : "{0} backups, {1}, in", list.length, sizeText(k.size)))} <span translate="no">${esc(k.folder)}</span>` +
    (room.total ? `. ${esc(tr("Its drive has {0} free of {1}.", sizeText(room.free), sizeText(room.total)))}` : "") +
    ` <button class="linkish" data-pj="bkopen">${esc(tr("Open folder"))}</button></p>` +
    (room.low ? `<p class="pj-warn">${esc(tr("That drive is running low on space. Delete old backups or move them to another drive."))}</p>` : "") +
    `<div class="pj-field pj-bkrule"><label for="pjBkKeep">${esc(tr("Old means past the newest"))}</label>` +
    sel("pjBkKeep", PJ_KEEP.map(n => [n, tr(n === 1 ? "{0} backup of a project" : "{0} backups of a project", n)]), k.keep) +
    `<label for="pjBkDays">${esc(tr("and older than"))}</label>` + sel("pjBkDays", Object.entries(PJ_DAYS).map(([d, label]) => [Number(d), tr(label)]), k.days) + `</div>` +
    (k.old_count ? `<p>${esc(tr(k.old_count === 1 ? "{0} old backup takes {1}." : "{0} old backups take {1}.", k.old_count, sizeText(k.old_size)))}</p>` +
      `<div class="row"><button class="ghost sm" data-pj="bkdelold">${esc(tr("Delete the old ones"))}</button>` +
      `<button class="ghost sm" data-pj="bkmoveold">${esc(tr("Move the old ones..."))}</button></div>`
      : `<p class="muted">${esc(tr("No old backups."))}</p>`) +
    (list.length ? `<ul class="pj-list">${list.map(pjBackupRow).join("")}</ul>` : `<p class="none">${esc(tr("No project backups here yet. Back up a project from Manage."))}</p>`) +
    (moved.length ? `<h4>${esc(tr("Moved to"))} <span translate="no">${esc(k.moved_to)}</span></h4><ul class="pj-list">${moved.map(pjBackupRow).join("")}</ul>` : "") +
    (list.length || moved.length ? `<div class="row"><button class="ghost sm" data-pj="bkdel">${esc(tr("Delete selected"))}</button>` +
      `<button class="ghost sm" data-pj="bkmove">${esc(tr("Move selected"))}</button></div>` : "");
}
// Delete the backups chosen, once you say so.
async function pjBackupsDelete(paths) {
  const all = [...(PJ.backups.backups || []), ...(PJ.backups.moved || [])].filter(b => paths.includes(b.path));
  if (!all.length) { toast(tr("Choose the backups first.")); return; }
  const size = sizeText(all.reduce((t, b) => t + b.size, 0));
  if (!await ask(tr(all.length === 1 ? "Delete {0} backup ({1})? It can't be restored." : "Delete {0} backups ({1})? They can't be restored.", all.length, size), tr("Delete"))) return;
  const r = await apiPost("/api/vpm/backups/delete", { paths: all.map(b => b.path) });
  if (!r.ok) { toast(r.data.error || tr("They couldn't be deleted.")); return; }
  toast(tr(r.data.deleted === 1 ? "Deleted {0} backup, freeing {1}." : "Deleted {0} backups, freeing {1}.", r.data.deleted, sizeText(r.data.freed)));
  if (await pjLoadBackups()) drawProjects();
}
// Move the backups chosen to another folder (copied and checked first).
async function pjBackupsMove(paths) {
  if (!paths.length) { toast(tr("Choose the backups first.")); return; }
  const res = await askForm({ cls: "pj-dlg", icon: "archive", ok: tr("Move"),
    ...titled(tr(paths.length === 1 ? "Move {0} backup to another folder, such as one on a drive with more room? It's copied and checked before it's deleted here."
      : "Move {0} backups to another folder, such as one on a drive with more room? Each is copied and checked before it's deleted here.", paths.length)),
    blocks: [{ type: "field", id: "pjBkTo", label: tr("Move them to"), value: PJ.backups.moved_to || "", placeholder: "E:\\Old backups", browse: true }] });
  if (!res.ok) return;
  const to = res.fields.pjBkTo.trim();
  if (!to) { toast(tr("Choose a folder to move them to, by its full path.")); return; }
  pjRun("/api/vpm/backups/move", { paths, to });
}
// ---- dialogs: choosing packages, choosing products, and the changes before they're made
/* A form in Hoard's pop-up (ui/Dialog.svelte): its title, and its blocks (text, headings, preformatted text, lists,
   boxes, ticks, lists of ticks or of choices, columns), in steps when it has them. Resolves {ok, value, fields}:
   fields has each box's text, each tick's true or false, each list of ticks' which are ticked, by their ids. */
const askForm = spec => HoardUI.dialogs.open({ kind: "form", tr, norm, browse: canPick() ? browseInto : null, cancel: tr("Cancel"), ...spec });
// A choice from a list in Hoard's pop-up: the value of the row chosen, or of another button, or "".
const askChoice = spec => HoardUI.dialogs.open({ kind: "pick", tr, norm, cancel: tr("Cancel"), ...spec });
// A question's own title and what follows it (dialogs.heading), for a form's title and the line under it.
const titled = text => { const h = HoardUI.dialogs.heading(text); return { title: h.title, detail: h.detail }; };
// Issue #477: the Unity projects in a folder of them (it, or the folders in it, two down), added at once: each one
// that isn't in the list yet ticked, the ones that are shown apart, and how many folders in it aren't projects. Each
// is added on its own, so one that can't be doesn't stop the rest; what came in, and what didn't with why, is said.
async function pjAddFound(where, notOne) {
  const f = await apiPost("/api/vpm/find-projects", { path: where });
  if (!f.ok) { toast(tr(f.data.error || notOne || "That folder isn't a Unity project.")); return; }
  const found = f.data.projects || [], fresh = found.filter(p => !p.listed), old = found.filter(p => p.listed);
  if (!found.length) { toast(tr("There are no Unity projects in that folder, or in the folders in it.")); return; }
  const res = await askForm({ cls: "pj-dlg pj-addmany", width: "wide", icon: "folder", keep: [where], ok: tr("Add them"),
    ...titled(tr(found.length === 1 ? "Add the project in {0}?" : "Add the projects in {0}?", where)),
    blocks: [
      ...(fresh.length ? [{ type: "checks", id: "pjAddMany", cls: "pj-picklist", allNone: fresh.length > 1, required: true,
            items: fresh.map(p => ({ label: p.name, sub: p.path, tags: p.unity ? [{ text: `Unity ${p.unity}` }] : [], checked: true, keep: [p.name, p.path] })) }]
        : [{ type: "text", text: tr(old.length === 1 ? "It's in the list already." : "Each of them is in the list already.") }]),
      ...(old.length && fresh.length ? [{ type: "heading", text: tr("In the list already") }] : []),
      ...(old.length ? [{ type: "list", cls: "pj-already", items: old.map(p => ({ name: p.name, sub: p.path })) }] : []),
      ...(f.data.others ? [{ type: "text", tone: "hint", text: tr(f.data.others === 1 ? "1 folder in it isn't a Unity project and doesn't contain one." : "{0} folders in it aren't Unity projects and don't contain any.", f.data.others) }] : []),
      ...(f.data.more ? [{ type: "text", tone: "warn", text: tr("Hoard stopped looking after 2,000 folders. To find the rest, choose a folder with fewer folders in it.") }] : [])] });
  if (!res.ok || !fresh.length) return;
  const paths = fresh.filter((p, i) => res.fields.pjAddMany[i]).map(p => p.path);
  if (!paths.length) return;
  const r = await apiPost("/api/vpm/add-projects", { paths });
  if (!r.ok) { toast(tr(r.data.error || "That can't be done.")); return; }
  await loadProjects();
  const d = r.data, said = [d.added.length === 1 ? tr("Added 1 project to the list.") : tr("Added {0} projects to the list.", d.added.length),
    d.already.length ? tr(d.already.length === 1 ? "1 was in the list already." : "{0} were in the list already.", d.already.length) : ""].filter(Boolean).join(" ");
  if (d.failed.length) await ask(said + "\n\n" + tr("Not added:") + "\n" + d.failed.map(x => `${x.path}: ${tr(x.why)}`).join("\n"), "OK", false, "Close");
  else toast(said);
}
// A set to choose in a list: its name, what's in it, and its picture (the one you chose, else its first product's), or
// its letters on its colour.
const setRow = (s, sub) => { const pic = s.cover || ((s.items || []).find(i => i.pic) || {}).pic;
  return { value: s.id, name: s.name, sub, pic: pic ? keyed(pic) : "", letters: initials(s.name), hue: hue(s.name) }; };
// A package's versions there are to choose from (newest first), for this Unity: [{version, pre}]
async function pjVersions(name, unityVersion, keep = "") {
  const pre = !!(PJ.data.settings || {}).prerelease;
  const r = await api(`/api/vpm/versions?name=${encodeURIComponent(name)}&unity=${encodeURIComponent(unityVersion || "")}` +
                      `&pre=${pre ? 1 : 0}&keep=${encodeURIComponent(keep)}`);
  return r.ok ? (await r.json()).versions : [];
}
// Another version of an installed package (issue #160): the one chosen, or "" for none
async function pjChooseVersion(name, label, current, unityVersion) {
  const list = await pjVersions(name, unityVersion, current);
  if (!list.some(v => v.version !== current)) { toast(tr("No other version of {0} works with this project's Unity.", label)); return ""; }
  const res = await askForm({ cls: "pj-dlg", width: "wide", icon: "package", title: label, detail: name, nameTitle: true, keep: [name], ok: tr("Use this version"),
    blocks: [{ type: "text", tone: "hint", text: tr("Choose the version to install. An older version replaces the current one, and the packages it needs change to match.") },
             { type: "radios", id: "pjVer", cls: "pj-picklist pj-vers", label: tr("Versions"), value: current,
               find: list.length > 12 ? tr("Find a version") : "", findId: "pjVerFind",
               items: list.map(v => ({ value: v.version, label: v.version, tags: [v.version === current && { text: tr("Installed now") },
                                                                                v.pre && { text: tr("Prerelease"), warn: true }].filter(Boolean) })) }] });
  const picked = res.ok ? res.fields.pjVer : "";
  return picked === current ? "" : picked;
}
// What to put in of one product: its .unitypackage files and VPM packages, each with a tick
async function pjProductContents(key) {
  const r = await api(`/api/vpm/product?key=${encodeURIComponent(key)}`);
  const data = await r.json();
  if (!r.ok) { toast(data.error || tr("That product couldn't be read.")); return null; }
  return data;
}
// A project's From your library, with nothing put in from Hoard yet: as the Library reads with nothing to show (issue #283),
// a heading in the middle, what goes there, and Add assets.
const pjNothingYet = () => `<div class="empty pj-empty"><h2>${esc(tr("Nothing from your library in it yet"))}</h2>` +
  `<p>${esc(tr("Add assets you've downloaded, and Hoard puts them in the project, with the packages they need."))}</p>` +
  `<button class="primary" data-pj="addprod">${esc(tr("Add assets"))}</button></div>`;
// ---- Add assets (a project's From your library, and New project's; issue #282): the Downloads page, in
// Select mode for that project, with nothing to do there but Add to project or Cancel. What's chosen goes in as Put in a
// project... puts it; both go back to the project. From the Library page it's Downloads that opens (sessionStorage
// carries what it's for, and a new project's form as far as it's filled in).
const PJPICK = { for: null };   // what's being chosen for: {view: "project", path, name} or {view: "new", name, form}
const PICK_KEY = "hoard-pick-for";
// What's done with products chosen for a project: add them to it.
const PICK_ACTIONS = () => ({ main: [{ label: "Add to project", primary: true, run: list => pickAdd(list) }] });
// Choose products for a project from the Library or Downloads, keeping what's typed in the form.
function pjPickFromDownloads() {
  const f = PJ.form;
  if (PJ.view === "new") {   // (what's typed, as it is now)
    if ($("#pjName")) f.name = $("#pjName").value;
    if ($("#pjWhere")) f.location = $("#pjWhere").value;
  }
  const pick = PJ.view === "new" ? { view: "new", name: f.name.trim() || tr("the new project"), form: f }
    : { view: "project", path: PJ.project.path, name: PJ.project.name };
  if (T.pickHere) return pickStart(pick);
  try { sessionStorage.setItem(PICK_KEY, JSON.stringify(pick)); }
  catch (e) { toast(tr("That can't be done.")); return; }
  navigateApp("/downloads");
}
function pickResume() {   // the Downloads page, opened from the Library page to choose for a project
  let pick = null;
  try { pick = JSON.parse(sessionStorage.getItem(PICK_KEY) || "null"); sessionStorage.removeItem(PICK_KEY); } catch (e) { return; }
  if (pick && (pick.view === "new" ? pick.form && Array.isArray(pick.form.picks) : typeof pick.path === "string")) pickStart(pick);
}
// Start choosing products for a project: Projects closes, and the page shows what's downloaded.
function pickStart(pick) {
  PJPICK.for = pick;
  openProjects(false);
  T.pickHere();   // (what's downloaded: products, not sets)
  setSelecting(true);
}
function pickEnd() {   // back to the project, or to the new one
  const pick = PJPICK.for;
  PJPICK.for = null;
  setSelecting(false);
  if (!pick) return;
  if (pick.view === "new") { PJ.form = pick.form; PJ.view = "new"; }
  else {
    if (!PJ.project || PJ.project.path !== pick.path) PJ.project = { path: pick.path, name: pick.name };
    PJ.view = "project"; PJ.sub = "library";
  }
  openProjects(true);
}
// Add the products chosen to the project (or the new project's form), then stop choosing.
async function pickAdd(list) {
  const pick = PJPICK.for;
  if (pick && await (pick.view === "new" ? pjFormWith(pick.form, list) : pjPutIn(pick, list))) pickEnd();
}   // (nothing could go in, or a question was cancelled: still choosing)
// What to put in of one product, in steps (issue #199): first which of its .unitypackage files and VPM packages, each
// with its size, a variant (PC, Quest) marked, and Select all or none; then, last, the VPM packages it needs. null when
// it's cancelled.
const PJ_VARIANTS = [["Quest", /quest|android/i], ["PC", /(^|[^a-z])pc([^a-z]|$)|windows|desktop/i]];
// Which variant a package's name says it is (PC, Quest...), or "".
const pjVariant = name => (PJ_VARIANTS.find(([, re]) => re.test(name)) || [""])[0];
// Ask which of a product's packages a project needs, then which packages they need: two steps when it needs both.
async function pjChooseContents(product) {
  const many = product.contents.filter(c => c.kind === "unitypackage").length > 1, needs = product.suggested.length > 0;
  // What a package is, how big it is, and the file it's in.
  const kindOf = c => [tr(c.kind === "unitypackage" ? "Unity package" : "VPM package"), c.size && sizeText(c.size), c.member && c.file].filter(Boolean).join(" · ");
  const res = await askForm({ cls: "pj-dlg", width: "wide", icon: "package", title: product.name, nameTitle: true, ok: tr("Put these in"), steps: [
    { label: needs ? tr("Step {0} of {1}: its packages", 1, 2) : tr("Its packages"), blocks: [
      ...(many ? [{ type: "text", tone: "hint", text: tr("It has more than one package. Choose the ones this project needs (just the PC one, say, not every variant).") }] : []),
      { type: "checks", id: "pjContents", cls: "pj-picklist pj-contents", allNone: true, required: true, items: product.contents.map(c => {
        const v = pjVariant(c.member || c.label);
        return { label: c.label, tags: v ? [{ text: v }] : [], sub: kindOf(c), keep: [c.member && c.file], checked: !(many && c.kind === "unitypackage") };
      }) }] },
    ...(needs ? [{ label: tr("Step {0} of {1}: what it needs", 2, 2),
                   blocks: [...pjNeeds(product.suggested, "It needs these too, from their own repositories:"), ...pjAlready(product.already || [])] }] : [])] });
  if (!res.ok) return null;
  const picks = product.contents.filter((c, i) => res.fields.pjContents[i]).map(c =>
    ({ key: product.key, kind: c.kind, file: c.file, member: c.member, label: c.label, product: product.name }));
  const sugg = product.suggested.filter((s, i) => (res.fields.pjSugg || [])[i]);
  return { picks, suggested: sugg };
}
// What products need (/api/vpm/product), as the project stands: what it has already (or New project's form has) isn't
// offered again, only said; and a repository you have that gives a package already is used for it, never added again
// (in_repo), so one added in ALCOM or the Creator Companion under another address isn't added twice.
function pjSplitNeeds(product, have) {
  const keep = [], already = [];
  for (const s of product.suggested || []) (s.in_project != null || (have && have.has(s.package)) ? already : keep).push(s);
  product.suggested = keep;
  product.already = already;
  return product;
}
// The packages products need, each to tick (pjSugg), with where it comes from: as a form's blocks.
const pjNeeds = (list, heading) => list.length ? [{ type: "text", tone: "hint", text: tr(heading) },
  { type: "checks", id: "pjSugg", cls: "pj-picklist", sugg: true, items: list.map(s => ({ label: s.package, checked: true, keep: [s.repo, s.in_repo],
    sub: s.repo && !s.repo_added ? `(${tr("adds the repository {0}", s.repo)})` : s.in_repo ? `(${tr("from {0}", s.in_repo)})` : "" })) }] : [];
// The packages they need that the project has already: as a form's block.
const pjAlready = list => { const names = list.map(s => s.package + (s.in_project ? " " + s.in_project : ""));
  return list.length ? [{ type: "text", tone: "hint", text: tr("Already in the project: {0}.", listed(names)), keep: names }] : []; };
// ---- products into a project from the selection bar and right-click, on both pages: Put in a project..., and New
// project with these... What's put in of each is all its packages, unless it has several to choose from (a PC and a
// Quest one, say), when it asks; what they need (lilToon, Modular Avatar...) comes with a tick to leave it out.
const PROJECT_ACTIONS = () => ({ name: "Projects", items: !featureOn("projects") ? [] : [
  { label: "Put in a project...", run: list => putInProject(list) },
  { label: "New project with these...", run: list => newProjectWith(list) }] });
// {picks, suggested, already (what the project has of what they need), skipped (not downloaded, or no package in it)},
// or null; where: {path} of a project on the list, or {have}: the packages New project's form has
async function pjPicksFor(list, where = {}) {
  const picks = [], suggested = new Map(), already = new Map(), skipped = [];
  for (const a of list) {
    const r = a.tag_key ? await api(`/api/vpm/product?key=${encodeURIComponent(a.tag_key)}${where.path ? "&path=" + encodeURIComponent(where.path) : ""}`) : null;
    const product = r && r.ok ? pjSplitNeeds(await r.json(), where.have) : null;
    if (!product || !product.contents.length) { skipped.push(a.name); continue; }
    for (const s of product.already) already.set(s.package, s);
    let got = { picks: product.contents.map(c => ({ key: product.key, kind: c.kind, file: c.file, member: c.member,
                                                     label: c.label, product: product.name })), suggested: product.suggested };
    if (product.contents.filter(c => c.kind === "unitypackage").length > 1) {
      got = await pjChooseContents(product);
      if (!got) return null;
    }
    picks.push(...got.picks);
    for (const s of got.suggested) suggested.set(s.package, s);
  }
  if (skipped.length) toast(tr("Left out because no Unity package or VPM package is downloaded: {0}.", listed(skipped)));
  return { picks, suggested: [...suggested.values()], already: [...already.values()], skipped };
}
async function pjLoaded() {   // the projects, for the menus (read when Projects hasn't been opened yet)
  if (!PJ.data) {
    const r = await api("/api/vpm", { cache: "no-store" });
    if (r.ok) PJ.data = await r.json();
  }
  return PJ.data;
}
// Put products in a project: choose the project, then what of each goes in.
async function putInProject(list) {
  const d = await pjLoaded();
  const projects = ((d && d.projects) || []).filter(p => p.exists);
  if (!projects.length) {
    toast(tr("No projects yet. New project with these makes one with them in it."));
    return;
  }
  const order = [...projects.filter(p => p.favorite), ...projects.filter(p => !p.favorite)];
  const value = await askChoice({ cls: "pj-dlg", icon: "package", title: tr("Put in a project"),
    groups: [{ title: "", items: order.map(p => ({ value: p.path, name: p.name, sub: [pjKind(p.type), p.unity && "Unity " + p.unity].filter(Boolean).join(" · ") })) }],
    buttons: [{ label: tr("New project with these..."), value: "new" }] });
  if (value === "new") return newProjectWith(list);

  const project = projects.find(p => p.path === value);
  if (project) await pjPutIn(project, list);
}
// These products into a project: what's in each (asked when one has several to choose from), shown before it's put
// in, with what they need from their own repositories ticked to come too. True when it's started.
async function pjPutIn(project, list) {
  const got = await pjPicksFor(list, { path: project.path });
  if (!got || !got.picks.length) return false;
  const ok = await askForm({ cls: "pj-dlg", width: "wide", icon: "package", title: tr("Put these in {0}?", project.name), keep: [project.name], ok: tr("Put them in"),
    blocks: [{ type: "list", cls: "pj-picklist", items: got.picks.map(x => ({ name: x.product, sub: x.label || x.file, subTranslate: false })) },
             ...pjNeeds(got.suggested, "They need these too, from their own repositories:"), ...pjAlready(got.already),
             { type: "text", tone: "hint", text: tr("Nothing already in the project is replaced.") }] });
  if (!ok.ok) return false;
  const sugg = got.suggested.filter((s, i) => (ok.fields.pjSugg || [])[i]);
  const extra = await pjAddSuggested(sugg);
  if (extra.length) await pjShowChanges({ path: project.path, add: extra.map(name => ({ name })) });
  return pjRun("/api/vpm/preload", { path: project.path, picks: got.picks });
}
async function newProjectWith(list) {   // Projects' New project, with these in it (and what they need)
  const d = await pjLoaded();
  if (!d) { toast(tr("Projects couldn't be read just now.")); return; }
  const form = pjNewForm();
  if (!await pjFormWith(form, list)) return;
  PJ.form = form;
  PJ.view = "new";
  openProjects(true);
}
async function pjFormWith(form, list) {   // these products, and what they need, into New project's form
  const got = await pjPicksFor(list, { have: new Set(Object.keys(form.packages)) });
  if (!got || !got.picks.length) return false;
  const extra = await pjAddSuggested(got.suggested);
  form.picks.push(...got.picks);
  for (const n of extra) form.packages[n] = form.packages[n] || "*";
  return true;
}
async function pjAddSuggested(list) {   // a tool's repository, added first when you don't have it yet
  const names = [];
  for (const s of list) {
    if (s.repo && !s.repo_added) {
      const r = await apiPost("/api/vpm/repos/add", { url: s.repo });
      if (!r.ok && !/already/i.test(r.data.error || "")) { toast(r.data.error || tr("That repository couldn't be added.")); continue; }
    }
    names.push(s.package);
  }
  return names;
}
// Show what a change to a project would do, and ask. False when it's cancelled or can't be done.
async function pjShowChanges(body) {
  const r = await apiPost("/api/vpm/preview", body);
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return false; }
  const c = r.data;
  if (!c.install.length && !c.remove.length) { toast(tr("Nothing needs changing.")); return false; }
  const res = await askForm({ cls: "pj-dlg", width: "wide", icon: "package", title: tr("These changes will be made"), ok: tr("Make the changes"), blocks: [
    ...(c.open_in_unity ? [{ type: "text", tone: "warn", text: tr("Unity has this project open. Close it first if you can.") }] : []),
    ...(c.install.length ? [{ type: "heading", text: tr("Installed") },
      { type: "list", cls: "pj-picklist", items: c.install.map(x => ({ name: x.label, sub: `${x.version} · ${x.from}`, subTranslate: false })) }] : []),
    ...(c.remove.length ? [{ type: "heading", text: tr("Removed") },
      { type: "list", cls: "pj-picklist", items: c.remove.map(x => ({ name: x.name, sub: tr(PJ_WHY[x.reason] || "") })) }] : []),
    ...(c.conflicts.length ? [{ type: "text", tone: "warn", text: tr("Not every package's needs can be met at once:") },
      { type: "list", cls: "pj-picklist", items: c.conflicts.map(x => ({ name: x.name + (x.with.length ? " ← " + x.with.filter(Boolean).join(", ") : "") })) },
      ...(c.conflicts.some(x => x.unlocked.length) ? [{ type: "text", tone: "hint", text: tr("A package the project had of its own, with the same name, is replaced.") }] : [])] : []),
    ...(c.legacy.length ? [{ type: "text", text: tr("Old files these packages replace, which will be deleted:") },
      { type: "list", cls: "pj-picklist", items: c.legacy.map(x => ({ name: x })) }] : [])] });
  if (!res.ok) return false;
  return pjRun("/api/vpm/apply", body);
}
async function pjRun(url, body) {   // a task: started (or waiting its turn), and the project shown again when it's done
  const r = await apiPost(url, body);
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return false; }
  toast(tr(r.data.queued ? "It waits its turn after Projects' task that's running now." : "Started. It shows at the top of Projects, and in Tasks."));
  PJ.ran = true;
  pjWatch();
  return true;
}
// While Projects' own lane has a task running or waiting: shown at the top of Projects; then Projects is read again
async function pjWatch() {
  if (PJ.watching) return;
  PJ.watching = true;
  let changed = false;
  try {
    for (let n = 0; n < 7200; n++) {
      const st = await (await api("/api/status", { cache: "no-store" })).json(), j = st.project_job || {};
      PJ.job = j;
      pjShowJob();
      if (!j.running && !(j.queue || []).length) break;
      changed = true;
      await new Promise(res => setTimeout(res, 500));   // (a short task's end seen soon after it: issue #476)
    }
  } catch (e) { /* the next look shows it */ }
  PJ.watching = false;
  if ((changed || PJ.ran) && !$("#projectsWin").hidden) { PJ.ran = false; PJ.pkgs = null; loadProjects(); }
}
/* ---------- source control (issues #296 to #299): a project's Git, in its Source control tab. Hoard runs the Git you
   have, one named action at a time; each button says what it changes (your files, your history here, or a repository
   online), and a task that talks to a remote runs as Projects' tasks do (Stop stops it). */
const PJG = { for: "", data: null, loading: false, pick: new Set(), diff: null, commits: null, ref: "", refFiles: null, msg: "" };
// Read a project's source control (again: Git looked for again, after it's installed), then draw it.
async function pjGitLoad(path, again = false) {
  if (PJG.loading) return;
  PJG.loading = true;
  try {
    const r = await api(`/api/vpm/git?path=${encodeURIComponent(path)}${again ? "&again=1" : ""}`, { cache: "no-store" });
    const d = await r.json().catch(() => ({}));
    if (PJG.for !== path) Object.assign(PJG, { pick: new Set(), diff: null, commits: null, ref: "", refFiles: null, msg: "" });
    PJG.for = path;
    PJG.data = r.ok ? d : { state: "error", error: d.error || tr("That can't be read.") };
    const there = new Set((PJG.data.files || []).map(f => f.path));
    for (const f of [...PJG.pick]) if (!there.has(f)) PJG.pick.delete(f);
    if (PJG.diff && !PJG.diff.ref && !there.has(PJG.diff.path)) PJG.diff = null;
  } finally { PJG.loading = false; }
  if (PJ.view === "project" && PJ.sub === "git") drawProjects();
}
// What one file's state is, in words: staged, not staged, new, in conflict.
function pjGitFileState(f) {
  if (f.conflict) return tr("In conflict");
  if (f.untracked) return tr("New, not staged");
  const what = { M: tr("Changed"), A: tr("Added"), D: tr("Deleted"), R: tr("Renamed"), C: tr("Copied"), T: tr("Changed") };
  const parts = [];
  if (f.staged) parts.push(tr("{0}, staged", what[f.x] || tr("Changed")));
  if (f.unstaged) parts.push(tr("{0}, not staged", what[f.y] || tr("Changed")));
  return parts.join(" · ");
}
// A file's changes, as Git shows them: lines added and taken out, or what a binary file is.
function pjGitDiffHTML() {
  const d = PJG.diff;
  if (!d) return "";
  const head = `<div class="pj-diff-head"><b translate="no">${esc(d.path)}</b><button class="ghost sm" data-pj="gitdiffclose">${esc(tr("Close"))}</button></div>`;
  if (!d.data) return `<div class="pj-diff">${head}<p class="none">${esc(tr("Reading its changes..."))}</p></div>`;
  const x = d.data;
  if (x.error) return `<div class="pj-diff">${head}<p class="pj-warn">${esc(x.error)}</p></div>`;
  if (x.binary) return `<div class="pj-diff">${head}<p class="none">${esc(tr(x.size != null ? "A binary file ({0}): Git doesn't show its changes line by line." : "A binary file: Git doesn't show its changes line by line.", x.size != null ? sizeText(x.size) : ""))}</p></div>`;
  if (x.folder) return `<div class="pj-diff">${head}<p class="none">${esc(tr("A new folder, with:"))}</p><pre class="pj-diff-text" translate="no">${esc(x.folder.join("\n"))}</pre></div>`;
  // (Git's own header lines left out: the file's name is above)
  const shown = x.text.replace(/\n$/, "").split("\n").filter(l => !/^(diff --git |index |--- |\+\+\+ |new file mode |deleted file mode |similarity index |rename (from|to) )/.test(l));
  const lines = shown.map(l => `<span class="${l.startsWith("+") ? "add" : l.startsWith("-") ? "del" : l.startsWith("@@") ? "hunk" : ""}">${esc(l) || " "}</span>`).join("");
  return `<div class="pj-diff">${head}<p class="muted">${esc(tr("{0} lines added, {1} taken out", x.added, x.removed))}</p>` +
    `<pre class="pj-diff-text" translate="no">${lines}</pre>${x.truncated ? `<p class="none">${esc(tr("Only the first part is shown."))}</p>` : ""}</div>`;
}
// Show one file's changes: in what's staged, in what isn't, or in a commit.
async function pjGitDiff(path, file, staged, ref) {
  PJG.diff = { path: file, staged, ref, data: null };
  drawProjects();
  const q = `path=${encodeURIComponent(path)}&file=${encodeURIComponent(file)}${staged ? "&staged=1" : ""}${ref ? `&ref=${encodeURIComponent(ref)}` : ""}`;
  const r = await api(`/api/vpm/git/diff?${q}`, { cache: "no-store" });
  const d = await r.json().catch(() => ({}));
  if (PJG.diff && PJG.diff.path === file) { PJG.diff.data = r.ok ? d : { error: d.error || tr("That can't be read.") }; drawProjects(); }
}
// The Source control tab: Git missing, a project not set up, or a repository's branch, changes, commits and remotes.
function pjGitHTML(p) {
  const guide = `<details class="pj-git-guide"><summary>${esc(tr("New to source control?"))}</summary>` +
    `<p>${esc(tr("Git keeps checkpoints of your project on this computer. A commit saves a checkpoint. Saving files in Unity doesn't make one on its own."))}</p>` +
    `<ol><li>${esc(tr("Look over Changes and choose the files to include in the next checkpoint."))}</li>` +
    `<li>${esc(tr("Stage gets those files ready for the next commit. Unstage takes them back out and keeps your edits."))}</li>` +
    `<li>${esc(tr("Write a short message, then choose Commit to save the staged files in your local history."))}</li></ol>` +
    `<p>${esc(tr("A branch is a separate line of checkpoints. Switching branches can change the files in your project."))}</p>` +
    `<p>${esc(tr("A remote is another copy of the repository. Fetch checks it for new checkpoints, Pull brings them into your files, and Push sends your committed checkpoints to it. Edits you haven't committed aren't pushed."))}</p>` +
    `<p>${esc(tr("Git only keeps files you've committed, so use project backups too for a separate copy you can restore from."))}</p></details>`;
  return guide + pjGitBody(p);
}
// Draw source-control status, actions and beginner guidance for this project.
function pjGitBody(p) {
  const g = PJG.for === p.path ? PJG.data : null;
  if (!g) { pjGitLoad(p.path); return `<p class="none">${esc(tr("Reading its source control..."))}</p>`; }
  // A link to a site (Git's, Git LFS's), opened in your browser.
  const link = (href, text) => `<a href="${esc(safeUrl(href))}" target="_blank" rel="noopener noreferrer">${esc(text)}<span class="visually-hidden"> ${esc(tr("(opens in your browser)"))}</span></a>`;
  const missing = g.state === "missing";
  if (missing || g.state === "old") {
    return `<div class="pj-git-none"><h4>${esc(tr(missing ? "Git isn't installed" : "This Git is too old"))}</h4>` +
      `<p>${esc(tr(missing ? "Hoard uses the Git installed on your computer to keep a project's history: what changed and when. Get Git, then check again." : "Hoard needs Git 2.28 or newer. Get a newer one, then check again."))}</p>` +
      `<div class="row">${link(g.git.get, tr("Get Git"))}<button class="ghost sm" data-pj="gitagain">${esc(tr("Check again"))}</button></div></div>`;
  }
  if (g.state === "error") return `<p class="pj-warn">${esc(g.error)}</p><div class="row"><button class="ghost sm" data-pj="gitagain">${esc(tr("Check again"))}</button></div>`;
  if (g.state === "untrusted") {   // its own settings run programs: shown, and Git not used here until you trust them
    const items = (g.concerns || []).map(c => `<li><b translate="no">${esc(c.kind === "hook" ? tr("Hook: {0}", c.name) : c.name)}</b>` +
      `<pre class="pj-diff-text pj-plan" translate="no">${esc(c.value)}</pre></li>`).join("");
    return `<div class="pj-git-none"><h4>${esc(tr("Its Git settings run programs"))}</h4>` +
      `<p>${esc(tr("This project's own Git settings have Git run these programs. A project made by someone else can carry settings like these, so Hoard doesn't use Git here until you've looked at them and trust them."))}</p>` +
      `<ul class="pj-plan-list pj-git-concerns">${items}</ul>` +
      `<div class="row"><button class="ghost sm" data-pj="gittrust">${esc(tr("Trust them..."))}</button>` +
      `<button class="ghost sm" data-pj="gitagain">${esc(tr("Check again"))}</button></div></div>`;
  }
  if (g.state === "none") {
    return `<div class="pj-git-none"><h4>${esc(tr("Not set up"))}</h4>` +
      `<p>${esc(tr("Git keeps the project's history on this computer: what changed and when, so you can look back or go back. It doesn't need an account. Putting it online (GitHub, GitLab...) is up to you, later."))}</p>` +
      (g.parent ? `<p class="pj-warn">${esc(tr("This project is inside another Git repository ({0}).", g.parent))}</p>` : "") +
      `<div class="row"><button class="primary sm" data-pj="gitsetup">${esc(tr("Set up Git..."))}</button>` +
      `<button class="ghost sm" data-pj="gitagain">${esc(tr("Check again"))}</button></div></div>`;
  }
  const files = g.files || [], picked = files.filter(f => PJG.pick.has(f.path));
  const remote = (g.remotes || [])[0];
  const warn = [
    g.open_in_unity && tr("Unity has this project open, so what's shown can change as it saves. Switching branches and pulling wait until it's closed."),
    g.lfs && g.lfs.used && !g.lfs.installed && tr("This project uses Git LFS for its big files, but Git LFS isn't installed. Get it before you pull or push."),
    g.worktree && tr("This folder is a worktree of another repository, so commits here belong to that repository too."),
  ].filter(Boolean).map(t => `<p class="pj-warn">${esc(t)}${t.includes("Git LFS") ? " " + link(g.lfs.get, tr("Get Git LFS")) : ""}</p>`).join("");
  const head = `<div class="pj-git-head">` +
    `<label class="pj-git-branch">${esc(tr("Branch"))} <select id="pjGitBranch" aria-label="${esc(tr("Branch"))}">` +
      (g.detached ? `<option value="" selected>${esc(tr("(no branch)"))}</option>` : "") +
      (g.branches || []).map(b => `<option value="${esc(b.name)}"${b.current ? " selected" : ""} translate="no">${esc(b.name)}</option>`).join("") +
      (!(g.branches || []).length && g.branch ? `<option selected translate="no">${esc(g.branch)}</option>` : "") +
      `<option value="+" data-new>${esc(tr("New branch..."))}</option></select></label>` +
    `<span class="pj-git-sync">${g.upstream ? esc(tr("{0}: {1} ahead, {2} behind", g.upstream, g.ahead, g.behind)) : esc(tr(remote ? "Not linked to a branch on {0} yet" : "Only on this computer", remote ? remote.name : ""))}</span>` +
    (g.last ? `<span class="pj-git-last">${esc(tr("Last commit: {0}", g.last.subject))} · ${esc(g.last.author)} · ${esc(ago(g.last.when))}</span>` : `<span class="pj-git-last">${esc(tr("No commits yet"))}</span>`) +
    `<span class="row">` + (remote ? `<button class="ghost sm" data-pj="gitsync" data-op="fetch" title="${esc(tr("Only looks: it changes nothing here"))}">${esc(tr("Fetch"))}</button>` +
      `<button class="ghost sm" data-pj="gitsync" data-op="pull" title="${esc(tr("Brings the remote's commits into your branch and your files"))}">${esc(tr("Pull"))}</button>` +
      `<button class="ghost sm" data-pj="gitsync" data-op="push" title="${esc(tr("Sends your commits to {0}", remote.name))}">${esc(tr("Push"))}</button>` : "") +
      `<button class="ghost sm" data-pj="gitapp">${esc(tr(g.app ? "Open in your Git app" : "Choose your Git app..."))}</button>` +
      `<button class="ghost sm" data-pj="gitreload" title="${esc(tr("Reads the project's changes again (Unity may have saved some since)"))}">${esc(tr("Look again"))}</button></span></div>`;
  const conflicts = g.state === "conflicts" || g.merging ? `<div class="pj-git-conflict"><h4>${esc(tr("Conflicts"))}</h4>` +
    `<p>${esc(tr("Some files changed both here and on the remote. Sort them out in your Git app (or Unity), stage them and commit. Or give up the merge, and your files go back to how they were before the pull."))}</p>` +
    `<div class="row"><button class="ghost sm" data-pj="gitapp">${esc(tr("Open in your Git app"))}</button><button class="ghost sm danger" data-pj="gitabort">${esc(tr("Abort the merge..."))}</button></div></div>` : "";
  const ignore = (g.ignore_missing || []).length ? `<p class="pj-note">${esc(tr("Some of what's installed since it was set up isn't in its ignore rules yet."))} ` +
    `<button class="linkish" data-pj="gitignore">${esc(tr("Add them..."))}</button></p>` : "";
  const list = files.length ? `<ul class="pj-git-files">${files.map(f => `<li class="${f.conflict ? "conflict" : ""}">` +
      `<input type="checkbox" data-gitpick value="${esc(f.path)}"${PJG.pick.has(f.path) ? " checked" : ""} aria-label="${esc(tr("Choose {0}", f.path))}">` +
      `<span class="pj-git-path" translate="no">${f.from ? `${esc(f.from)} → ` : ""}${esc(f.path)}</span>` +
      `<span class="pj-git-state">${esc(pjGitFileState(f))}</span>` +
      (f.staged ? `<button class="linkish" data-pj="gitdiff" data-file="${esc(f.path)}" data-staged="1">${esc(tr("Staged changes"))}</button>` : "") +
      (f.unstaged ? `<button class="linkish" data-pj="gitdiff" data-file="${esc(f.path)}">${esc(tr(f.untracked ? "See it" : "Changes"))}</button>` : "") +
      `</li>`).join("")}</ul>${g.more ? `<p class="none">${esc(tr("And {0} more.", g.more))}</p>` : ""}`
    : `<p class="none">${esc(tr("No changes. Everything is committed."))}</p>`;
  const changes = `<h4>${esc(tr("Changes"))} <span class="n">${files.length}</span></h4>` +
    (files.length ? `<div class="row"><label class="check"><input type="checkbox" data-gitall${picked.length === files.length ? " checked" : ""}> ${esc(tr("Choose all"))}</label>` +
      `<button class="ghost sm" data-pj="gitstage"${picked.some(f => f.unstaged) ? "" : " disabled"} title="${esc(tr("Puts the chosen files in the next commit (nothing else is staged)"))}">${esc(tr("Stage"))}</button>` +
      `<button class="ghost sm" data-pj="gitunstage"${picked.some(f => f.staged) ? "" : " disabled"} title="${esc(tr("Takes them out of the next commit, keeping their changes"))}">${esc(tr("Unstage"))}</button></div>` : "") +
    list + pjGitDiffHTML();
  const who = g.identity || {};
  const commitBox = `<h4>${esc(tr("Commit"))}</h4>` + (!who.name || !who.email
    ? `<p>${esc(tr("Git needs a name and email to sign this project's commits with (they're in each commit, and seen by anyone you share it with)."))}</p>` +
      `<div class="row"><input id="pjGitName" placeholder="${esc(tr("Name"))}" aria-label="${esc(tr("Name"))}" value="${esc(who.name || "")}">` +
      `<input id="pjGitEmail" type="email" placeholder="${esc(tr("Email"))}" aria-label="${esc(tr("Email"))}" value="${esc(who.email || "")}">` +
      `<button class="ghost sm" data-pj="gitwho">${esc(tr("Save"))}</button></div>` : "") +
    `<textarea id="pjGitMsg" rows="2" maxlength="10000" placeholder="${esc(tr("What changed, in a few words"))}" aria-label="${esc(tr("Commit message"))}">${esc(PJG.msg)}</textarea>` +
    `<div class="row"><button class="primary sm" data-pj="gitcommit"${g.counts && g.counts.staged ? "" : " disabled"} title="${esc(tr("Saves what's staged in the project's history, on this computer"))}">` +
      `${esc(tr(g.counts && g.counts.staged ? (g.counts.staged === 1 ? "Commit 1 file" : "Commit {0} files") : "Commit", g.counts ? g.counts.staged : 0))}</button></div>`;
  const history = `<h4>${esc(tr("History"))}</h4>` + (PJG.commits == null
    ? `<div class="row"><button class="ghost sm" data-pj="githistory">${esc(tr("Show the history"))}</button></div>`
    : PJG.commits.length ? `<ul class="pj-git-log">${PJG.commits.map(c => `<li${PJG.ref === c.hash ? ' class="on"' : ""}>` +
        `<button class="linkish" data-pj="gitref" data-ref="${esc(c.hash)}" translate="no">${esc(c.subject)}</button>` +
        `<span class="muted"><code translate="no">${esc(c.short)}</code> · ${esc(c.author)} · ${esc(ago(c.when))}${c.refs ? ` · <span translate="no">${esc(c.refs)}</span>` : ""}</span>` +
        (PJG.ref === c.hash && PJG.refFiles ? `<ul class="pj-git-cfiles">${PJG.refFiles.map(f => `<li><span class="pj-git-st">${esc(f.status)}</span>` +
          `<button class="linkish" data-pj="gitdiff" data-file="${esc(f.path)}" data-ref="${esc(c.hash)}" translate="no">${esc(f.path)}</button></li>`).join("")}</ul>` : "") +
        `</li>`).join("")}</ul>` +
      (PJG.commits.length % 50 === 0 ? `<div class="row"><button class="ghost sm" data-pj="githistory" data-more="1">${esc(tr("Older commits"))}</button></div>` : "")
    : `<p class="none">${esc(tr("No commits yet."))}</p>`);
  const remotes = `<h4>${esc(tr("Remotes"))}</h4>` +
    `<p class="hint">${esc(tr("A repository online to sync with: GitHub, GitLab, Gitea or your own. Git handles signing in itself (with Git Credential Manager or your SSH key), so Hoard keeps no Git passwords."))}</p>` +
    ((g.remotes || []).length ? `<ul class="pj-git-remotes">${g.remotes.map(r => `<li data-remote="${esc(r.name)}"><b translate="no">${esc(r.name)}</b> <span translate="no">${esc(r.url)}</span>` +
      `<button class="ghost sm" data-pj="gitremote" data-act="set">${esc(tr("Change..."))}</button>` +
      `<button class="ghost sm" data-pj="gitremote" data-act="remove">${esc(tr("Remove"))}</button></li>`).join("")}</ul>` : "") +
    `<div class="row"><button class="ghost sm" data-pj="gitremote" data-act="add">${esc(tr("Add a remote..."))}</button></div>`;
  const others = (g.branches || []).filter(b => !b.current);
  const branchList = others.length ? `<h4>${esc(tr("Other branches"))}</h4><ul class="pj-git-remotes">${others.map(b => `<li data-branch="${esc(b.name)}"><b translate="no">${esc(b.name)}</b>` +
    (b.track ? ` <span class="muted" translate="no">${esc(b.track)}</span>` : "") +
    `<button class="ghost sm" data-pj="gitbranch" data-act="switch">${esc(tr("Switch to it"))}</button>` +
    `<button class="ghost sm" data-pj="gitbranch" data-act="delete">${esc(tr("Delete"))}</button></li>`).join("")}</ul>` : "";
  return `<div class="pj-git">${warn}${head}${conflicts}${ignore}${changes}${commitBox}${history}${remotes}${branchList}</div>`;
}
// What the Source control tab's buttons do.
async function pjGitAct(act, b, path) {
  // A change made, answered: said if it failed, and the tab read again either way.
  const done = async (r, said) => { if (!r.ok) toast(r.data.error || tr("That can't be done.")); else if (said) toast(said); await pjGitLoad(path); return r.ok; };
  if (act === "gitclone") {   // a project from a Git address: copied into your projects folder, then on the list
    const where = (PJ.data.settings || {}).projects_folder || "";
    const res = await askForm({ cls: "pj-dlg", icon: "git", title: tr("Get a project from a Git address"), ok: tr("Get it"),
      detail: tr("Copies the repository, its files and history, into a new folder, and puts it on the list. Opening it in Unity lets the VPM resolver restore its packages."),
      blocks: [{ type: "field", id: "pjCloneUrl", label: tr("Address"), placeholder: "https://github.com/you/project.git", max: 2000 },
               { type: "field", id: "pjCloneName", label: tr("Its folder's name"), max: 255 },
               { type: "text", tone: "hint", text: tr("In {0}", where), keep: [where] }] });
    if (!res.ok) return;
    const url = res.fields.pjCloneUrl.trim();
    const name = res.fields.pjCloneName.trim() || url.replace(/[\\/]+$/, "").split(/[\\/:]/).pop().replace(/\.git$/, "");
    if (!url) return;
    return pjRun("/api/vpm/git/clone", { url, name, location: where });
  }
  if (act === "gitagain") return pjGitLoad(path, true);
  if (act === "gittrust") {
    if (!await ask(tr("Trust these Git settings? Git runs those programs whenever it works in this project. Only trust a project when you know where it came from."), tr("Trust them"))) return;
    return done(await apiPost("/api/vpm/git/trust", { path }), tr("Trusted. Hoard asks again if they change."));
  }
  if (act === "gitreload") return pjGitLoad(path);
  if (act === "gitsetup") {
    const r = await api(`/api/vpm/git/plan?path=${encodeURIComponent(path)}`, { cache: "no-store" });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { toast(d.error || tr("That can't be done.")); return; }
    const parent = d.where && d.where.parent;
    const files = d.plan.flatMap(f => [{ type: "text", strong: true, text: `${f.path}: ${tr(f.exists ? "these lines are added at its end (it's never replaced):" : "a new file, with:")}`, keep: [f.path] },
                                       { type: "pre", cls: "pj-diff-text pj-plan", text: f.exists ? f.add.join("\n") : f.text }]);
    const res = await askForm({ cls: "pj-dlg", width: "wide", icon: "git", title: tr("Set up Git for {0}?", pjNamed(path)), keep: [pjNamed(path), parent], ok: tr("Set up Git"), blocks: [
      { type: "text", text: tr("It only changes the project's folder. Its ignore rules are written first, then Git starts keeping its history there. Nothing is committed yet, and nothing goes online.") },
      { type: "text", text: tr("Kept: the project's own files, as VRChat recommends. Left out: what Unity makes again, and the VPM packages the resolver restores when the project is opened in Unity.") },
      { type: "columns", cls: "pj-plan-cols", cols: [{ heading: tr("Kept, for example"), items: d.examples.kept, none: tr("None here.") },
                                                   { heading: tr("Left out, for example"), items: d.examples.left_out, none: tr("None here.") }] },
      ...(files.length ? files : [{ type: "text", text: tr("Its ignore rules have everything already.") }]),
      { type: "text", tone: "hint", text: tr("A copy made from Git (on another computer, say) opens without its VPM packages, and Unity's resolver offers to restore them.") },
      ...(parent ? [{ type: "text", tone: "warn", text: tr("This project is inside another Git repository ({0}), so it would have its own repository inside that one.", parent) },
                    { type: "check", id: "pjGitNested", label: tr("Set it up inside that repository anyway") }] : [])] });
    if (!res.ok) return;
    const nested = !!(parent && res.fields.pjGitNested);
    if (parent && !nested) { toast(tr("It's inside another repository. Tick the box to set it up anyway.")); return; }
    return done(await apiPost("/api/vpm/git/init", { path, nested }), tr("Git is set up. First choose what to commit, then Stage it."));
  }
  if (act === "gitignore") {
    const r = await api(`/api/vpm/git/plan?path=${encodeURIComponent(path)}`, { cache: "no-store" });
    const d = await r.json().catch(() => ({ plan: [] }));
    const res = await askForm({ cls: "pj-dlg", width: "wide", icon: "git", title: tr("Add these to its ignore rules?"), ok: tr("Add them"),
      blocks: d.plan.flatMap(f => [{ type: "text", strong: true, text: f.path, translate: false },
                                   { type: "pre", cls: "pj-diff-text pj-plan", text: f.add.join("\n") }]) });
    return res.ok ? done(await apiPost("/api/vpm/git/ignore", { path })) : undefined;
  }
  if (act === "gitstage" || act === "gitunstage") {
    const files = (PJG.data.files || []).filter(f => PJG.pick.has(f.path) && (act === "gitstage" ? f.unstaged : f.staged)).map(f => f.path);
    if (!files.length) return;
    const r = await apiPost(`/api/vpm/git/${act.slice(3)}`, { path, files });
    if (r.ok) PJG.pick.clear();
    return done(r);
  }
  if (act === "gitdiff") return pjGitDiff(path, b.dataset.file, b.dataset.staged === "1", b.dataset.ref || "");
  if (act === "gitdiffclose") { PJG.diff = null; return drawProjects(); }
  if (act === "gitwho") return done(await apiPost("/api/vpm/git/identity", { path, name: $("#pjGitName").value, email: $("#pjGitEmail").value }));
  if (act === "gitcommit") {
    const message = $("#pjGitMsg").value;
    if (g_unityOpen() && !await ask(tr("Unity has this project open, and may still be saving. Commit what's staged now?"), tr("Commit"))) return;
    const r = await apiPost("/api/vpm/git/commit", { path, message });
    if (r.ok) { PJG.commits = null; PJG.diff = null; PJG.msg = ""; }
    return done(r, r.ok ? tr("Committed: {0}", r.data.commit.subject) : "");
  }
  if (act === "githistory") {
    const skip = b.dataset.more ? (PJG.commits || []).length : 0;
    const r = await api(`/api/vpm/git/history?path=${encodeURIComponent(path)}&skip=${skip}`, { cache: "no-store" });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { toast(d.error || tr("That can't be read.")); return; }
    PJG.commits = skip ? [...(PJG.commits || []), ...d.commits] : d.commits;
    return drawProjects();
  }
  if (act === "gitref") {
    if (PJG.ref === b.dataset.ref) { PJG.ref = ""; PJG.refFiles = null; return drawProjects(); }
    const r = await api(`/api/vpm/git/files?path=${encodeURIComponent(path)}&ref=${encodeURIComponent(b.dataset.ref)}`, { cache: "no-store" });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) { toast(d.error || tr("That can't be read.")); return; }
    PJG.ref = b.dataset.ref; PJG.refFiles = d.files;
    return drawProjects();
  }
  if (act === "gitsync") {
    const op = b.dataset.op;
    if (op === "pull" && g_unityOpen()) { toast(tr("Unity has this project open. Close it before you pull, so nothing it's using changes underneath it.")); return; }
    if (op === "push" && !await ask(tr("Send this branch's commits to {0}? Anyone who can see that repository sees them.", (PJG.data.remotes[0] || {}).name || ""), tr("Push"))) return;
    return pjRun("/api/vpm/git/sync", { path, op });
  }
  if (act === "gitremote") {
    const row = b.closest("[data-remote]"), name = row ? row.dataset.remote : "";
    if (b.dataset.act === "remove") {
      if (!await ask(tr("Remove the remote {0}? The repository online is left as it is; this project just stops syncing with it.", name), tr("Remove"))) return;
      return done(await apiPost("/api/vpm/git/remote", { path, action: "remove", name }));
    }
    const named = name || (await askName("Name the remote (origin, usually)", (PJG.data.remotes || []).length ? "" : "origin", { max: 40 }) || "").trim();
    if (!named) return;
    const url = (await askName("The repository's address (https://... or git@...), without a password or token in it", row ? row.querySelector("span").textContent : "", { max: 2000 }) || "").trim();
    if (!url) return;
    return done(await apiPost("/api/vpm/git/remote", { path, action: b.dataset.act, name: named, url }));
  }
  if (act === "gitbranch") {
    const name = b.closest("[data-branch]").dataset.branch;
    if (b.dataset.act === "delete" && !await ask(tr("Delete the branch {0}? Only a branch whose commits are on another one can be deleted.", name), tr("Delete"))) return;
    const r = await apiPost("/api/vpm/git/branch", { path, action: b.dataset.act, name });
    if (r.ok) PJG.commits = null;
    return done(r);
  }
  if (act === "gitabort") {
    if (!await ask(tr("Give up the merge? Your files go back to how they were before the pull."), tr("Abort the merge"))) return;
    return done(await apiPost("/api/vpm/git/abort", { path }));
  }
  if (act === "gitapp") {
    if (PJG.data.app) { const r = await apiPost("/api/vpm/git/open-app", { path }); if (!r.ok) toast(r.data.error || tr("That app couldn't be started.")); return; }
    let app = "";
    if (canPick()) {
      const r = await apiPost("/api/pick", { kind: "file" });
      if (!r.ok) { toast(r.data.error || tr("The picker didn't open. Type the path instead.")); return; }
      app = r.data.path || "";
    } else app = (await askName("Your Git app's program (its full path: GitHub Desktop, Fork, SourceTree...)", "", { max: 1000 }) || "").trim();
    if (!app) return;
    return done(await apiPost("/api/vpm/git/app", { app }), tr("Chosen. Open in your Git app now opens the project there."));
  }
}
// Whether Unity has the project shown open (as its source control last read).
const g_unityOpen = () => !!(PJG.data && PJG.data.open_in_unity);
// A branch chosen, or a new one named, in the Source control tab.
async function pjGitBranchChosen(sel, path) {
  const now = (PJG.data.branches || []).find(b => b.current);
  if (sel.selectedOptions[0].hasAttribute("data-new")) {
    const name = (await askName("Name the new branch (it starts from where you are now)", "", { max: 100 }) || "").trim();
    sel.value = now ? now.name : "";
    if (!name) return;
    const r = await apiPost("/api/vpm/git/branch", { path, action: "new", name });
    if (!r.ok) toast(r.data.error || tr("That can't be done."));
    return pjGitLoad(path);
  }
  if (now && sel.value === now.name) return;
  const r = await apiPost("/api/vpm/git/branch", { path, action: "switch", name: sel.value });
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); sel.value = now ? now.name : ""; return; }
  PJG.commits = null;
  return pjGitLoad(path);
}
// A repository's headers, typed one per line as "Name: value".
function pjHeaders(text) {
  const out = {};
  for (const line of String(text || "").split("\n")) {
    const at = line.indexOf(":");
    if (at > 0) out[line.slice(0, at).trim()] = line.slice(at + 1).trim();
  }
  return out;
}
// Whether a listed project has a Git repository of its own (as Projects' list says).
const pjGitOf = path => !!((PJ.data && PJ.data.projects || []).find(p => p.path === path) || PJ.project || {}).git;
let afterSetMade = null;   // set by a page that shows sets, to show the new one
// Do what one of Projects' buttons says.
async function pjAct(b) {
  const b0 = b, act = b.dataset.pj, row = b.closest("[data-path]"), path = row ? row.dataset.path : (PJ.project || {}).path;
  if (act.startsWith("git")) return pjGitAct(act, b, path);   // (the Source control tab)
  const f = PJ.form;
  if (act === "back") { PJ.view = "list"; PJ.project = null; return loadProjects(); }
  if (act === "new") { PJ.form = pjNewForm(); PJ.view = "new"; PJ.pick.clear(); return drawProjects(); }
  if (act === "sub") { PJ.sub = b.dataset.sub; return drawProjects(); }   // a project's tab
  if (act === "backnew") { PJ.view = "new"; return drawProjects(); }
  if (act === "stopjob") {
    const r = await apiPost("/api/cancel", { lane: "projects" });
    if (r.ok && r.data.ok) toast(tr("Stopping. Anything it was changing is put back as it was."));
    return;
  }
  if (act === "repos" || act === "settings" || act === "logs") { PJ.view = act; return drawProjects(); }
  if (act === "logfollow") {
    PJLOG.follow = !PJLOG.follow;
    b.setAttribute("aria-pressed", String(PJLOG.follow));
    if (PJLOG.follow) pjLogRows();
    return;
  }
  if (act === "showitem") {
    const item = T.byId(b.dataset.id);
    if (!item) return;
    openProjects(false);
    showDetail(item);
    return;
  }
  if (act === "logfolder") {
    const r = await apiPost("/api/open-logs");
    toast(r.ok ? tr("Opened the logs folder.") : (r.data.error || tr("The logs folder didn't open.")));
    return;
  }
  if (act === "backups") { PJ.backups = null; PJ.view = "backups"; drawProjects(); if (await pjLoadBackups()) drawProjects(); return; }
  if (act === "bkopen") { const r = await apiPost("/api/vpm/backups/show", {}); if (!r.ok) toast(r.data.error || tr("That folder couldn't be opened.")); return; }
  if (act === "bkdelold" || act === "bkmoveold") {
    const old = (PJ.backups.backups || []).filter(x => x.old).map(x => x.path);
    return act === "bkdelold" ? pjBackupsDelete(old) : pjBackupsMove(old);
  }
  if (act === "bkproject") {   // a new project from this backup (#386)
    const k = PJ.backups || {}, b = [...(k.backups || []), ...(k.moved || [])].find(x => x.path === b0.dataset.backup);
    return b ? pjFromBackup(b) : undefined;
  }
  if (act === "bkdel" || act === "bkmove") {
    const chosen = [...document.querySelectorAll("#projectsBody .pj-bkpick:checked")].map(x => x.value);
    return act === "bkdel" ? pjBackupsDelete(chosen) : pjBackupsMove(chosen);
  }
  if (act === "manage") { PJ.sub = "packages"; PJ.pick.clear(); return openProject(path); }
  if (act === "report") { PJ.report = PJ.reports.find(x => x.id === row.dataset.report); PJ.view = "report"; return drawProjects(); }
  if (act === "list") {   // a project Hoard for Unity reported, onto the shared list
    const r = await apiPost("/api/vpm/add-project", { path });
    if (!r.ok) { toast(r.data.error || tr("That folder isn't a Unity project.")); return; }
    PJ.report = null; PJ.view = "list";
    await loadProjects();
    return openProject(path);
  }
  if (act === "forgetreport") {
    const name = (row.querySelector("b") || {}).textContent || "";
    if (!await ask(tr("Forget {0}? It'll come back the next time you open it in Unity with Hoard's window open.", name), tr("Forget"))) return;
    await apiPost("/api/projects/forget", { id: row.dataset.report });
    return loadProjects();
  }
  if (act === "folderpick") {   // issue #190: one folder of the list, all of them, or those in none
    const i = +b.dataset.i, folders = pjFolders(PJ.data.projects || []);
    PJ.folder = i === -1 ? null : i === -2 ? "" : (folders[i] || [null])[0];
    return drawProjects();
  }
  if (act === "tagpick") { PJ.tag = PJ.tag === b.dataset.tag ? "" : b.dataset.tag; return drawProjects(); }
  if (act === "details") {   // a project's details, beside the list (issue #246); chosen again, put away
    PJ.selected = PJ.selected === path ? null : path;
    if (!PJ.about || PJ.about.path !== PJ.selected) PJ.about = null;
    drawProjects();
    const panel = $("#projectsBody .pj-detail");
    if (panel) panel.querySelector(".win-x").focus();
    if (PJ.selected) pjLoadAbout(PJ.selected);
    return;
  }
  if (act === "untag" || act === "tagadd") {   // a project's tags, changed in its details (pjWhenFree: Enter in its box)
    const p = (PJ.data.projects || []).find(x => x.path === path), input = $("#pjTagInput");
    if (!p) return;
    const typed = act === "tagadd" ? (input ? input.value.trim() : "") : "";
    if (act === "tagadd" && !typed) { if (input) input.focus(); return; }
    const tags = act === "untag" ? (p.tags || []).filter(t => t !== b.dataset.tag) : [...(p.tags || []), typed];
    if (act === "tagadd") input.value = "";   // (added: not kept as typed when the list is drawn again)
    const saved = await pjOrganizeSome(path, { tags });
    const again = $("#pjTagInput");
    if (act === "tagadd" && again) {   // (another one can be typed straight away; one that wasn't saved is still there)
      if (!saved && !again.value) again.value = typed;
      again.focus();
    }
    return;
  }
  if (act === "undetail") {
    const was = PJ.selected; PJ.selected = null; drawProjects();
    const back = [...document.querySelectorAll("#projectsBody [data-pj=details]")].find(x => x.closest("[data-path]").dataset.path === was);
    if (back) back.focus();
    return;
  }
  if (act === "layout") { uiSave({ pj_layout: b.dataset.v }); return drawProjects(); }   // list or tiles (issue #250)
  if (act === "star") {
    const on = b.getAttribute("aria-pressed") !== "true";
    await apiPost("/api/vpm/favorite", { path, on });
    return loadProjects();
  }
  if (act === "unity") {
    const r = await apiPost("/api/vpm/open", { path });
    toast(r.ok ? tr("Unity is opening the project.") : (r.data.error || tr("Unity couldn't be opened.")));
    return;
  }
  if (act === "folder") { await apiPost("/api/vpm/open-folder", { path }); return; }
  if (act === "importlist") {   // Hoard imports.md, in the project's folder (#155)
    const r = await apiPost("/api/vpm/open-folder", { path, show: "imports" });
    if (!r.ok) toast(r.data.error || tr("That can't be done."));
    return;
  }
  if (act === "rename") {   // its folder, where it is (issue #290): the list and Hoard's notes follow it
    const was = pjNamed(path);
    const name = (await askName("Rename {0}. Its folder is renamed, and the list and Hoard's notes follow along. Unity Hub's list and its backups keep the old name.", was, { max: 255, fill: [was] })).trim();
    if (!name || name === was) return;
    const r = await apiPost("/api/vpm/rename", { path, name });
    if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return; }
    if (PJ.selected === path) PJ.selected = r.data.path;
    if (PJ.project && PJ.project.path === path) PJ.project = { ...PJ.project, path: r.data.path, name: r.data.name };
    toast(tr("Renamed it {0}.", r.data.name));
    return loadProjects();
  }
  if (act === "forget") {
    if (!await ask(tr("Take {0} off the list? Its folder is left as it is, and you can add it again.", pjNamed(path)), tr("Take off"))) return;
    const r = await apiPost("/api/vpm/remove-project", { path });
    if (!r.ok) toast(r.data.error || tr("That can't be done."));
    PJ.view = "list"; PJ.project = null;
    return loadProjects();
  }
  if (act === "add") {   // a project you have, or a folder of them (#477): the system's folder picker (typed, in a web browser)
    let where = "";
    if (canPick()) {
      const r = await apiPost("/api/pick", { kind: "folder", start: "projects" });
      if (!r.ok) { toast(r.data.error || tr("The picker didn't open. Type the path instead.")); return; }
      where = r.data.path || "";
    } else where = await askName("The project's folder, or a folder of projects (its full path)", "", { max: 1000 });
    if (!where) return;
    const r = await apiPost("/api/vpm/add-project", { path: where });
    if (r.ok) return loadProjects();
    return pjAddFound(where, r.data.error);   // (not a project itself: the projects in it, to add at once)
  }
  if (act === "backup") {
    const res = await askForm({ cls: "pj-dlg", icon: "archive", ok: tr("Back up"),
      ...titled(tr("Back up {0}? Everything except what Unity rebuilds by itself goes into a zip in your backups folder.", pjNamed(path))), keep: [pjNamed(path)],
      blocks: [{ type: "check", id: "pjLeaveOut", label: tr("Leave out packages from repositories (they're downloaded again when it's opened)") },
               ...(pjGitOf(path) ? [{ type: "text", tone: "hint", text: tr("Its .git folder is left out, since it can be most of a project.") },
                                    { type: "check", id: "pjBundle", label: tr("Put its Git history in, as a bundle (its commits, branches and tags in one file; not Git LFS files)") }] : [])] });
    if (res.ok) pjRun("/api/vpm/backup", { path, leave_out_packages: res.fields.pjLeaveOut, git_bundle: !!res.fields.pjBundle });
    return;
  }
  if (act === "repair") return pjShowChanges({ path, repair: true });
  if (act === "updateall") return pjShowChanges({ path, upgrade_all: true });
  if (act === "update") return pjShowChanges({ path, add: [{ name: b.closest("tr").dataset.name, version: b.dataset.version }] });
  if (act === "versions") {
    const name = b.closest("tr").dataset.name, x = (PJ.project.packages || []).find(p => p.name === name) || {};
    const version = await pjChooseVersion(name, x.label || name, b.dataset.version, PJ.project.unity);
    return version ? pjShowChanges({ path, add: [{ name, version }] }) : undefined;
  }
  if (act === "remove") return pjShowChanges({ path, remove: [b.closest("tr").dataset.name] });
  if (act === "addpkg") {   // New project's Add packages: a view of its own
    f.name = $("#pjName").value; f.location = $("#pjWhere").value; f.unity = $("#pjUnity").value;
    PJ.pick.clear(); PJ.view = "addnew";
    return drawProjects();
  }
  if (act === "addchosen") {
    const picked = [...PJ.pick].map(([name, version]) => ({ name, version }));
    if (!picked.length) return;
    if (PJ.view === "addnew") {
      for (const x of picked) f.packages[x.name] = x.version || f.packages[x.name] || "*";
      PJ.pick.clear(); PJ.view = "new";
      return drawProjects();
    }
    if (await pjShowChanges({ path, add: picked.map(x => x.version ? x : { name: x.name }), prerelease: !!PJ.data.settings.prerelease })) {
      PJ.pick.clear(); PJ.sub = "packages"; drawProjects();
    }
    return;
  }
  if (act === "delete") return pjDelete(PJ.project);
  if (act === "takeout") return pjTakeOut(path, b.dataset.key);   // (a product out of the project again: #378)
  if (act === "unpkg") { delete f.packages[b.dataset.name]; return drawProjects(); }
  if (act === "sugg") {
    const names = await pjAddSuggested([{ package: b.dataset.name, repo: b.dataset.repo || null, repo_added: b.dataset.added === "true" }]);
    for (const n of names) f.packages[n] = "*";
    return drawProjects();
  }
  if (act === "addprod") return pjPickFromDownloads();   // (Downloads, in Select mode for this project)
  if (act === "unpick") { f.picks.splice(+b.dataset.i, 1); return drawProjects(); }
  if (act === "unpickall") { f.picks = f.picks.filter(x => x.key !== b.dataset.key); return drawProjects(); }   // (a product's every file)
  if (act === "addset") {
    const r = await api("/api/sets", { cache: "no-store" });
    const sets = r.ok ? ((await r.json()).sets || []).filter(s => s.items.some(i => i.download != null)) : [];
    if (!sets.length) { toast(tr("None of your sets has anything downloaded in it yet.")); return; }
    const value = await askChoice({ cls: "pj-dlg", icon: "sets", title: tr("Put in a set"), find: sets.length > 8 ? tr("Find a set") : "",
      groups: [{ title: "", items: sets.map(s => setRow(s, tr(s.items.length === 1 ? "{0} product" : "{0} products", s.items.length))) }] });
    const set = sets.find(s => s.id === value);
    if (!set) return;
    for (const item of set.items.filter(i => i.download != null)) {
      const product = await pjProductContents(item.key);
      if (!product) continue;
      for (const c of product.contents) f.picks.push({ key: product.key, kind: c.kind, file: c.file, member: c.member, label: c.label, product: product.name });
    }
    toast(tr("Added what's downloaded from {0}. Leave out any package this project doesn't need.", set.name));
    return drawProjects();
  }
  if (act === "browse") { await browseInto($("#pjWhere")); f.location = $("#pjWhere").value; return; }
  if (act === "make") {
    f.name = $("#pjName").value.trim(); f.location = $("#pjWhere").value.trim(); f.unity = $("#pjUnity").value;
    if (!f.name) { toast(tr("Give the project a name.")); $("#pjName").focus(); return; }
    const ok = await pjRun("/api/vpm/create", { name: f.name, location: f.location, template: f.template, unity: f.unity,
      packages: f.packages, picks: f.picks });
    if (ok) { PJ.view = "list"; drawProjects(); }
    return;
  }
  if (act === "savepreset") {
    const name = await askName("Name the preset", (PJ.data.presets || []).find(x => x.id === f.preset)?.name || f.name || "");
    if (!name) return;
    f.unity = $("#pjUnity").value;
    const r = await apiPost("/api/vpm/presets", { action: "save", preset: { id: f.preset || undefined, name, template: f.template,
      unity: f.unity, packages: f.packages, products: f.picks } });
    if (!r.ok) { toast(r.data.error || tr("The preset couldn't be saved.")); return; }
    f.preset = r.data.preset.id;
    toast(tr("Saved the preset {0}.", name));
    const keep = PJ.form;
    await loadProjects();
    PJ.form = keep; PJ.view = "new";
    return drawProjects();
  }
  if (act === "exportpreset") {
    const r = await apiPost("/api/vpm/presets", { action: "export", id: f.preset });
    if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return; }
    toast(r.data.left_out.length ? tr("ALCOM has it as a template now, but without {0}, because ALCOM can't open a package inside a zip.", listed(r.data.left_out))
      : tr("ALCOM has it as a template now."));
    return;
  }
  if (act === "delpreset") {
    if (!await ask(tr("Delete this preset? Projects made from it stay as they are."), tr("Delete"), true)) return;
    await apiPost("/api/vpm/presets", { action: "delete", id: f.preset });
    f.preset = "";
    const keep = PJ.form;
    await loadProjects();
    PJ.form = keep; PJ.view = "new";
    return drawProjects();
  }
  if (act === "refresh") return pjRun("/api/vpm/refresh", {});
  if (act === "addrepo") {
    const url = $("#pjRepoUrl").value.trim();
    if (!url) return;
    b.disabled = true;
    const r = await apiPost("/api/vpm/repos/add", { url, headers: pjHeaders(($("#pjRepoHeaders") || {}).value) });
    b.disabled = false;
    if (!r.ok) { toast(r.data.error || tr("That repository couldn't be added.")); return; }
    toast(tr(r.data.packages === 1 ? "Added {0}, with {1} package." : "Added {0}, with {1} packages.", r.data.label, r.data.packages));
    for (const el of [$("#pjRepoUrl"), $("#pjRepoHeaders")]) if (el) el.value = "";   // (added: not kept for the next one)
    return loadProjects();
  }
  if (act === "unrepo") {
    if (!await ask(tr("Remove this repository? Packages already in projects stay."), tr("Remove"))) return;
    await apiPost("/api/vpm/repos/remove", { path: b.dataset.path });
    return loadProjects();
  }
  if (act === "savesettings") {
    const r = await apiPost("/api/vpm/settings", { projects_folder: $("#pjProjectsFolder").value, backups_folder: $("#pjBackupsFolder").value,
      prerelease: $("#pjPrerelease").checked });
    toast(r.ok ? tr("Saved.") : (r.data.error || tr("That can't be done.")));
    if (!r.ok) return;   // (what you typed stays, to put right)
    for (const el of $("#projectsBody").querySelectorAll("input[id]")) pjTicks(el) ? (el.defaultChecked = el.checked) : (el.defaultValue = el.value);
    return loadProjects();   // (saved: as the settings have it now)
  }
}
// Delete a project from this computer: only with its name typed, backed up first unless you untick it; a task
async function pjDelete(p) {
  const res = await askForm({ cls: "pj-dlg", icon: "trash", tone: "warn", danger: true, title: tr("Delete {0} from this computer?", p.name), keep: [p.name, p.path],
    ok: tr("Delete it"), okId: "pjDelGo", blocks: [
      { type: "text", text: `${tr("Its folder, and everything in it, is deleted:")} ${p.path}` },
      { type: "check", id: "pjDelBackup", checked: true, label: tr("Back it up first, into your backups folder") },
      { type: "text", tone: "hint", text: tr("Without a backup, it can't be restored.") },
      { type: "field", id: "pjDelName", label: tr("Type its name to delete it: {0}", p.name), mustBe: p.name, max: 255 }] });
  if (!res.ok || res.fields.pjDelName.trim() !== p.name) return;
  if (await pjRun("/api/vpm/delete-project", { path: p.path, confirm: p.name, backup: res.fields.pjDelBackup })) {
    PJ.view = "list"; PJ.project = null;
    drawProjects();
  }
}
// Projects' window, its buttons and fields.
function wireProjects() {
  makeWindow($("#projectsWin"));
  WINDOWS.projectsWin = () => openProjects(false);
  $("#projectsTab").addEventListener("click", () => openProjects());
  const win = $("#projectsWin");
  win.addEventListener("change", async e => {
    if (e.target.matches(".pj-addlist input[type=checkbox]")) return pjPickChanged(e.target);   // Add packages
    if (e.target.matches(".pj-addlist .pj-pick-ver")) { PJ.pick.set(e.target.dataset.name, e.target.value); return; }
    if (e.target.matches("[data-gitpick]")) { PJG.pick[e.target.checked ? "add" : "delete"](e.target.value); return drawProjects(); }   // (Source control)
    if (e.target.matches("[data-gitall]")) {
      PJG.pick = new Set(e.target.checked ? (PJG.data.files || []).map(f => f.path) : []);
      return drawProjects();
    }
    if (e.target.id === "pjGitBranch") return pjGitBranchChosen(e.target, PJ.project.path);
    if (e.target.id === "pjDFolder") {   // a project's folder, chosen in its details (or a new one named)
      const path = e.target.closest("[data-path]").dataset.path, p = (PJ.data.projects || []).find(x => x.path === path);
      const named = e.target.selectedOptions[0].hasAttribute("data-new");   // (New folder...)
      const folder = named ? (await askName("Name the new folder", "", { max: 60 }) || "").trim() : e.target.value;
      if ((named && !folder) || (p && (p.folder || "") === folder)) { e.target.value = (p && p.folder) || ""; return; }   // (left as it was)
      return pjOrganizeSome(path, { folder });
    }
    const sel = e.target.closest("[data-proj-style]");
    if (sel) { sel.closest(".proj").querySelector("textarea").value = pjShownReport().credits_text[sel.value]; return; }
    if (e.target.id === "pjOther" && e.target.value) {
      const r = await apiPost("/api/vpm/open", { path: PJ.project.path, editor: e.target.value });
      toast(r.ok ? tr("Unity is opening the project. A different version may change it to its own.") : (r.data.error || tr("Unity couldn't be opened.")));
      e.target.value = "";
    }
  });
  win.addEventListener("click", async e => {
    const old = e.target.closest("[data-proj]");
    if (old) {
      const box = old.closest(".proj"), p = pjShownReport();
      if (old.dataset.proj === "copy") {
        const text = box.querySelector("textarea").value;
        try { await navigator.clipboard.writeText(text); }
        catch (err) { box.querySelector("textarea").select(); document.execCommand("copy"); }
        toast(tr("Copied the credits."));
      } else if (old.dataset.proj === "set") {   // a set of what's in the project, to import together elsewhere
        const items = inSet(p);
        const name = await askName("Name the new set", p.name || (PJ.project || {}).name || "");
        if (!name) return;
        const r = await apiPost("/api/sets", { action: "create", name, items });
        if (!r.ok) { toast(r.data.error || tr("That set couldn't be made.")); return; }
        toast(tr(items.length === 1 ? "Created the set {0} with this in it." : "Created the set {0} with {1} products in it.", name, items.length));
        if (afterSetMade) afterSetMade();
      }
      return;
    }
    const b = e.target.closest("[data-pj]");
    if (!b || PJ.busy) return;
    e.preventDefault();
    PJ.busy = true;
    try { await pjAct(b); } finally { PJ.busy = false; }
  });
  win.addEventListener("error", e => {   // a project's picture that can't be shown (gone): its initials again, on its tile
    if (e.target.tagName !== "IMG" || !e.target.classList.contains("pj-pic")) return;
    PJ_NO_PICTURE.add(e.target.dataset.pic);   // (and not asked for again: a new one has a new name)
    e.target.parentElement.classList.remove("has-pic");
    e.target.remove();
  }, true);
  win.addEventListener("contextmenu", e => {   // a folder of projects, in the sidebar or as a tile (issue #437)
    const folder = e.target.closest("#projectsBody [data-folder]");
    if (!folder || PJ.view !== "list") return;
    e.preventDefault();
    const name = folder.dataset.folder;
    openSelMenu([{ name: "", items: [
      { label: "Rename folder...", free: true, run: () => pjWhenFree(() => pjRenameFolder(name)) },
      { label: "Take its projects out", free: true, run: () => pjWhenFree(() => pjFolderChange(name, "")) }] }],
      null, { x: e.clientX, y: e.clientY });
  });
  win.addEventListener("contextmenu", e => {   // a product put in a project: Take out of this project... (#378)
    const tile = e.target.closest("[data-takeout]");
    if (!tile || !PJ.project) return;
    e.preventDefault();
    const path = PJ.project.path, key = tile.dataset.takeout;
    openSelMenu([{ name: "", items: [{ label: "Take out of this project...", danger: true, free: true,
                                       run: () => pjWhenFree(() => pjTakeOut(path, key)) }] }], null, { x: e.clientX, y: e.clientY });
  });
  win.addEventListener("input", e => { if (e.target.id === "pjGitMsg") PJG.msg = e.target.value; });   // (kept when it's drawn again)
  win.addEventListener("keydown", e => {
    if (e.key !== "Enter" || e.isComposing) return;
    if (e.target.id === "pjRepoUrl") { e.preventDefault(); $("[data-pj=addrepo]").click(); }
    if (e.target.id === "pjTagInput") {   // (a project's tag: added once what Projects is saving now is done; an Enter
      e.preventDefault();                 //  while a change was being saved was dropped, the tag left in its box)
      pjWhenFree(() => { const add = $("#projectsBody [data-pj=tagadd]"); if (add) add.click(); });
    }
  });
  win.addEventListener("change", async e => {   // the backups panel's rule for which are old
    if (e.target.id !== "pjBkKeep" && e.target.id !== "pjBkDays") return;
    const r = await apiPost("/api/vpm/backups/settings", { keep: Number($("#pjBkKeep").value), days: Number($("#pjBkDays").value) });
    if (r.ok) { PJ.backups = r.data; drawProjects(); }
  });
}
/* Sets (hoard/sets.py): products you use together, such as an avatar, its outfits and the shaders they need, whether
   you've downloaded them or not, and whether they're yours yet: a set shared with you lists what to buy, and where.
   Sets is a tab beside the stores, on both pages: each set is a big tile, and a set opened is a folder of its products,
   those this page has as its usual tiles (to choose, open and select as anywhere), then the rest: not downloaded, or
   not yours yet. A set is shared as a short link to the set viewer on Hoard's website: the set, locked, is kept on
   Hoard's share server for 14 days, and the key that opens it is after the link's "#" (so it's never sent anywhere).
   The same link pasted here adds the set, as does a long link (the set itself after its "#") from Hoard before 5.0. */
const setById = id => (DATA.sets || []).find(s => s.id === id);
// The sets as a dropdown's options (with New set..., unless withNew is false).
function setOptions(first, withNew = true) {
  return `<option value="">${esc(tr(first))}</option>` +
    (DATA.sets || []).map(s => `<option value="${esc(s.id)}" translate="no">${esc(s.name)}</option>`).join("") +
    (withNew ? `<option value="new">${esc(tr("New set..."))}</option>` : "");
}
function setsSection(a) {   // a product's details: the sets it's in, and Add it to one
  if (!featureOn("sets")) return "";   // (Sets and Wishlists turned off, issue #422: none, and none made here)
  const mine = (DATA.sets || []).filter(s => s.items.includes(a.tag_key));
  return `<h3>Sets</h3><div class="chips">${mine.map(s => `<span class="tagpill"><button class="chip" data-act="showset" data-set="${esc(s.id)}" translate="no">${esc(s.name)}</button>` +
      `<button class="untag" data-act="unset" data-set="${esc(s.id)}" aria-label="${esc(tr("Take it out of {0}", s.name))}">×</button></span>`).join("") ||
      `<span class="none">${esc(tr("In no set yet"))}</span>`}</div>` +
    `<div class="tagadd"><select id="setPick" aria-label="Set to add it to">${setOptions("Add it to a set")}</select>` +
    `<button class="ghost sm" data-act="toset">Add</button></div>`;
}
// Send a change to the sets, then read the page again. null when it didn't work.
async function changeSets(body) {
  const r = await apiPost("/api/sets", body);
  if (!r.ok) { toast(r.data.error || "That set couldn't be changed."); return null; }
  await T.reload();   // (the Sets tab reads its sets again with the page)
  return r.data;
}
// Add products to a set.
async function addToSet(list, id) {
  const items = [...new Set(list.filter(Boolean).map(a => a.tag_key))];
  if (!items.length) return;
  if (!id) { toast("Choose a set first."); return; }
  if (id === "new") {
    const name = await askName("Name the new set");
    if (!name) return;
    const done = await changeSets({ action: "create", name, items });
    if (done) toast(tr(items.length === 1 ? "Created the set {0} with this in it." : "Created the set {0} with {1} products in it.", name, items.length));
    if (done && done.made) setUsed(done.made);
    return;
  }
  const done = await changeSets({ action: "add", id, items });
  if (done) toast(tr(items.length === 1 ? "Added it to {0}." : "Added {1} products to {0}.", (setById(id) || {}).name || "", items.length));
  if (done) setUsed(id);
}
// The right-click menu names the sets you added to last, five at most, and the newest when you haven't yet; the
// rest are a search away, in Add to another set (issue #228: with every set, it grew taller than the window)
const SETS_IN_MENU = 5;
// Remember a set was used, for the menus' recent sets.
const setUsed = id => uiSave({ recent_sets: [id, ...(UI.recent_sets || []).filter(x => x !== id)].slice(0, 10) });
// The sets the menus offer: those used last, then the newest.
function setsInMenu() {
  const all = DATA.sets || [], byId = new Map(all.map(s => [s.id, s]));
  const recent = (UI.recent_sets || []).map(id => byId.get(id)).filter(Boolean);
  return [...new Set([...recent, ...[...all].reverse()])].slice(0, SETS_IN_MENU);
}
// Add to another set (issue #242): every set to choose from, as Sets and Wishlists shows them (your own, the ones you
// added from a link, your wishlists), a box to find one by its name; then a yes before anything's added.
async function addToAnotherSet(list) {
  const items = [...new Set(list.filter(Boolean).map(a => a.tag_key))];
  if (!items.length) return;
  let sets = SETS && SETS.for === DATA && !SETS.error ? SETS.sets : null;
  if (!sets) {
    const r = await api("/api/sets", { cache: "no-store" }).catch(() => null);
    sets = r && r.ok ? featureSets(await r.json()).sets : (DATA.sets || []).map(s => ({ ...s, items: [] }));
  }
  const value = await askChoice({ title: tr("Add to which set?"), icon: "sets", find: tr("Find a set"),
    detail: tr(items.length === 1 ? "1 product" : "{0} products", items.length),
    groups: [["Your sets", sets.filter(s => !isWish(s) && !s.from_link)], ["Sets you added from a link", sets.filter(s => !isWish(s) && s.from_link)],
             ["Wishlists", sets.filter(isWish)]].map(([title, some]) => ({ title: tr(title), items: some.map(s => setRow(s, setCounts(s).text)) })) });
  const s = sets.find(x => x.id === value);
  if (!s) return;
  if (!await ask(tr(items.length === 1 ? "Add it to {0}?" : "Add {1} products to {0}?", s.name, items.length), tr("Add"))) return;
  return addToSet(list, s.id);
}
/* Mix and match (issues #156, #440): an outfit picked at random from what you own, to try something new with what you
   have, by each product's type: an avatar, then clothing, hair and an accessory that suit it (ui/mix.js picks, and
   ui/MixMatch.svelte draws them); keep the picks you want and pick the rest again, then make a set of them. */
async function mixAndMatch() {
  const pools = HoardUI.mix.pools(T.all().filter(a => a.tag_key));
  if (!pools.avatars.length || !pools.slots.length) {
    await ask(tr("Mix and match picks an avatar, then clothing, hair and an accessory to go with it, based on each product's type. Hoard guesses most types. For any it misses, set it in the product's details under Product type."), tr("OK"), false, "");
    return;
  }
  const box = document.createElement("div");
  box.className = "mixbody";
  const drawn = HoardUI.mix.show(box, { pools, art: a => T.art(a), tr,
    label: slot => tr(PRODUCT_TYPES[slot] || slot) });
  const res = await HoardUI.dialogs.open({ kind: "host", cls: "mixdlg", icon: "shuffle", title: tr("Mix and match"), content: box, tr,
    detail: tr("An outfit from what you own, picked at random. Keep the picks you like, and pick the rest again."),
    cancel: tr("Close"), ok: featureOn("sets") ? tr("Make a set of them") : "",   // (none with Sets turned off: #422)
    buttons: [{ label: tr("Pick again"), attrs: { "data-mix": "again" }, act: () => drawn.again() }] });
  if (res.ok && featureOn("sets")) await addToSet(drawn.items(), "new");
}
async function takeOutOfSet(list) {   // from the set that's open
  const s = setById(state.set), items = keysOf(list.filter(Boolean));
  if (!s || !items.length) return;
  const done = await changeSets({ action: "remove", id: s.id, items });
  if (done) toast(tr(list.length === 1 ? "Took it out of {0}." : "Took {1} products out of {0}.", s.name, list.length));
}
// the selection bar's and right-click's Sets menu, on both pages
const SET_ACTIONS = () => ({ name: "Sets", items: !featureOn("sets") ? [] : [
  ...(inSets() && setById(state.set) ? [{ label: tr("Take out of {0}", setById(state.set).name), raw: true, run: takeOutOfSet }] : []),
  { label: "New set from these...", run: list => addToSet(list, "new") },
  ...setsInMenu().map(s => ({ label: tr("Add to {0}", s.name), raw: true, run: list => addToSet(list, s.id) })),
  ...((DATA.sets || []).length > SETS_IN_MENU ? [{ label: "Add to another set...", run: addToAnotherSet }] : [])] });

let SETS = null;   // the sets as /api/sets has them, each product as it is here (downloaded, yours, or where to buy it)
let setExtraOpen = null, setExtraDrawnOpen = null, setViewShown = "", setMoreShown = "", setKeysFor = null, setKeys = new Set();
// Whether Sets and Wishlists is showing.
const inSets = () => state.store === "Sets";
function setHas(a) {   // the open set has this product (by the key tags use); a wishlist's are in its own groups
  const s = setById(state.set);
  if (s && s.kind === "wishlist") return false;
  if (s !== setKeysFor) { setKeysFor = s; setKeys = new Set(s ? s.items : []); }
  return setKeys.has(a.tag_key);
}
function showSet(id) {   // the Sets tab, at a set (or at every set, for "")
  state.store = "Sets"; state.set = id || "";
  if (T.open()) T.closeDetail();
  T.render();
  window.scrollTo({ top: 0 });
}
// Read the sets and wishlists (once for each time the page is read).
async function loadSets() {
  const asked = DATA;
  let got;
  try {
    const r = await api("/api/sets", { cache: "no-store" });
    if (!r.ok) throw new Error(String(r.status));
    got = await r.json();
  } catch (e) { got = { error: true, sets: [] }; }
  got.for = asked;
  if (asked !== DATA) return;   // (the page has read everything again: it asks again)
  SETS = featureSets(got);   // (where the page is is known now, a set or a wishlist: #180)
  if (wishScope() || openWish()) T.render(); else drawSets();   // (a wishlist's tags and creators are in the filters beside it)
}
// A set's picture.
const setPic = src => `<img src="${esc(keyed(src))}" alt="" loading="lazy" decoding="async">`;
// A tile's letters, for a set or product with no picture.
const setPlaceholder = (name, by) => `<span class="ph" style="--h:${hue(by || name)}" translate="no"><b>${esc(initials(name))}</b></span>`;
function setArt(s) {   // the picture you chose for it, else up to four of its products' pictures
  if (s.cover) return setPic(s.cover);
  const pics = s.items.filter(i => i.pic).slice(0, 4);
  return pics.length ? `<span class="collage n${pics.length}">${pics.map(i => setPic(i.pic)).join("")}</span>` : setPlaceholder(s.name);
}
// Wishlists (issue #158): sets of the kind "wishlist", most read from a store's own list, each product with its price
const isWish = s => s.kind === "wishlist";
// Whether a wishlist's product costs less than it did.
const cheaper = i => i.was && i.price && i.was.currency === i.price.currency && i.price.amount < i.was.amount;
// Whether a wishlist's product costs more than it did.
const dearer = i => i.was && i.price && i.was.currency === i.price.currency && i.price.amount > i.was.amount;
const DEAL_DAYS = 7;   // how long a product found cheaper is a new deal (issue #472)
// Issue #472: a new deal, one a read of its wishlist (or its set's prices) found cheaper in the last week, and still is.
const newDeal = i => !!(cheaper(i) && i.dropped && Date.now() - Date.parse(i.dropped) < DEAL_DAYS * 864e5);
// The new deals first, the latest found first; everything else as it was, in its order (the set's own order is kept).
const dealsFirst = list => [...list.filter(newDeal).sort((a, b) => Date.parse(b.dropped) - Date.parse(a.dropped)),
                            ...list.filter(i => !newDeal(i))];
const WISH_FX = { target: "", data: null, error: "" };
// Format a wishlist estimate using the selected currency and cached reference rates.
function convertedPrice(price) {
  const fx = WISH_FX, rates = fx.data && fx.data.rates;
  if (!price || !fx.target || !rates || !rates[fx.target]) return null;
  if (price.amount === 0) return 0;
  return rates[price.currency] ? price.amount * rates[fx.target] / rates[price.currency] : null;
}
document.addEventListener("change", async e => {
  if (!e.target.matches("[data-wishconvert]")) return;
  WISH_FX.target = e.target.value; WISH_FX.error = "";
  if (WISH_FX.target) {
    try {
      const r = await api("/api/wishlists/rates", {cache: "no-store"});
      const data = await r.json();
      if (!r.ok) throw new Error(data.error);
      WISH_FX.data = data;
      if (!data.rates[WISH_FX.target]) WISH_FX.error = tr("There's no rate for this currency, so original prices are shown.");
    } catch (error) { WISH_FX.data = null; WISH_FX.error = tr("Exchange rates aren't available right now, so original prices are shown."); }
  }
  setViewShown = null; drawSets();
});
// What a product on a wishlist costs (a badge: issue #213), and what it cost before, when that changed. Converted to
// your currency (Convert prices to), that's the badge, the one you'd read first, and the store's own price is beside it,
// smaller (issue #451: the estimate was faint grey beside the store's price in bold).
function priceHTML(i) {
  if (!i.price || !featureOn("prices")) return "";
  const amount = convertedPrice(i.price), trend = cheaper(i) ? " down" : dearer(i) ? " up" : "";
  const was = i.was ? ` <s class="was" translate="no"><span class="visually-hidden">${esc(tr("was"))} </span>${esc(i.was.text)}</s>` : "";
  const deal = newDeal(i) ? ` <span class="deal-new">${esc(tr("New deal"))}</span>` : "";   // (issue #472)
  if (amount == null) return `<span class="price${trend}" translate="no">${esc(i.price.text)}</span>` + was + deal;
  return `<span class="price${trend}" translate="no">≈ ${esc(money(amount, WISH_FX.target))}</span>` +
    ` <span class="store-price" translate="no">${esc(i.price.text)}</span>` + was + deal;
}
// What a set (or wishlist) has: how many downloaded, owned but not downloaded, and still to buy, in words.
function setCounts(s) {
  if (isWish(s)) {
    const yours = s.items.filter(i => i.owned).length, down = featureOn("prices") ? s.items.filter(cheaper).length : 0;
    return { got: 0, owned: s.items.filter(i => i.owned && i.download == null).length, buy: s.items.length - yours,
      text: [tr(s.items.length === 1 ? "1 product" : "{0} products", s.items.length), yours && tr("{0} yours already", yours),
             down && tr(down === 1 ? "1 cheaper than before" : "{0} cheaper than before", down)].filter(Boolean).join(", ") };
  }
  const got = s.items.filter(i => i.download != null).length, owned = s.items.filter(i => i.owned && i.download == null).length;
  const buy = s.items.filter(i => !i.owned && !i.local && i.download == null).length;
  return { got, owned, buy, text: [tr(s.items.length === 1 ? "1 product" : "{0} products", s.items.length),
    got && tr("{0} downloaded", got), owned && tr("{0} to download", owned), buy && tr("{0} to buy", buy)].filter(Boolean).join(", ") };
}
/* How long a set's short link still works (issue #333): { days, text, mark } for a set with a link, or one whose link
   has run out (days: -1); null for a set with neither. text is said on the set's page, mark on its tile. */
function linkLeft(s) {
  if (s.short) {
    const days = Math.max(0, Math.ceil((s.short * 1000 - Date.now()) / 86400000));
    return { days, mark: days <= 1 ? tr(days ? "1 day" : "Today") : tr("{0} days", days),
             text: days === 0 ? tr("Its link runs out today.") : tr(days === 1 ? "Its link works for 1 more day, until {1}." : "Its link works for {0} more days, until {1}.", days, day(s.short)) };
  }
  return s.short_ended ? { days: -1, mark: tr("Ran out"), text: tr("Its link ran out on {0}. Choose Share... to make a new one.", day(s.short_ended)) } : null;
}
const LINK_ICON = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6.8 9.2a3 3 0 0 0 4.2 0l2-2a3 3 0 0 0-4.2-4.2l-.9.9M9.2 6.8a3 3 0 0 0-4.2 0l-2 2a3 3 0 0 0 4.2 4.2l.9-.9"/></svg>';
// A set's link mark on its tile: how long its link still works, or that it has run out.
function linkMark(s) {
  const left = linkLeft(s);
  return left ? `<span class="link-mark${left.days < 0 ? " over" : left.days <= 2 ? " soon" : ""}" title="${esc(left.text)}">${LINK_ICON}${esc(left.mark)}</span>` : "";
}
// The 18+ mark on an adult set's picture, and on an adult product's in it (products.js draws a product tile's).
const ADULT_MARK = '<span class="adult-mark" translate="no" aria-hidden="true">18+</span>';
// A set's tile.
function setTile(s) {
  const c = setCounts(s);
  // (an Adult set, issue #337: one with a product for adults in it, marked 18+ as they are)
  return `<button class="slot settile${s.adult ? " adult" : ""}" data-setopen="${esc(s.id)}" data-setname="${esc(s.name.toLocaleLowerCase())}" aria-label="${esc(tr("{0}: {1}", s.name, c.text) + (s.adult ? ", " + tr("for adults (18+)") : ""))}">` +
    `<span class="art">${setArt(s)}${s.adult ? ADULT_MARK : ""}${linkMark(s)}<i class="tick" aria-hidden="true"></i></span><span class="nm-t" translate="no">${esc(s.name)}</span><span class="cr">${esc(c.text)}</span></button>`;
}
// Sets and Wishlists: its buttons, your sets' tiles and your wishlists'.
let SET_SEARCH = "", SET_SORT = "saved";
// Filter and sort set and wishlist tiles while updating their matching count.
function filterSetTiles() {
  const query = SET_SEARCH.trim().toLocaleLowerCase();
  let shown = 0;
  for (const tile of document.querySelectorAll("#setView [data-setname]")) {
    tile.hidden = !tile.dataset.setname.includes(query);
    if (!tile.hidden) shown++;
  }
  const result = document.querySelector("#setSearchResult");
  if (result) { result.hidden = !query; result.textContent = tr("{0} matching sets and wishlists", shown); }
}
document.addEventListener("input", e => {
  if (e.target.matches("#setSearch")) { SET_SEARCH = e.target.value; filterSetTiles(); }
});
document.addEventListener("change", e => {
  if (e.target.matches("#setSort")) { SET_SORT = e.target.value; drawSets(); }
});
// What Sets' buttons beside New set do, said under them (and as each one's tooltip).
const SETS_HOW = {
  importjson: "Import JSON brings back a set or wishlist saved with Export JSON.",
  import: "Add a shared set adds one from a short link someone sent you.",
  mix: "Mix and match picks an outfit at random from what you own.",
};
// Draw the sets and wishlists overview with search, sorting and import actions.
function setsRoot() {
  const top = `<div class="row sets-top"><button class="primary sm" data-setx="new">New set</button>` +
    `<button class="ghost sm" data-setx="importjson" title="${esc(tr(SETS_HOW.importjson))}">${esc(tr("Import JSON..."))}</button>` +
    `<button class="ghost sm" data-setx="import" title="${esc(tr(SETS_HOW.import))}">Add a shared set...</button>` +
    `<button class="ghost sm" data-setx="mix" title="${esc(tr(SETS_HOW.mix))}">${esc(tr("Mix and match..."))}</button></div>` +
    `<p class="hint sets-how">${["importjson", "import", "mix"].map(k => esc(tr(SETS_HOW[k]))).join(" ")}</p>` +
    (SETS.hidden_left_out ? `<p class="hint">Hidden items are left out while your hidden library is locked.</p>` : "");
  if (SETS.error) return top + `<p class="none">${esc(tr("Your sets couldn't be read just now."))}</p>`;
  // your own sets, then the ones you added from someone's link (issue #258), then your wishlists
  const plain = SETS.sets.filter(s => !isWish(s) && !s.from_link), added = SETS.sets.filter(s => !isWish(s) && s.from_link);
  const wishes = SETS.sets.filter(isWish);
  if (SET_SORT === "name") for (const group of [plain, added, wishes]) group.sort((a, b) => a.name.localeCompare(b.name));
  const sets = (plain.length ? `<div class="grid setgrid">${plain.map(setTile).join("")}</div>`
    : `<p class="none">No sets yet. A set groups products you use together, such as an avatar,
    its outfits and the shaders they need, downloaded or not. Make one here, or choose products in the Library or Downloads and
    use <strong>Sets</strong> in the selection bar. A set someone shares with you lists what it needs, and where to buy it.</p>`) +
    (added.length ? `<h3 class="setmore-h added-h">${esc(tr("Sets you added from a link"))} <span class="n">${added.length.toLocaleString()}</span></h3>` +
      `<div class="grid setgrid">${added.map(setTile).join("")}</div>` : "");
  const search = `<input id="setSearch" class="find" type="search" value="${esc(SET_SEARCH)}" placeholder="${esc(tr("Find a set or wishlist"))}" aria-label="${esc(tr("Find a set or wishlist"))}" autocomplete="off">`;
  queueMicrotask(filterSetTiles);
  const sort = `<label>${esc(tr("Sort"))} <select id="setSort" aria-label="${esc(tr("Sort sets and wishlists"))}"><option value="saved"${SET_SORT === "saved" ? " selected" : ""}>${esc(tr("Saved order"))}</option><option value="name"${SET_SORT === "name" ? " selected" : ""}>${esc(tr("Name"))}</option></select></label>`;
  // (found as the creators are, and sorted as the shelf sorts: the pages' own field and dropdown)
  return top + `<div class="setfind">${search}${sort}</div><p id="setSearchResult" class="hint" role="status" hidden></p>` + sets +
    (!featureOn("wishlists") ? "" : `<h3 class="setmore-h wish-h">${esc(tr("Wishlists"))} <span class="n">${wishes.length.toLocaleString()}</span></h3>` +
    `<div class="row sets-top"><button class="primary sm" data-setx="readwish">${esc(tr("Read my wishlists..."))}</button>` +
    `<button class="ghost sm" data-setx="importwish">${esc(tr("Import saved wishlist pages..."))}</button>` +
    `<button class="ghost sm" data-setx="newwish">${esc(tr("New wishlist"))}</button></div>` +
    (wishes.length ? `<div class="grid setgrid">${wishes.map(setTile).join("")}</div>`
      : `<p class="none">${esc(tr("Your wishlists from Booth (your loved items), Gumroad and Payhip, with what each product costs. Read them from the stores you're signed in to, or import wishlist pages you saved from your own browser. Each time they're read again, any price that changed shows what it used to be."))}</p>`));
}
// Finding more for a wishlist (issue #187): your words searched on Nexyy (a search across the stores) and on the stores'
// own sites, in your browser; you copy a product's link from there into Add products by link. Hoard doesn't read these
// searches itself: Nexyy has no API for apps to use.
const STORE_SEARCHES = [
  ["nexyy", "Nexyy", q => q ? `https://nexyy.com/browse?q=${q}` : "https://nexyy.com/browse"],
  ["booth", "Booth", q => `https://booth.pm/${["ja", "ko"].includes(document.documentElement.lang) ? document.documentElement.lang : "en"}/` + (q ? `search/${q}` : "items")],
  ["gumroad", "Gumroad", q => q ? `https://gumroad.com/discover?query=${q}` : "https://gumroad.com/discover"],
  ["jinxxy", "Jinxxy", q => q ? `https://jinxxy.com/market/browse?search_query=${q}` : "https://jinxxy.com/market/browse"],
  ["itch", "itch.io", q => q ? `https://itch.io/search?q=${q}` : "https://itch.io/game-assets"]];
// Open an address on another site in your browser: as a link that opens a new window does (the app hands those to
// your browser), never inside Hoard.
function openOutside(url) {
  const u = safeUrl(url);
  if (!u) return;
  const a = Object.assign(document.createElement("a"), { href: u, target: "_blank", rel: "noopener noreferrer" });
  document.body.appendChild(a);
  a.click();
  a.remove();
}
// A store's search page for some words.
const storeSearch = (key, words) => STORE_SEARCHES.find(x => x[0] === key)[2](encodeURIComponent(String(words || "").trim().slice(0, 100)));
// A wishlist's search box, to find more on each store.
function wishFindHTML() {
  return `<div class="wish-find"><input type="search" data-wishfind maxlength="100" placeholder="${esc(tr("Find more to add"))}" ` +
      `aria-label="${esc(tr("Words to search the stores for"))}" autocomplete="off">` +
      STORE_SEARCHES.map(([k, name]) => `<a class="ghost sm" data-findon="${k}" href="${esc(safeUrl(storeSearch(k, "")))}" target="_blank" ` +
        `rel="noopener noreferrer" translate="no">${esc(name)}</a>`).join("") + `</div>` +
    `<p class="hint">${esc(tr("Searches in your browser. Copy the link of a product you want there, then add it here with Add products by link."))}</p>` +
    `<p class="hint">Or send a product's page here from your browser with the Send to Hoard bookmark. ` +
    `<a class="bookmarklet" href="https://hoard.furryup.link/send-to-hoard.html" target="_blank" rel="noopener noreferrer">Get it from its page</a>, ` +
    `or <button class="linkish" data-setx="copysender">copy it</button> and make a bookmark with it as the address.</p>`;
}
// An open set's heading: where you are, its counts and its buttons.
function setHead(s) {
  const c = setCounts(s), saved = !!(s.note || s.photos.length || (s.dependencies || []).length), editing = !!(SETEDIT && SETEDIT.id === s.id);
  const open = editing || (setExtraOpen ?? saved);   // (issue #272: folded away while there's nothing in it)
  setExtraDrawnOpen = open;
  // the rest of what's done with it, gathered together and quieter than Share (issue #272)
  const quiet = [
    isWish(s) && `<button class="linkish" data-setx="addlinks">${esc(tr("Add products by link..."))}</button>`,   // (a set: from your library, #208)
    setDownloaded(s).length && featureOn("projects") && `<button class="linkish" data-setx="project">${esc(tr("New project with this set..."))}</button>`,
    c.owned && `<button class="linkish" data-setx="download">${esc(tr(c.owned === 1 ? "Download the 1 not yet downloaded" : "Download the {0} not yet downloaded", c.owned))}</button>`,
    `<button class="linkish" data-setx="picture">${esc(tr(s.cover ? "Change its picture..." : "Choose a picture..."))}</button>`,
    s.cover && `<button class="linkish" data-setx="unpicture">${esc(tr("Take the picture off"))}</button>`,
    `<button class="linkish" data-setx="exportjson">${esc(tr("Export JSON"))}</button>`,
    `<button class="linkish" data-setx="addplaceholder">${esc(tr("Add placeholder..."))}</button>`,
    `<button class="linkish" data-setx="rename">${esc(tr("Rename"))}</button>`,
    `<button class="linkish danger" data-setx="delete">${esc(tr("Delete"))}</button>`].filter(Boolean);
  return `<nav class="crumbs" aria-label="${esc(tr("Where you are"))}"><button class="linkish" data-setx="back">${esc(tr("Sets and Wishlists"))}</button>` +
      `<span aria-hidden="true">›</span><span translate="no">${esc(s.name)}</span></nav>` +
    `<div class="sethead${s.adult ? " adult" : ""}"><span class="art">${setArt(s)}${s.adult ? ADULT_MARK : ""}</span><div class="sethead-text">` +
      `<h2 translate="no">${esc(s.name)}</h2><p class="muted">${esc(c.text)}</p>` +
      (linkLeft(s) ? `<p class="muted set-linkleft">${LINK_ICON} ${esc(linkLeft(s).text)}</p>` : "") +
      (s.adult ? `<p class="muted set-adult"><span class="adult-chip" translate="no">18+</span> ${esc(tr(isWish(s)
        ? "Adult: it has products for adults in it." : "Adult: it has products for adults in it. Shared, it asks its viewer's age first."))}</p>` : "") +
      (isWish(s) && s.source ? `<p class="muted">${esc(tr("Your wishlist from {0} ({1}), read {2}.", STORE_NAMES[s.source.store] || s.source.store, s.source.list, s.read ? ago(s.read) : "?"))} ` +
        `<button class="linkish" data-setx="reread" data-store="${esc(s.source.store)}">${esc(tr("Read it again"))}</button> · ` +
        `<button class="linkish" data-setx="quickwish" data-store="${esc(s.source.store)}" data-list="${esc(s.source.list)}">${esc(tr("Quick refresh"))}</button></p>` : "") +
      `<div class="set-main"><button class="primary" data-setx="share" title="${esc(tr(SHARE_HOW))}">${esc(tr("Share..."))}</button>` +
        `<label class="check set-tagsshow"><input type="checkbox" data-settags${UI.set_tags ? " checked" : ""}> ${esc(tr("Show product tags"))}</label></div>` +
      `<div class="set-quiet" role="group" aria-label="${esc(tr(isWish(s) ? "More for this wishlist" : "More for this set"))}">${quiet.join("")}</div>` +
    `</div></div>` +
    `<details class="setextra card"${open ? " open" : ""}><summary>${esc(tr("Note and photos"))}` +
      (saved ? "" : `<span class="setextra-none">${esc(tr("none yet"))}</span>`) + `</summary>${setExtraHTML(s)}</details>` +
    (isWish(s) ? `<section class="set-tools card" aria-label="${esc(tr("Find more, and narrow the list"))}">${wishFindHTML()}${wishBar(s)}</section>` : "");
}
// What's typed in a wishlist's tools, put back once they're drawn again: they're drawn without it, so that typing in
// them never makes the page draw them again.
function wishToolsNow() {
  for (const x of document.querySelectorAll("#setView input[data-wish]")) x.value = WISH[x.dataset.wish] || "";
  const clear = $('#setView [data-setx="wclear"]');
  if (clear) clear.hidden = !(WISH.min || WISH.max);
  const find = $("#setView [data-wishfind]");
  if (find) {
    find.value = WISH.find || "";
    for (const a of document.querySelectorAll("#setView [data-findon]")) a.href = storeSearch(a.dataset.findon, find.value);
  }
}
/* A set's note and photos (issue #256): once saved, shown as they're shared, and changed only after Edit, which opens
   the note's box and the photos' × with Save and Cancel; nothing's sent until Save. With none saved yet, it's open
   to begin with. */
let SETEDIT = null;   // {id, note, photos}: the set being edited, as it's being changed
// A set's note and photos: as they're shared, with Edit; or being changed, with Save and Cancel.
function setExtraHTML(s) {
  const editing = SETEDIT && SETEDIT.id === s.id, saved = !!(s.note || s.photos.length || (s.dependencies || []).length);
  const photos = editing ? SETEDIT.photos : s.photos;
  // The photos' links (each with its × while they're being changed).
  const links = (list, out) => list.length ? `<ul class="setphotos">${list.map((u, n) => `<li><a href="${esc(safeUrl(u))}" target="_blank" rel="noopener noreferrer" translate="no">` +
    `${esc(new URL(u).hostname)}/…${esc(u.slice(-12))}</a>` +
    (out ? `<button class="untag" data-setx="unphoto" data-n="${n}" aria-label="${esc(tr("Take this photo out"))}">×</button>` : "") + `</li>`).join("")}</ul>` : "";
  if (saved && !editing) {
    return ((s.dependencies || []).length ? `<div class="setdeps"><h4>${esc(tr("Set dependencies"))}</h4><ul>${s.dependencies.map(d => `<li translate="no">${esc(d)}</li>`).join("")}</ul></div>` : "") + (s.note ? `<p class="setnote-full" translate="no">${esc(s.note)}</p>` : `<p class="none">${esc(tr("No note."))}</p>`) +
      (photos.length ? setPhotosHTML(s) : `<p class="none">${esc(tr("No photos."))}</p>`) +
      `<div class="row"><button class="ghost sm" data-setx="edit">${esc(tr("Edit"))}</button></div>`;
  }
  return `<textarea data-setnote maxlength="1000" rows="2" placeholder="${esc(tr("What it's for, or how to put it together. It's shared with the set."))}" ` +
      `aria-label="${esc(tr("Note for {0}", s.name))}">${esc(editing ? SETEDIT.note : s.note || "")}</textarea>` +
    `<label>${esc(tr("Set dependencies"))}<textarea data-setdeps maxlength="4000" rows="3" placeholder="${esc(tr("One requirement per line, for the whole set."))}">${esc(editing ? SETEDIT.dependencies : (s.dependencies || []).join("\n"))}</textarea></label>` +
    links(photos, true) +
    `<p class="hint">${esc(tr("Photos to show off the set: links from Imgur, Gyazo, X, Bluesky, Reddit, Postimages, ImgBB, Discord, or a store's own pictures."))}</p>` +
    `<div class="row"><button class="ghost sm" data-setx="photo">Add a photo link...</button></div>` +
    `<div class="row"><button class="primary sm" data-setx="save">${esc(tr("Save"))}</button>` +
    (saved ? `<button class="ghost sm" data-setx="cancel">${esc(tr("Cancel"))}</button>` : "") + `</div>`;
}
/* What's in a set's photos (issue #346): each photo with a numbered mark where each of its products is, and the same
   numbers in a list beside it, each with the product's picture and name. A mark opens the product (its details, where
   this page has its tile; else its store page). Places are kept as 0 to 1000 of the photo's width and height, so the
   marks line up at whatever size it's shown. The photo comes through Hoard (/setphoto), which fetches it from its
   photo site: Hoard's pages load pictures only from Hoard. */
const photoSrc = (s, n) => keyed(`/setphoto/${encodeURIComponent(s.id)}/${n}?p=${(s.photo_p || [])[n] || ""}`);
// A set's products marked on one of its photos, in order: [{n, row, x, y}], each with its row in the set.
function photoMarks(s, url) {
  const rows = new Map(s.items.map(i => [i.key, i]));
  return ((s.marks || {})[url] || []).filter(m => rows.has(m[0])).map((m, i) => ({ n: i + 1, row: rows.get(m[0]), x: m[1], y: m[2] }));
}
// A mark on a photo: its number, where it is, and what it is when pointed at or focused. One with no link (a product
// of your own) is still reached by keyboard, as the set viewer's are: Tab shows what it is, and Enter opens its tile.
function photoMarkHTML(m, tag = "a", extra = "") {
  const where = `left:${m.x / 10}%;top:${m.y / 10}%`, label = tr("{0}: {1}, on {2}", m.n, m.row.name, STORE_NAMES[m.row.store] || m.row.store);
  const linked = tag === "a" && m.row.url;
  return `<${tag} class="pmark" style="${where}" data-pmark="${esc(m.row.key)}" aria-label="${esc(label)}"` +
    (linked ? ` href="${esc(safeUrl(m.row.url))}" target="_blank" rel="noopener noreferrer"` : tag === "a" ? ` tabindex="0" role="button"` : "") + `${extra}>${m.n}` +
    `<span class="pcard" aria-hidden="true">${m.row.pic ? `<img src="${esc(keyed(m.row.pic))}" alt="">` : ""}<b translate="no">${esc(m.row.name)}</b></span></${tag}>`;
}
// Sets added from someone else's link whose photos you chose to see, on this page: their photos are on sites that
// person chose, so Hoard asks those sites for them only when you say so (it tells them you're looking).
const PHOTOS_SHOWN = new Set();
const PHOTOS_BIG = new Set();   // the photos shown larger ("<set id> <photo>"), kept when the page is drawn again (#404)
// A set's photos, each with what's marked on it and a numbered list of those, and Mark products on it...
function setPhotosHTML(s) {
  if (s.from_link && !PHOTOS_SHOWN.has(s.id)) {
    const sites = [...new Set(s.photos.map(u => { try { return new URL(u).hostname; } catch (e) { return ""; } }).filter(Boolean))];
    return `<div class="setphotos-held"><p class="hint">${esc(tr("This set came from someone else's link. Its photos are on {0}, and Hoard fetches them from there only when you choose to see them.", sites.join(", ")))}</p>` +
      `<div class="row"><button class="ghost sm" data-setx="showphotos">${esc(tr(s.photos.length === 1 ? "Show the photo" : "Show the photos"))}</button></div></div>`;
  }
  return `<div class="setphotos-shown">` + s.photos.map((u, n) => {
    const marks = photoMarks(s, u);
    const big = PHOTOS_BIG.has(`${s.id} ${n}`);
    return `<figure class="setphoto${big ? " big" : ""}"><div class="setphoto-pic"><img src="${esc(photoSrc(s, n))}" alt="${esc(tr("Photo {0} of {1}", n + 1, s.photos.length))}" loading="lazy">` +
        marks.map(m => photoMarkHTML(m)).join("") + `</div><figcaption>` +
      (marks.length ? `<ol class="pmarks">` + marks.map(m => `<li><span class="pnum" aria-hidden="true">${m.n}</span>` +
        (m.row.pic ? `<img src="${esc(keyed(m.row.pic))}" alt="" loading="lazy">` : `<span class="pnopic"></span>`) +
        `<span class="pname"><b translate="no">${esc(m.row.name)}</b><small>${esc(STORE_NAMES[m.row.store] || m.row.store)}</small></span>` +
        (m.row.url ? `<a class="linkish" href="${esc(safeUrl(m.row.url))}" target="_blank" rel="noopener noreferrer" data-pmark="${esc(m.row.key)}">${esc(tr("Open"))}</a>` : "") +
        `</li>`).join("") + `</ol>` : `<p class="none">${esc(tr("Nothing marked on it yet."))}</p>`) +
      `<div class="row"><button class="ghost sm" data-setx="markphoto" data-n="${n}">${esc(tr(marks.length ? "Change what's marked..." : "Mark products on it..."))}</button>` +
      `<button class="ghost sm" data-setx="photobig" data-n="${n}">${esc(tr(big ? "Show smaller" : "Show larger"))}</button>` +
      `<a class="linkish" href="${esc(safeUrl(u))}" target="_blank" rel="noopener noreferrer" translate="no">${esc(new URL(u).hostname)}</a></div>` +
      `</figcaption></figure>`;
  }).join("") + `</div>`;
}
// A mark (or its line in the list) opens its product's details, where this page has its tile; else its link opens.
document.addEventListener("click", e => {
  const m = e.target.closest ? e.target.closest(".setphoto [data-pmark]") : null;
  const s = m && SETS && SETS.sets.find(x => x.id === state.set);
  const row = s && s.items.find(i => i.key === m.dataset.pmark);
  // (the Library's tiles go by library key, Downloads' by download: a product in both has each, and either page's)
  const tile = row && ((row.lib != null && document.querySelector(`#grid .slot[data-key="${CSS.escape(String(row.lib))}"]`)) ||
    (row.download != null && document.querySelector(`#grid .slot[data-id="${CSS.escape(String(row.download))}"]`)) || null);
  if (tile) { e.preventDefault(); tile.click(); }
});
// Enter or Space on a mark with no link (role="button"): what a click on it does.
document.addEventListener("keydown", e => {
  const m = (e.key === "Enter" || e.key === " ") && e.target.matches && e.target.matches(".setphoto .pmark[role=button]") ? e.target : null;
  if (m) { e.preventDefault(); m.click(); }
});
/* Mark products on a set's photo (issue #346): choose a product, then click where it is on the photo (or, by
   keyboard, Place puts it in the middle); a chosen mark moves with the arrow keys (Shift for bigger steps) and comes
   off with Delete. Nothing's saved until Save. */
async function markPhoto(s, n) {
  const url = s.photos[n];
  let marks = ((s.marks || {})[url] || []).map(m => [...m]), placing = null;
  const d = document.createElement("div");   // (what's in Hoard's pop-up, drawn here)
  d.innerHTML = `<div class="pm-body"><div class="setphoto-pic pm-edit"><img src="${esc(photoSrc(s, n))}" alt="${esc(tr("Photo {0} of {1}", n + 1, s.photos.length))}"></div>` +
    `<ol class="pm-list"></ol></div><p class="pm-status" role="status" aria-live="polite"></p>`;
  const pic = d.querySelector(".pm-edit"), list = d.querySelector(".pm-list"), status = d.querySelector(".pm-status");
  const rows = s.items;   // (your own, in Local, can be marked too; they aren't shared)
  // A place on the photo, as a whole number from 0 to 1000.
  const clamp = v => Math.max(0, Math.min(1000, Math.round(v)));
  // Draw the marks and the list as they are now (and put the focus back on a mark just moved).
  const draw = focus => {
    pic.querySelectorAll(".pmark").forEach(x => x.remove());
    marks.forEach((m, i) => {
      const row = rows.find(r => r.key === m[0]);
      if (row) pic.insertAdjacentHTML("beforeend", photoMarkHTML({ n: i + 1, row, x: m[1], y: m[2] }, "button", ` type="button"`));
    });
    list.innerHTML = rows.map(r => {
      const at = marks.findIndex(m => m[0] === r.key);
      return `<li class="${placing === r.key ? "placing" : ""}"><span class="pnum" aria-hidden="true">${at < 0 ? "" : at + 1}</span>` +
        `<span class="pname" translate="no">${esc(r.name)}</span>` +
        `<button type="button" class="ghost sm" data-pm-place="${esc(r.key)}" aria-pressed="${placing === r.key}">${esc(tr(at < 0 ? "Place" : "Move"))}</button>` +
        (at < 0 ? "" : `<button type="button" class="linkish" data-pm-off="${esc(r.key)}">${esc(tr("Take off"))}</button>`) + `</li>`;
    }).join("");
    if (focus) { const b = pic.querySelector(`.pmark[data-pmark="${CSS.escape(focus)}"]`); if (b) b.focus(); }
  };
  // Put a product's mark at a place (a new one goes last, so its number is the next).
  const put = (key, x, y) => {
    const m = marks.find(m => m[0] === key);
    if (m) { m[1] = clamp(x); m[2] = clamp(y); } else if (marks.length < 30) marks.push([key, clamp(x), clamp(y)]);
    else { status.textContent = tr("A photo has up to 30 products marked on it."); return; }
    placing = null; draw(key);
    status.textContent = tr("{0} is marked.", rows.find(r => r.key === key).name);
  };
  d.addEventListener("click", e => {
    const place = e.target.closest("[data-pm-place]"), off = e.target.closest("[data-pm-off]");
    if (place) {
      if (e.detail === 0) { const m = marks.find(m => m[0] === place.dataset.pmPlace); put(place.dataset.pmPlace, m ? m[1] : 500, m ? m[2] : 500); return; }
      placing = placing === place.dataset.pmPlace ? null : place.dataset.pmPlace; draw();
      status.textContent = placing ? tr("Now click where it is on the photo.") : "";
      return;
    }
    if (off) { marks = marks.filter(m => m[0] !== off.dataset.pmOff); draw(); return; }
    if (placing && e.target.closest(".pm-edit") && !e.target.closest(".pmark")) {
      const box = pic.getBoundingClientRect();
      put(placing, (e.clientX - box.left) / box.width * 1000, (e.clientY - box.top) / box.height * 1000);
    }
  });
  d.addEventListener("keydown", e => {
    const b = e.target.closest(".pmark"); if (!b) return;
    const m = marks.find(m => m[0] === b.dataset.pmark); if (!m) return;
    const step = e.shiftKey ? 50 : 10, move = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
    if (move) { e.preventDefault(); put(m[0], m[1] + move[0], m[2] + move[1]); }
    else if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); marks = marks.filter(x => x !== m); draw(); }
  });
  draw();
  const { ok: yes } = await HoardUI.dialogs.open({ kind: "host", cls: "pmark-dlg", width: "huge", icon: "pin", content: d, tr,
    title: tr("Mark products on this photo"), ok: tr("Save"), cancel: tr("Cancel"),
    detail: tr("Choose a product, then click where it is on the photo. A chosen mark moves with the arrow keys, and Delete takes it off.") });
  if (yes && await changeSets({ action: "marks", id: s.id, photo: url, marks })) toast(tr("Saved what's marked on the photo."));
}
// Start changing a set's note and photos (none saved yet: as they are).
const setEditStart = s => { if (!SETEDIT || SETEDIT.id !== s.id) SETEDIT = { id: s.id, note: s.note || "", dependencies: (s.dependencies || []).join("\n"), photos: [...s.photos] }; };
document.addEventListener("input", e => { if (e.target.matches("#setView [data-setdeps]") && SETEDIT) SETEDIT.dependencies = e.target.value; });
document.addEventListener("input", e => { if (e.target.matches("#setView [data-setnote]") && SETEDIT) SETEDIT.note = e.target.value; });
// The set's products this page has no tile for: in the Library, ones not yours yet (and your own, which are in
// Downloads); in Downloads, ones not downloaded. Each says where it is, or where to buy it.
function setMoreHTML(s) {
  if (isWish(s)) return `<div id="wishGroups">${wishGroups(s)}</div>`;   // (its tools: above, with its head)
  const here = new Set(T.all().map(a => a.tag_key)), words = norm(state.q).split(/\s+/).filter(Boolean);
  const rest = s.items.filter(i => !here.has(i.key) && words.every(w => norm([i.name, i.creator, i.store].join(" ")).includes(w)));
  const groups = [[tr("In your library, not downloaded"), rest.filter(i => i.owned)], [tr("Not yours yet"), dealsFirst(rest.filter(i => !i.owned && !i.local))],
                  [tr("Your own packages (Local)"), rest.filter(i => !i.owned && i.local && !i.placeholder)],
                  [tr("Placeholders"), rest.filter(i => i.placeholder)]];
  readSetPrices(s);   // (issue #384: the prices of what isn't yours yet, read in the background)
  return groups.filter(([, list]) => list.length).map(([title, list]) =>
    `<h3 class="setmore-h">${esc(title)} <span class="n">${list.length.toLocaleString()}</span></h3>` +
    (list === groups[1][1] ? priceTotal(list, words.length > 0) : "") +
    `<div class="grid">${list.map(i => setExtraTile(s, i)).join("")}</div>`).join("");
}
// A wishlist open: its products in two groups that fold away, what isn't yours yet and what is, in the page's sort,
// narrowed by the filters beside it (its suggested tags, words its products' names share, your tags on the ones you
// have, and its creators), the search and a price range above it, in one of its currencies
const WISH = { set: "", cur: "", min: "", max: "", find: "" };
// The wishlist open, or null.
const openWish = () => { const s = inSets() && state.set && SETS && !SETS.error ? SETS.sets.find(x => x.id === state.set) : null; return s && isWish(s) ? s : null; };
let wishScoped;   // the wishlist the filters were last for ("" none, undefined not known yet)
function wishScope() {   // into a wishlist or out of one, the tags and creator chosen start again: they were another list's.
  if (inSets() && state.set && !SETS) return false;   // (not read yet: once it is, it's where the page was opened)
  const w = openWish(), id = w ? w.id : "";
  // its price range too, before anything of it is counted: another list's would empty its filters (issue #180)
  if (w && WISH.set !== id) Object.assign(WISH, { set: id, cur: "", min: "", max: "", find: "" });
  const changed = wishScoped !== undefined && id !== wishScoped && !!(id || wishScoped);
  if (changed) { state.tags.clear(); state.creator = ""; }
  wishScoped = id;
  return changed;
}
let ownTagsFor = null, ownTags = new Map();
function wishOwnTags(i) {   // your tags on a wishlist's product you have (by the key tags use)
  if (ownTagsFor !== DATA) {
    ownTagsFor = DATA; ownTags = new Map();
    for (const a of T.all()) if (a.tags.length) ownTags.set(a.tag_key, [...new Set([...(ownTags.get(a.tag_key) || []), ...a.tags])]);
  }
  return ownTags.get(i.key) || [];
}
// A wishlist's products that the search and filters let through (skip: a filter left out).
const wishShown = (s, skip) => { const words = norm(state.q).split(/\s+/).filter(Boolean); return s.items.filter(i => wishFits(i, words, skip)); };
// A wishlist's products as the tag filter counts them.
const wishTagItems = s => wishShown(s).map(i => ({ tags: wishOwnTags(i), suggested: i.words || [] }));
function wishCreators(s) {   // the filters' Creators, for a wishlist: its products', with the other filters on
  const n = new Map();
  for (const i of wishShown(s, "creator")) if (i.creator) n.set(i.creator, (n.get(i.creator) || 0) + 1);
  return n;
}
// A store's place in the list of stores, for sorting by store.
const wishStore = st => { const n = Object.keys(STORE_NAMES).indexOf(st); return n < 0 ? 99 : n; };
const WISH_SORTS = {   // the page's Sort; Recently added (and Largest) keep the list's own order, as the store has it
  name: (a, b) => coll.compare(a.name, b.name),
  creator: (a, b) => !a.creator - !b.creator || coll.compare(a.creator, b.creator) || coll.compare(a.name, b.name),
  store: (a, b) => wishStore(a.store) - wishStore(b.store) || coll.compare(a.name, b.name),
};
function wishCurrencies(s) {   // the currencies its prices are in, the most used first
  const n = new Map();
  for (const i of s.items) if (i.price) n.set(i.price.currency, (n.get(i.price.currency) || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]).map(([c]) => c);
}
// Whether a wishlist's product has every word searched for and fits the filters (but skip).
function wishFits(i, words, skip) {
  if (!words.every(w => norm([i.name, i.creator, i.store].join(" ")).includes(w))) return false;
  if (skip !== "creator" && state.creator && i.creator !== state.creator) return false;
  for (const tag of state.tags) if (!(i.words || []).includes(tag) && !wishOwnTags(i).includes(tag)) return false;
  const lo = parseFloat(WISH.min), hi = parseFloat(WISH.max);
  if ((isNaN(lo) && isNaN(hi)) || !featureOn("prices")) return true;   // (Prices turned off: no range either)
  if (!i.price || i.price.currency !== WISH.cur) return false;   // (a range is in one currency: others aren't in it)
  return !(i.price.amount < lo) && !(i.price.amount > hi);
}
// A wishlist's price filter: a currency, and the lowest and highest price.
function wishBar(s) {
  if (WISH.set !== s.id) Object.assign(WISH, { set: s.id, cur: "", min: "", max: "", find: "" });
  if (!featureOn("prices")) return "";
  const curs = wishCurrencies(s);
  if (!curs.includes(WISH.cur)) WISH.cur = curs[0] || "";
  // A price field.
  const num = (k, hint, label) => `<input type="number" min="0" step="any" inputmode="decimal" data-wish="${k}" placeholder="${esc(hint)}" aria-label="${esc(label)}">`;
  const conversion = `<label class="wish-price"><span class="wish-l">${esc(tr("Convert prices to"))}</span><select data-wishconvert><option value="">${esc(tr("Original prices"))}</option>${[...new Set(["USD","EUR","GBP","JPY","KRW","CAD","AUD","CHF","CNY",...curs.filter(c => /^[A-Z]{3}$/.test(c))])].map(c => `<option value="${c}"${WISH_FX.target === c ? " selected" : ""}>${c}</option>`).join("")}</select></label>`;
  const said = (WISH_FX.error ? `<p class="hint" role="status">${esc(WISH_FX.error)}</p>` : WISH_FX.target && WISH_FX.data ? `<p class="hint">${esc(tr("Estimated with Frankfurter's reference rates from {0}. The price and fees at checkout may differ.", WISH_FX.data.date))}${WISH_FX.data.stale ? " " + esc(tr("Using older saved rates.")) : ""}</p>` : "");
  return !curs.length ? "" : `<div class="wishbar">` + conversion +
    (`<div class="wish-price" role="group" aria-label="${esc(tr("Price range"))}"><span class="wish-l">${esc(tr("Price"))}</span>` +
      num("min", tr("From"), tr("Lowest price")) + `<span aria-hidden="true">–</span>` + num("max", tr("To"), tr("Highest price")) +
      (curs.length > 1 ? `<select data-wish="cur" aria-label="${esc(tr("Currency"))}">${curs.map(c => `<option value="${esc(c)}"${c === WISH.cur ? " selected" : ""} translate="no">${esc(c)}</option>`).join("")}</select>`
        : `<span translate="no">${esc(curs[0])}</span>`) +
      `<button class="linkish" data-setx="wclear" hidden>${esc(tr("Clear"))}</button></div>`) + `</div>` + said;
}
// An amount of money in a currency, as this page's language writes it ("¥12,300", "$45.50", "$12"); a code Intl doesn't
// know is written after the number.
function money(amount, currency) {
  const whole = Math.abs(amount - Math.round(amount)) < 0.005;   // ($12, as the store writes it, not $12.00)
  try { return new Intl.NumberFormat(document.documentElement.lang || "en", { style: "currency", currency, ...(whole ? { minimumFractionDigits: 0, maximumFractionDigits: 0 } : {}) }).format(amount); }
  catch (e) { return `${amount.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${currency}`; }
}
// Issue #381: what products not yours yet cost in all: per currency (or, with Convert prices to, one estimate in
// that currency), and how many have no price. shown: whether a filter or search narrows them ("of those shown").
function priceTotal(list, shown) {
  if (!featureOn("prices")) return "";
  const priced = list.filter(i => i.price && typeof i.price.amount === "number" && i.price.currency);
  const none = list.length - priced.length;
  if (!priced.length) return "";
  const conv = priced.map(i => convertedPrice(i.price));
  let text;
  if (WISH_FX.target && conv.every(a => a != null)) text = "≈ " + money(conv.reduce((a, b) => a + b, 0), WISH_FX.target);
  else {
    const by = new Map();
    for (const i of priced) by.set(i.price.currency, (by.get(i.price.currency) || 0) + i.price.amount);
    text = [...by].sort((a, b) => b[1] - a[1]).map(([c, a]) => money(a, c)).join(" + ");
  }
  return `<p class="price-total"><span>${esc(shown ? tr("Total of those shown") : tr("Total"))}</span> <strong translate="no">${esc(text)}</strong>` +
    (none ? ` <span class="hint">${esc(tr(none === 1 ? "1 without a price" : "{0} without a price", none))}</span>` : "") + `</p>`;
}
const PRICES_ASKED = new Set();   // (the sets whose prices this page has asked for)
// Issue #384: a set's products not yours yet, priced from each one's public page (once a day at most, in the
// background, as Add products by link reads a page); asked once a page per set, and the set drawn again when done.
async function readSetPrices(s) {
  if (isWish(s) || PRICES_ASKED.has(s.id) || !s.items.some(i => !i.owned && !i.local && !i.price && i.url)) return;
  PRICES_ASKED.add(s.id);
  const r = await apiPost("/api/sets/prices", { id: s.id });
  if (!r.ok || !r.data.started) return;
  for (let n = 0; n < 40; n++) {   // (each product's page a second or so apart: a set of 30 in under a minute)
    await new Promise(ok => setTimeout(ok, 5000));
    let now;   // (looked at quietly: the page is drawn again only once they're in, not every few seconds)
    try { now = ((await (await api("/api/sets", { cache: "no-store" })).json()).sets || []).find(x => x.id === s.id); }
    catch (e) { continue; }
    if (!now) return;
    if (now.priced !== s.priced) { await loadSets(); return; }
  }
}
// A wishlist's products in groups: to buy, owned and downloaded, each folded open or closed.
function wishGroups(s) {
  const shown = wishShown(s);
  if (WISH_SORTS[state.sort]) shown.sort(WISH_SORTS[state.sort]);
  // One of a wishlist's groups.
  const group = (id, title, list) => {
    const open = (UI.sections || {})[`wish-${id}`] !== false;
    const narrowed = !!(WISH.min || WISH.max || norm(state.q).trim() || state.creator || state.tags.size);
    return `<details class="wishgroup" data-fold="wish-${id}"${open ? " open" : ""}><summary>${esc(title)} <span class="n">${list.length.toLocaleString()}</span></summary>` +
      (id === "buy" ? priceTotal(list, narrowed) : "") +
      (list.length ? `<div class="grid">${list.map(i => setExtraTile(s, i)).join("")}</div>` : `<p class="none">${esc(tr("Nothing here matches."))}</p>`) + `</details>`;
  };
  return group("buy", tr("Not yours yet"), dealsFirst(shown.filter(i => !i.owned && !i.local))) +   // (new deals first: #472)
    group("yours", tr("Yours already"), shown.filter(i => i.owned || i.local));
}
function wishChanged() {   // the price range changed: the groups and filters again (the bar stays as it is, so typing
  const s = openWish(), box = $("#wishGroups");   // isn't interrupted)
  if (!s || !box) return;
  box.innerHTML = wishGroups(s);
  setMoreShown = null;   // (drawn again whole next time, or emptied: "" is what the list of sets has there)
  T.facets();
  const clear = $('#setView [data-setx="wclear"]');
  if (clear) clear.hidden = !(WISH.min || WISH.max);
}
// A product's page on a site that isn't one of the stores (a Jinxxy list can send you to one): plain https on a
// public name, as Hoard keeps it (sets.outside_link)
const outsideUrl = u => {
  const s = safeUrl(u); if (!s) return "";
  const x = new URL(s);
  return x.protocol === "https:" && !x.username && !x.password && (!x.port || x.port === "443") && x.hostname.includes(".") &&
    !/^[\d.]+$/.test(x.hostname) && !x.hostname.startsWith("[") ? s : "";
};
const BIN_ICON = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
  '<path d="M2.5 4.5h11M6.5 4.5V3h3v1.5M4 4.5l.7 8.6a1 1 0 0 0 1 .9h4.6a1 1 0 0 0 1-.9l.7-8.6"/></svg>';
// Issue #469: a product's tags on its tile in an open set, with Show product tags on: yours, then its creator's (a
// product you don't have: the creator's tags the set remembered, or was shared with). null otherwise.
function setTags(a) {
  if (!UI.set_tags || !inSets() || !state.set) return null;
  return [...new Set([...(a.tags || []), ...(a.store_tags || [])])];
}
const TARGET_ICON = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true">' +
  '<circle cx="8" cy="8" r="5.5"/><circle cx="8" cy="8" r="2.2"/></svg>';
// Issue #457: a wishlist product's Target button: the target price you set on it (met when it costs that or less now),
// or Target, to set one. Only for one with a price, not yours yet, while Prices is on.
function targetButton(s, i) {
  if (!isWish(s) || i.owned || i.local || !i.price || !featureOn("prices")) return "";
  const t = i.target, met = t && t.currency === i.price.currency && i.price.amount <= t.amount;
  const said = t ? (t.currency ? money(t.amount, t.currency) : t.amount.toLocaleString()) : "";
  return `<button class="ext-target${t ? " set" : ""}${met ? " met" : ""}" data-setx="target" data-key="${esc(i.key)}" ` +
    `title="${esc(t ? tr("Target price: {0}", said) : tr("Set a target price, and hear when it's that or less"))}" ` +
    `aria-label="${esc(t ? tr("Target price for {0}: {1}", i.name, said) : tr("Set a target price for {0}", i.name))}">` +
    `${TARGET_ICON}<span translate="no">${esc(t ? said : tr("Target"))}</span></button>`;
}
// A price as typed (issue #457's target price): "1,500" and "1.500" are thousands, "20,13" and "20.13" a price with
// cents; NaN when it isn't one.
function typedPrice(text) {
  let t = String(text || "").replace(/[\s\u00a0'’]/g, "").replace(/[^\d.,]/g, "");
  const last = Math.max(t.lastIndexOf(","), t.lastIndexOf("."));
  if (last >= 0 && t.length - last - 1 > 0 && t.length - last - 1 <= 2) t = t.slice(0, last).replace(/[.,]/g, "") + "." + t.slice(last + 1);
  else t = t.replace(/[.,]/g, "");
  return t ? Number(t) : NaN;
}
// A product in a set or wishlist: its store, whether you own it, and where to buy it when you don't.
function setExtraTile(s, i) {
  const away = !i.owned && !i.local && !storeUrl(i.store, i.url) ? outsideUrl(i.elsewhere) : "";
  const store = i.placeholder ? tr("Placeholder asset") : away ? new URL(away).hostname.replace(/^www\./, "") : STORE_NAMES[i.store] || (i.local ? "Local" : i.store);
  const buy = !i.owned && !i.local ? storeUrl(i.store, i.url) || away : "";
  const href = i.download != null ? `/downloads#open=${+i.download}`   // (Hoard's own pages, or the store's, checked)
    : i.owned && i.lib ? `/#store=Sets&set=${encodeURIComponent(s.id)}&open=${encodeURIComponent(i.lib)}` : buy;
  const what = i.placeholder ? "" : i.download != null ? tr("Downloaded") : i.owned ? tr("In your library") : i.local ? tr("Not in Local now") : buy ? tr("Buy on {0}", store) : tr("No store link");
  const price = !i.owned && !i.local ? priceHTML(i) : "";
  const tags = setTags({ store_tags: i.tags });
  const inner = `<span class="art">${i.pic ? setPic(i.pic) : setPlaceholder(i.name, i.creator)}${i.placeholder ? "" : notch(i.store || "local", [])}${i.adult ? ADULT_MARK : ""}</span>` +
    `<span class="nm-t" translate="no">${esc(i.name)}</span><span class="cr" translate="no">${esc(i.creator ? tr("by {0}", i.creator) + " · " : "")}${esc(store)}</span>` +
    (tags && tags.length ? `<span class="tile-tags" translate="no">${tags.map(t => `<span>${esc(t)}</span>`).join("")}</span>` : "");
  return `<div class="slot ext${buy ? " wanted" : ""}${i.placeholder ? " planned" : ""}${i.adult ? " adult" : ""}">` +
    (href === buy && buy ? `<a class="ext-main" href="${esc(safeUrl(buy))}" target="_blank" rel="noopener noreferrer">${inner}</a>`
      : href ? `<a class="ext-main" href="${esc(safeUrl(new URL(href, location.href).href))}">${inner}</a>` : `<span class="ext-main">${inner}</span>`) +
    (i.placeholder ? `<span class="ext-ph"><select data-placeholdertarget aria-label="${esc(tr("Replace with a product in this set"))}"><option value="">${esc(tr("Choose a product"))}</option>${s.items.filter(x => !x.placeholder).map(x => `<option value="${esc(x.key)}">${esc(x.name)}</option>`).join("")}</select><button class="ghost sm" data-setx="resolveplaceholder" data-key="${esc(i.key)}">${esc(tr("Replace placeholder"))}</button></span>` : "") +
    (price ? `<span class="ext-price">${price}${targetButton(s, i)}</span>` : "") +
    `<span class="ext-row"><span class="ext-what">${esc(what)}${href === buy && buy ? `<span class="visually-hidden"> ${esc(tr("(opens in your browser)"))}</span>` : ""}</span>` +
    `<button class="ext-out" data-setx="out" data-key="${esc(i.key)}" title="${esc(tr(isWish(s) ? "Take it off this wishlist" : "Take it out of the set"))}" ` +
      `aria-label="${esc(tr(isWish(s) ? "Take {0} off this wishlist" : "Take {0} out of the set", i.name))}">${BIN_ICON}<span>${esc(tr("Remove"))}</span></button></span></div>`;
}
// Drawn with the page (render): the set tiles, or the open set's head and the rest of its products. Each part is put
// in again only when it changes, so a note being written isn't lost when the page is drawn again.
function drawSets() {
  const view = $("#setView"), more = $("#setMore"), on = inSets();
  view.hidden = more.hidden = !on;
  let head = "", rest = "";
  if (on) {
    if (!SETS || SETS.for !== DATA) loadSets();   // (once each time the page reads everything)
    const s = SETS && state.set ? SETS.sets.find(x => x.id === state.set) : null;
    if (SETS && SETS.for === DATA && state.set && !s && !SETS.error) { state.set = ""; T.render(); return; }   // (deleted)
    head = !SETS || (state.set && !s) ? `<p class="none">${esc(tr("Reading your sets..."))}</p>` : s ? setHead(s) : setsRoot();
    rest = s ? setMoreHTML(s) : "";
  }
  if (head !== setViewShown) { view.innerHTML = head; setViewShown = head; wishToolsNow(); }
  if (rest !== setMoreShown) { more.innerHTML = rest; setMoreShown = rest; }
  showSpots();   // (what's new on a set's page, after an update: issue #244)
}
// How many sets you have, in words.
// Sets and Wishlists' heading: what's there, as its tab counts it (wishlists too, when there are any: the tab said 2
// over a heading that said "1 set").
function setsCountText() {
  const all = DATA.sets || [], w = all.filter(isWish).length, n = all.length - w;
  const sets = tr(n === 1 ? "1 set" : "{0} sets", n.toLocaleString());
  return !w ? sets : tr(n === 1 ? (w === 1 ? "1 set and 1 wishlist" : "1 set and {1} wishlists")
                                : (w === 1 ? "{0} sets and 1 wishlist" : "{0} sets and {1} wishlists"), n.toLocaleString(), w.toLocaleString());
}
// A picture from this computer, made small enough to keep (at most 640 pixels across): a data: address, or "". PNG when
// it has see-through parts, else JPEG: both show in Hoard for Unity too.
async function choosePicture() {
  const input = Object.assign(document.createElement("input"), { type: "file", accept: "image/png,image/jpeg,image/webp,image/gif" });
  const file = await new Promise(resolve => {
    input.addEventListener("change", () => resolve(input.files[0] || null), { once: true });
    input.addEventListener("cancel", () => resolve(null), { once: true });
    input.click();
  });
  return file ? pictureData(file) : "";
}
// A picture (a file chosen, dropped or pasted) made small enough to keep, as choosePicture says: a data: address, or ""
// when it can't be read (and it says so).
async function pictureData(file) {
  let img;
  try { img = await createImageBitmap(file); } catch (e) { toast("That picture couldn't be read."); return ""; }
  const scale = Math.min(1, 640 / Math.max(img.width, img.height));
  const c = Object.assign(document.createElement("canvas"), { width: Math.max(1, Math.round(img.width * scale)), height: Math.max(1, Math.round(img.height * scale)) });
  const g = c.getContext("2d");
  g.drawImage(img, 0, 0, c.width, c.height);
  img.close();
  const px = g.getImageData(0, 0, c.width, c.height).data;
  let clear = false;
  for (let n = 3; n < px.length && !clear; n += 4) clear = px[n] < 255;
  let url = clear ? c.toDataURL("image/png") : c.toDataURL("image/jpeg", 0.88);
  if (url.length > 600000) url = c.toDataURL("image/jpeg", 0.8);   // (a big see-through picture)
  return url;
}
/* Short links (hoard/shortlinks.py): a set's code, locked here with AES-GCM and a random 128-bit key before Hoard
   sends it to its share server, which keeps it 14 days. The key is only ever in the link, after its "#"; the server
   can't read the set. site/set.js unlocks it the same way (a test checks the two agree). */
const SHORT_LINK = /(?:^|#)S1\.([0-9A-Za-z]{10})\.([A-Za-z0-9_-]{22})$/;
const LOCKED_AS = new TextEncoder().encode("Hoard set S1");   // (what it's locked as: a key opens only a set)
// Bytes as URL-safe base64.
const b64u = bytes => {
  let t = "";
  for (let n = 0; n < bytes.length; n += 0x8000) t += String.fromCharCode(...bytes.subarray(n, n + 0x8000));
  return btoa(t).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
};
// URL-safe base64 as bytes.
const unb64u = t => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), c => c.charCodeAt(0));
// A shared set's code, encrypted with its key (AES-GCM), for the short link's server.
async function lockSet(code, key) {
  const k = await crypto.subtle.importKey("raw", unb64u(key), "AES-GCM", false, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const sealed = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: LOCKED_AS }, k, new TextEncoder().encode(code)));
  const out = new Uint8Array(12 + sealed.length);
  out.set(iv); out.set(sealed, 12);
  return b64u(out);
}
// A shared set's code, decrypted with the key from its short link.
async function unlockSet(data, key) {
  const bytes = unb64u(data), k = await crypto.subtle.importKey("raw", unb64u(key), "AES-GCM", false, ["decrypt"]);
  return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData: LOCKED_AS }, k, bytes.subarray(12)));
}
const canLock = () => !!(window.crypto && crypto.subtle);   // (a page on 127.0.0.1 has it; one opened by its LAN address over http doesn't)
const NO_LOCK = "This browser can't lock a set for a short link here. Share it from Hoard on the computer it runs on.";
const NO_UNLOCK = "This browser can't open a short link here. Add the set from Hoard on the computer it runs on.";
// A date, written out.
const day = seconds => new Date(seconds * 1000).toLocaleDateString(document.documentElement.lang || "en", { year: "numeric", month: "long", day: "numeric" });
// The set behind a short link someone shared (Add a shared set): its code, or "" when it can't be had (said why,
// with say: a toast, or how the import is going's card)
async function openShortLink(text, say = toast) {
  const m = text.replace(/\s+/g, "").match(SHORT_LINK);
  if (!canLock()) { say(tr(NO_UNLOCK)); return ""; }
  const r = await apiPost("/api/sets", { action: "open-short", short: m[1] });
  if (!r.ok) { say(tr(r.data.error || "That short link couldn't be opened.")); return ""; }
  try { return await unlockSet(r.data.data, m[2]); }
  catch (e) { say(tr("That short link's key doesn't open its set. Copy the whole link and try again.")); return ""; }
}
/* Issue #467: a message to paste where you share a set, since a link pasted in a chat can't show the set's name (its
   key is after the "#", which a link preview never gets, and the share server can't read the set): its name, how many
   products, its link, and when the link stops working. For Discord, the time in Discord's own markup, which each
   reader sees in their own time zone, as a date and as "in 13 days"; anywhere else, written out with its time zone. */
// A set's name as Discord shows it: its own markdown taken as letters, and @everyone or @here never a mention.
const discordText = name => String(name).replace(/[\\*_~|`>#\[\]()-]/g, c => "\\" + c).replace(/@(everyone|here)/gi, "@\u200b$1");
// A moment (in seconds), written out with its time zone, in the page's language.
const whenZoned = seconds => new Date(seconds * 1000).toLocaleString(document.documentElement.lang || "en",
  { year: "numeric", month: "long", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short" });
// The message for a set: discord, with Discord's markup; else plain.
function shareMessage(name, count, link, expires, discord) {
  const until = !expires ? "" : discord ? tr("This link works until {0} ({1}).", `<t:${expires}:F>`, `<t:${expires}:R>`)
                                        : tr("This link works until {0}.", whenZoned(expires));
  return [`${discord ? `**${discordText(name)}**` : name} · ${tr(count === 1 ? "1 product" : "{0} products", count)}`, link, until]
    .filter(Boolean).join("\n");
}
// What Share does, before it's chosen: the set goes to Hoard's share server, for a while.
const SHARE_HOW = "Share the set as a short link. A locked copy of it is kept on Hoard's share server for 14 days, and only the link opens it.";
// A set's link to share (issue #162: only a short link, as a set's own long link was too long to pass around): made
// here, then copied, opened, updated (which keeps it {days} more days, by hand) or deleted
function showShare(s, got) {
  const d = document.createElement("div");   // (what's in Hoard's pop-up, drawn here)
  const left = got.left_out ? `<p class="hint">${esc(tr(got.left_out === 1 ? "1 product isn't included, because your own packages (Local) and hidden products stay on this computer."
    : "{0} products aren't included, because your own packages (Local) and hidden products stay on this computer.", got.left_out))}</p>` : "";
  d.innerHTML = left + `<section class="shortlink" aria-label="${esc(tr("Short link"))}"></section>`;
  const box = d.querySelector(".shortlink");
  // Draw the short link (or why there's none, and splitting the set so each part fits).
  const drawShort = () => {
    const sh = got.short, days = got.short_days || 14, big = got.fits === false;
    // too big for one short link: split into sets that each fit (the set itself stays), and share each of those
    const split = !big ? "" : got.why   // (one product too big on its own: splitting wouldn't help, issue #178)
      ? `<p class="share-big"><b>${esc(tr("This set is too big for one short link."))}</b> ${esc(tr(got.why))}</p>`
      : `<p class="share-big"><b>${esc(tr("This set is too big for one short link."))}</b> ` +
        `${esc(tr("A short link holds about 500 products, depending on their names and links. Split it into {0} sets that each fit, and share each one. This set stays as it is.", got.parts))}</p>` +
        `<div class="ask-row"><button class="primary" type="button" data-short="split">${esc(tr("Split into {0} sets", got.parts))}</button></div>`;
    box.innerHTML = sh
      ? `<p><input readonly value="${esc(sh.link)}" aria-label="${esc(tr("The set's short link"))}" style="width:100%;box-sizing:border-box" translate="no"></p>` +
        `<p class="hint">${esc(tr("It works until {0}.", day(sh.expires)))} ${esc(tr("Until then, a locked copy of the set is kept on Hoard's share server, and only this link opens it."))} ${esc(big ? "" : tr(sh.changed
          ? "The set has changed since then. Update the link to share it as it is now." : "Updating it keeps it {0} days from today.", days))}</p>` +
        `<div class="ask-row"><button class="ghost danger" type="button" data-short="delete">Delete the short link</button>` +
        `<a class="ghost" href="${esc(safeUrl(sh.link))}" target="_blank" rel="noopener noreferrer">Open it</a>` +
        (big ? "" : `<button class="${sh.changed ? "primary" : "ghost"}" type="button" data-short="update">Update the link</button>`) +
        `<button class="${sh.changed || big ? "ghost" : "primary"}" type="button" data-copy="short">Copy the short link</button></div>` +
        `<div class="ask-row share-msg"><span class="hint">${esc(tr("A message to paste into a chat, with the set's name and when the link expires:"))}</span>` +
        `<button class="ghost sm" type="button" data-copy="discord">Copy a message for Discord</button>` +
        `<button class="ghost sm" type="button" data-copy="message">Copy a message</button></div>` + split
      : big ? split
      : `<p class="hint">${esc(tr("A set is shared as a short link, which you can update to keep it going."))} ` +
        `${esc(tr("A short link keeps a locked copy of the set on Hoard's share server for {0} days. Only the link opens it, because the key is in the link and is never sent to the server. You can delete it whenever you like.", days))}</p>` +
        `<div class="ask-row"><button class="primary" type="button" data-short="make">Make a short link</button></div>`;
  };
  drawShort();
  const control = {};   // (closes it from here, once the set is split)
  d.addEventListener("click", async e => {
    const c = e.target.closest("[data-copy]"), act = e.target.closest("[data-short]");
    if (c) {
      const how = c.dataset.copy, sh = got.short;
      const text = how === "short" ? sh.link : shareMessage(s.name, got.count, sh.link, sh.expires, how === "discord");
      try {
        await navigator.clipboard.writeText(text);
        toast(how === "short" ? "Copied the short link." : how === "discord" ? tr("Copied a message for Discord. Paste it there.") : tr("Copied a message. Paste it wherever you're sharing the set."));
      }
      catch (err) { box.querySelector("input").select(); }
      return;
    }
    if (!act || act.disabled) return;
    if (act.dataset.short === "delete") {
      if (!await ask("Delete this set's short link? Anyone who opens it will see that it's gone.", "Delete", true)) return;
      act.disabled = true;
      const r = await apiPost("/api/sets", { action: "unshort", id: s.id });
      act.disabled = false;
      if (!r.ok) { toast(r.data.error || "The short link couldn't be deleted."); return; }
      got.short = null; drawShort(); toast("Deleted the short link.");
      return;
    }
    if (act.dataset.short === "split") {
      act.disabled = true;
      const r = await apiPost("/api/sets", { action: "split", id: s.id });
      act.disabled = false;
      if (!r.ok) { toast(r.data.error || "That set couldn't be split."); return; }
      control.close("no");
      toast(tr("Made {0} sets from {1}, each small enough to share. Share each one from its tile.", r.data.made.length, s.name));
      await T.reload();
      return;
    }
    if (!canLock()) { toast(NO_LOCK); return; }
    act.disabled = true;
    const key = got.short ? got.short.code.split(".")[2] : b64u(crypto.getRandomValues(new Uint8Array(16)));
    const r = await apiPost("/api/sets", { action: "short", id: s.id, code: got.code, key, data: await lockSet(got.code, key) });
    act.disabled = false;
    if (!r.ok) { toast(r.data.error || "The short link couldn't be made."); return; }
    const was = got.short;
    got.short = r.data.short; drawShort();
    toast(tr(was ? "Updated the short link. It works until {0}." : "Made a short link. It works until {0}.", day(got.short.expires)));
    box.querySelector("input").select();
  });
  HoardUI.dialogs.open({ kind: "host", cls: "share", width: "mid", icon: "link", title: s.name, nameTitle: true, content: d, control, tr,
    detail: tr(got.count === 1 ? "Anyone with this link can see the product in this set, where to buy it, and your note and photos."
      : "Anyone with this link can see the {0} products in this set, where to buy each one, and your note and photos.", got.count) + " " +
      tr("To add the set to their own Hoard, they choose Add a shared set in Sets and paste the link."),
    cancel: tr("Close"), ok: "" });   // (its link's own buttons, and Close; the keyboard starts on the link, or on Make a short link)
}
// Share a set: its code, and a short link to it.
async function shareSet(s) {
  const r = await apiPost("/api/sets", { action: "share", id: s.id });
  if (!r.ok) { toast(r.data.error || "That set couldn't be shared."); return; }
  showShare(s, r.data);
}
// The products in sets that are yours but not downloaded.
const notDownloaded = list => [...new Set(list.flatMap(s => s.items.filter(i => i.owned && i.download == null).map(i => i.key)))];
// what of a set is downloaded, as New project with these takes products (issue #195)
const setDownloaded = s => (s && s.items || []).filter(i => i.download != null).map(i => ({ tag_key: i.key, name: i.name }));
function newProjectWithSet(s) {   // Projects' New project, with the set's downloaded products in it
  const list = setDownloaded(s);
  if (!list.length) { toast(tr("Nothing in {0} is downloaded yet.", s.name)); return; }
  return newProjectWith(list);
}
// Choose a picture for a set's tile.
async function setPicture(s) {
  const image = await choosePicture();
  if (image && await changeSets({ action: "picture", id: s.id, image })) toast("Its tile shows that picture now.");
}
// Rename a set.
async function renameSet(s) {
  const name = await askName("Rename the set", s.name);
  if (name && name !== s.name) changeSets({ action: "rename", id: s.id, name });
}
// Delete sets, once you say so (their short links stop working too).
async function deleteSets(list) {
  const shorts = list.filter(s => s.short).length;
  if (!list.length || !await ask((list.length === 1 ? tr("Delete the set {0}? The products in it stay as they are.", list[0].name)
                                  : tr("Delete these {0} sets? The products in them stay as they are.", list.length)) +
                                 (shorts ? " " + tr(shorts > 1 ? "Their short links are deleted too." : list.length === 1 ? "Its short link is deleted too."
                                                     : "One of them has a short link, which is deleted too.") : ""),
                                 "Delete", true)) return;
  let kept = 0;
  for (const s of list) {
    const r = await apiPost("/api/sets", { action: "delete", id: s.id });
    if (!r.ok) { toast(r.data.error || "That set couldn't be changed."); break; }
    kept = Math.max(kept, r.data.kept_short || 0);
  }
  if (kept) toast(tr("Hoard's share server couldn't be reached, so a short link wasn't deleted. It stops working on {0}.", day(kept)));
  sel.ids.clear();
  if (list.some(s => s.id === state.set)) state.set = "";
  await T.reload();
}
// what can be done to the sets chosen on the Sets tab (the selection bar, and a right-click on a set's tile)
const SET_TILE_ACTIONS = () => {
  const one = sel.ids.size === 1, got = chosenItems(), missing = notDownloaded(got);
  return { main: [], groups: [{ name: "Sets", items: [
    ...(one ? [{ label: "Open", run: list => showSet(list[0].id) }, { label: "Share...", run: list => shareSet(list[0]) }] : []),
    ...(missing.length ? [{ label: tr(missing.length === 1 ? "Download the 1 not yet downloaded" : "Download the {0} not yet downloaded", missing.length),
                            raw: true, run: list => T.download(notDownloaded(list)) }] : []),
    ...(one && featureOn("projects") && setDownloaded(got[0]).length ? [{ label: "New project with this set...", run: list => newProjectWithSet(list[0]) }] : []),
    ...(one ? [{ label: "Choose a picture...", run: list => setPicture(list[0]) }, { label: "Rename", run: list => renameSet(list[0]) }] : []),
    { label: one ? "Delete" : "Delete these sets", danger: true, run: deleteSets }] }] };
};
/* Issue #417: a set's or wishlist's JSON file (Export JSON..., #354) comes in as Import JSON... brings one, chosen
   there or dropped anywhere on Hoard's window (several at once each come in), and Hoard opens it. What's in a file
   says whether it's one ("format": "hoard-set"), so a .json that isn't (a creator's settings) is left to the rest of
   the drop. Only the first few .json files dropped are looked in: a folder of a Unity project has hundreds. What came
   in and what didn't is said at the end, together, so one message never hides another. */
const SET_FILE_MOST = 16000000, SET_FILES_LOOKED_IN = 50;
// Import the sets and wishlists among these files, open the one imported last, and say what came in and what was
// refused (with also, when there are files that aren't sets); returns the files that aren't sets. How it's going
// shows in a card from the first set's file found (issue #470): each file in turn, of how many, then how it went.
async function importSetFiles(files, also = "") {
  const rest = [], refused = [], off = new Set();   // (off: a part asked to be turned on, and left off)
  let looked = 0, made = null, n = 0, card = null;
  const jsons = Math.min(files.filter(f => /\.json$/i.test(f.name)).length, SET_FILES_LOOKED_IN);
  // The card, shown from the first set's file found (a .json that isn't one is left to the rest of the drop, without it).
  const shown = () => card || (card = HoardUI.progress.start({ title: tr("Importing sets and wishlists"), tr }));
  for (const file of files) {
    const json = /\.json$/i.test(file.name);
    if (json && file.size > SET_FILE_MOST) { shown(); refused.push(`${file.name}: ${tr("That JSON file is too large.")}`); continue; }
    let raw = null;
    if (json && looked++ < SET_FILES_LOOKED_IN) {
      if (card) card.stage(tr("Reading {0}...", file.name), looked - 1, jsons);
      try { raw = JSON.parse(await file.text()); } catch (e) { raw = null; }   // (not JSON: not a set)
    }
    if (!raw || typeof raw !== "object" || raw.format !== "hoard-set") { rest.push(file); continue; }
    shown().stage(tr("Importing {0}...", file.name), looked - 1, jsons);
    const needs = raw.set && raw.set.kind === "wishlist" ? "wishlists" : "sets";   // (a set's file: its part, on)
    if (!featureOn(needs) && (off.has(featureAsked(needs)) || !await featureNeeded(needs))) {
      const asked = featureAsked(needs);   // (the part asked about, and left off: not asked about again in this drop)
      off.add(asked);
      refused.push(`${file.name}: ${tr("{0} is turned off, so it wasn't imported.", tr(featureList().find(f => f.key === asked).title))}`);
      continue;
    }
    const r = await apiPost("/api/sets", { action: "import-json", file: raw });
    if (!r.ok) { refused.push(`${file.name}: ${tr(r.data.error || "The set couldn't be imported.")}`); continue; }
    made = { id: r.data.made, name: (r.data.imported || {}).name || String((raw.set || {}).name || "") };
    n++;
  }
  if (n) {
    card.stage(tr("Opening it..."), jsons, jsons);
    try { await T.reload(); showSet(made.id); }   // (the Sets tab reads its sets again with the page)
    catch (e) { /* (imported all the same: it shows when the page next reads its sets) */ }
  }
  if (card) {   // (what came in and what didn't, together: one never hides another)
    const last = made;
    card.finish({ said: n === 1 ? tr("Imported {0}.", made.name) : n ? tr("Imported {0} sets and wishlists.", n) : tr("Nothing was imported."),
                  more: [...refused, rest.length ? also : ""], how: !refused.length ? "ok" : n ? "warn" : "error",
                  act: n === 1 ? { label: tr("Open it"), run: () => showSet(last.id) } : null });
  } else if (rest.length && also) toast(also);   // (no set's file among them: what the rest are for, as before)
  return rest;
}
/* Issue #456: files dropped on Hoard's window from a file manager (File Explorer, Finder, Files...) that aren't a
   set's JSON file or a saved store page (an asset's .zip, a .unitypackage) are offered to Local, each as a product of
   its own, with its name and its page on a store if you like (HoardUI.localdrop, in Svelte). Hoard keeps its own copy:
   the files dropped stay where they are. Works from the Library and from Downloads, with or without a sync folder. */
async function dropToLocal(files) {
  if (!files.length || !await featureNeeded("local")) return;
  const added = await HoardUI.localdrop.open({ files, tr, post: apiPost, size: sizeText });
  if (added) await afterQueuedJob(added, "add-local", () => load(true));   // (closed: nothing was added)
}
// Do what a click in Sets and Wishlists says: open a set, select one, or one of its buttons.
async function setAct(e) {
  const open = e.target.closest("[data-setopen]");
  if (open && selectClick(e, open)) return;   // (chosen, not opened: Select, Ctrl or Shift)
  if (open) { showSet(open.dataset.setopen); return; }
  const b = e.target.closest("[data-setx]"); if (!b) return;
  const act = b.dataset.setx;
  if (act === "importjson") {
    const input = document.createElement("input"); input.type = "file"; input.accept = ".json,application/json";
    input.onchange = async () => {
      const file = input.files[0]; if (!file) return;
      await importSetFiles([file], tr("Choose a Hoard set JSON file (version 1)."));
    };
    input.click(); return;
  }
  if (act === "exportjson") {
    // Hoard writes the file itself, and shows it (issue #405: its window turns away a page's downloads)
    const r = await apiPost("/api/sets", { action: "export-json", id: state.set });
    if (!r.ok) { toast(tr(r.data.error || "The set couldn't be exported.")); return; }
    toast(tr("Exported as {0}, in {1}.", r.data.saved, r.data.where));
    return;
  }
  if (act === "back") { showSet(""); return; }
  if (act === "new") {
    const name = await askName("Name the new set");
    if (!name) return;
    const done = await changeSets({ action: "create", name, items: [] });
    if (done && done.made) { showSet(done.made); toast("Now add products: select them in the Library or Downloads, then choose Sets in the selection bar."); }
    return;
  }
  if (act === "newwish") {   // one of your own, product by product: add them as you'd add to a set
    const name = await askName("Name the new wishlist");
    if (!name) return;
    const done = await changeSets({ action: "create", name, items: [], kind: "wishlist" });
    if (done && done.made) { showSet(done.made); toast("Now add products: select them in the Library or Downloads, then choose Sets in the selection bar, or add a shared set's products."); }
    return;
  }
  if (act === "readwish" || act === "reread") { readWishlists(act === "reread" ? [b.dataset.store] : null); return; }
  if (act === "quickwish") { readWishlists([b.dataset.store], b.dataset.list); return; }
  if (act === "mix") { mixAndMatch(); return; }
  if (act === "importwish") { importWishlists(); return; }
  if (act === "import") { addSharedSet(); return; }
  if (act === "copysender") {   // Send to Hoard (issue #413), for a bookmark in your usual browser
    try { await navigator.clipboard.writeText(sendToHoardUrl()); toast(tr("Copied. Make a bookmark in your usual browser and paste this in as its address.")); }
    catch (e) { toast(tr("Couldn't copy it here. Get it from its page instead and drag it to your bookmarks bar from there.")); }
    return;
  }
  const s = SETS && SETS.sets.find(x => x.id === state.set); if (!s) return;
  if (act === "addplaceholder") {
    const name = await askName("Describe the placeholder asset");
    if (name) await changeSets({action: "placeholder-add", id: s.id, name});
    return;
  }
  if (act === "resolveplaceholder") {
    const target = b.closest(".slot").querySelector("[data-placeholdertarget]").value;
    if (target) await changeSets({action: "placeholder-resolve", id: s.id, key: b.dataset.key, target});
    return;
  }
  if (act === "wclear") {   // a wishlist's price range
    Object.assign(WISH, { min: "", max: "" });
    for (const x of document.querySelectorAll("#setView input[data-wish]")) x.value = "";
    return wishChanged();
  }
  if (act === "addlinks") return addByLinks(s);
  if (act === "markphoto") return markPhoto(s, +b.dataset.n);
  if (act === "photobig") {   // a photo's small preview, full width, and back (issue #404)
    const big = b.closest(".setphoto").classList.toggle("big"), key = `${s.id} ${b.dataset.n}`;
    if (big) PHOTOS_BIG.add(key); else PHOTOS_BIG.delete(key);
    b.textContent = tr(big ? "Show smaller" : "Show larger");
    return;
  }
  if (act === "showphotos") { PHOTOS_SHOWN.add(s.id); return showSet(s.id); }   // (someone else's set's photos: asked for)
  if (act === "project") return newProjectWithSet(s);
  if (act === "share") shareSet(s);
  else if (act === "download") { const keys = notDownloaded([s]); if (keys.length) T.download(keys); }
  else if (act === "picture") setPicture(s);
  else if (act === "unpicture") changeSets({ action: "picture", id: s.id, image: null });
  else if (act === "rename") renameSet(s);
  else if (act === "delete") deleteSets([s]);
  else if (act === "target") {   // issue #457: the price that's news when a read finds it there, or under it
    const it = s.items.find(i => i.key === b.dataset.key);
    if (!it || !it.price) return;
    const cur = it.price.currency, had = it.target ? String(it.target.amount) : "";
    const res = await askForm({ icon: "heart", title: tr("Target price for {0}", it.name), ok: tr("Keep it"),
      detail: tr("If reading this wishlist finds it at this price or less after it cost more, you're told, whichever price drops you chose to hear about. It costs {0} now.", it.price.text),
      blocks: [{ type: "field", id: "amount", label: cur ? tr("Target price, in {0}", cur) : tr("Target price"), value: had },
               { type: "text", tone: "hint", text: tr(had ? "Leave it empty for no target price." : "In the same currency as its price.") }] });
    if (!res.ok) return;
    const typed = String(res.fields.amount || "").trim(), amount = typed ? typedPrice(typed) : null;
    if (amount !== null && !(amount > 0)) { toast(tr("Type a price above 0.")); return; }
    if (amount === null && !had) return;
    // (one at what it costs now or more is never reached from above it: likely a slip, as 12.345 read as 12345)
    if (amount !== null && it.price.amount > 0 && amount >= it.price.amount &&
        !await ask(tr("It costs {0} now, so a target of {1} is already met, and you won't be told about later drops to it. Keep it?",
                      it.price.text, cur ? money(amount, cur) : amount.toLocaleString()), tr("Keep it"))) return;
    if (await changeSets({ action: "price-target", key: it.key, ...(amount === null ? {} : { amount }) }))
      toast(amount === null ? tr("{0} has no target price now.", it.name) : tr("Target price for {0} saved.", it.name));
  } else if (act === "out") {   // asked first (issue #213: the × was easy to hit by mistake, and nothing asked)
    const it = s.items.find(i => i.key === b.dataset.key), name = it ? it.name : "";
    if (!await ask(isWish(s) ? tr("Take {0} off this wishlist?", name) : tr("Take {0} out of {1}?", name, s.name), tr("Take it off"), true)) return;
    changeSets({ action: "remove", id: s.id, items: [b.dataset.key] });
  } else if (act === "edit") {
    setEditStart(s); setExtraOpen = true; drawSets();
    const box = $("#setView [data-setnote]");
    if (box) box.focus();
  } else if (act === "cancel") {
    SETEDIT = null; drawSets();
  } else if (act === "save") {   // the note, then the photos, as they're changed (a photo link that's no good stays to fix)
    setEditStart(s);
    SETEDIT.note = $("#setView [data-setnote]").value;
    SETEDIT.dependencies = $("#setView [data-setdeps]").value;
    const want = SETEDIT;
    if (!await changeSets({ action: "dependencies", id: s.id, dependencies: want.dependencies.split("\n") })) return;
    if (want.note !== (s.note || "") && !await changeSets({ action: "note", id: s.id, note: want.note })) return;
    if (want.photos.join("\n") !== s.photos.join("\n") && !await changeSets({ action: "photos", id: s.id, photos: want.photos })) {
      SETEDIT = want; drawSets(); return;
    }
    SETEDIT = null; drawSets(); toast("Saved the note and photos.");
  } else if (act === "photo") {
    setEditStart(s);
    SETEDIT.note = ($("#setView [data-setnote]") || {}).value ?? SETEDIT.note;
    if (SETEDIT.photos.length >= 8) { toast("A set has up to 8 photos."); return; }
    const url = await askName("Paste a picture's link, or its page on a photo site (Imgur, Gyazo, ImgBB, Bluesky...)", "", { max: 600 });
    if (url) { SETEDIT.photos.push(url.trim()); drawSets(); }
  } else if (act === "unphoto") {
    setEditStart(s);
    SETEDIT.photos = SETEDIT.photos.filter((u, n) => n !== +b.dataset.n); drawSets();
  }
}
// Read my wishlists: from each store chosen, in its own signed-in window, as a task (hoard/wishlists.py). Not from
// Jinxxy, which Hoard no longer reaches (5.2.1): its wishlists read before stay, as they were.
const WISH_STORES = ["booth", "gumroad", "payhip"];
// Read your wishlists from the stores (asking which, unless only names them); with list, a quick refresh of that one
// wishlist on only's store (issue #331): the start of it, the rest kept.
async function readWishlists(only, list) {
  let stores = only;
  if (!stores) {
    // only the stores you're signed in to (issue #372): reading one you aren't can only fail
    const signed = await signedInStores();
    const can = signed ? WISH_STORES.filter(st => signed[st]) : WISH_STORES;
    const not = WISH_STORES.filter(st => !can.includes(st));
    if (!can.length) {
      await askForm({ icon: "heart", title: tr("Read my wishlists"), ok: tr("OK"), cancel: "",
        detail: tr("You aren't signed in to a store with wishlists yet (Booth, Gumroad or Payhip). Sign in to one in Stores, then read your wishlists."),
        blocks: [] });
      return;
    }
    const res = await askForm({ icon: "heart", title: tr("Read my wishlists"), ok: tr("Read them"),
      detail: tr("Hoard opens each store's page in its signed-in window and reads your lists, with each product's price. A wishlist read before is brought up to date."),
      blocks: [{ type: "checks", id: "wishStores", required: true, items: can.map(st => ({ label: STORE_NAMES[st], checked: true })) },
               ...(not.length ? [{ type: "text", tone: "hint", text: tr("Not signed in: {0}. Sign in to them in Stores to read their wishlists too.", listed(not.map(st => STORE_NAMES[st]))) }] : [])] });
    stores = res.ok ? can.filter((st, i) => res.fields.wishStores[i]) : [];
    if (!stores.length) return;
  }
  const r = await apiPost("/api/wishlists/read", list ? { stores, list } : { stores });
  if (!r.ok) { toast(r.data.error || "Hoard is busy. Try again when it's done."); return; }
  toast(r.data.started === "queued" ? (list ? "This wishlist will refresh once Hoard finishes what it's doing. See Tasks." : "Hoard will read your wishlists once it finishes what it's doing now. See Tasks.")
    : list ? "Refreshing the start of this wishlist. See Tasks for how it's going." : "Reading your wishlists. See Tasks for how it's going.");
  const done = await whenTaskEnds(list ? "quick-wishlist" : "wishlists");   // then they show as read, without opening them again
  await loadSets();
  if (done && done.message) toast(done.message);
}
// Which stores you're signed in to ({store: true/false}), as the library has them; null when that can't be told
async function signedInStores() {
  if (typeof DATA === "object" && DATA && DATA.signed_in) return DATA.signed_in;
  try { return (await (await api("/api/library", { cache: "no-store" })).json()).signed_in || null; } catch (e) { return null; }
}
// Is a task running, or waiting its turn, in any of Hoard's lanes (/api/tasks): the main one, Projects', or the side lane
// beside them, where Local's small tasks run (issue #403). Missing the side lane, a dropped file's Add to Local was taken
// for done at the first look: the page was read again before it was added, and the last add's message was shown.
const taskBusy = (t, task) => [t.current, t.project, t.side].some(c => c && c.task === task) || (t.queue || []).some(q => q.task === task);
// Waits for a task (running or waiting its turn) to end, then gives how it went (Tasks' finished entry), or null
async function whenTaskEnds(task, every = 1500) {
  for (let n = 0; n < 4800; n++) {
    await new Promise(ok => setTimeout(ok, every));
    let t;
    try { t = await (await api("/api/tasks", { cache: "no-store" })).json(); } catch (e) { return null; }
    if (!taskBusy(t, task)) return (t.history || []).find(h => h.task === task) || null;
  }
  return null;
}
// Import saved wishlist pages: wishlist pages you saved from your own browser, read on this computer
async function importWishlists() {
  const input = Object.assign(document.createElement("input"), { type: "file", multiple: true, accept: ".mhtml,.mht,.html,.htm" });
  const files = await new Promise(resolve => {
    input.addEventListener("change", () => resolve([...input.files]), { once: true });
    input.addEventListener("cancel", () => resolve([]), { once: true });
    input.click();
  });
  const pages = files.filter(f => /\.(mhtml|mht|html|htm)$/i.test(f.name));
  if (!pages.length) { if (files.length) toast('Those aren\'t saved pages. Save the wishlist page as "Webpage, Single File" (.mhtml) and import that.'); return; }
  const said = [], problems = [];
  let lists = 0;
  for (let i = 0; i < pages.length;) {
    const batch = [];
    let bytes = 0;
    while (i < pages.length && batch.length < 10 && (!batch.length || bytes + pages[i].size <= 24 * 1024 * 1024)) { bytes += pages[i].size; batch.push(pages[i++]); }
    toast(tr("Reading {0} of {1} pages...", i, pages.length));
    let sent;
    try { sent = await Promise.all(batch.map(async f => ({ filename: f.name, content: await f.text() }))); }
    catch (e) { batch.forEach(f => problems.push(tr("{0}: couldn't be opened.", f.name))); continue; }
    const r = await apiPost("/api/wishlists/import", { files: sent });
    if (!r.ok) { batch.forEach(f => problems.push(`${f.name}: ${tr(r.data.error || "couldn't be imported.")}`)); if (r.status === 0 || r.status >= 500) break; continue; }
    lists += r.data.lists || 0;
    for (const pg of r.data.pages || []) {
      if (pg.error) problems.push(`${pg.filename}: ${tr(pg.error)}`);
      else pg.lists.forEach(x => said.push(tr("{0}: {1} ({2} products)", pg.filename, x.list, x.products)));
    }
    if (r.data.sets) { SETS = featureSets({ ...r.data, for: DATA }); drawSets(); }
  }
  await ask([tr(lists === 1 ? "1 wishlist imported." : "{0} wishlists imported.", lists), said.join("\n"),
             problems.length ? tr("Not imported:") + "\n" + problems.join("\n") : ""].filter(Boolean).join("\n\n"), "OK", false, "Close");
  loadSets();
}
// Sets and Wishlists' clicks, pictures, filters and wishlist searches.
function wireSets() {
  for (const box of [$("#setView"), $("#setMore")]) {
    box.addEventListener("click", setAct);
    box.addEventListener("error", e => {   // a picture that isn't there (any more): the tile's letters instead
      if (e.target.tagName !== "IMG") return;
      const tile = e.target.closest(".slot, .sethead");
      e.target.outerHTML = tile && !e.target.closest(".collage") ? setPlaceholder((tile.querySelector(".nm-t, h2") || {}).textContent || "?") : "";
    }, true);
  }
  $("#setView").addEventListener("change", e => {   // Show product tags (issue #469): kept with the pages' other choices
    if (!e.target.matches("[data-settags]")) return;
    uiSave({ set_tags: e.target.checked });
    T.render();
  });
  $("#setView").addEventListener("toggle", e => {   // (folded or opened by you, not as it was drawn: kept for the next set)
    if (e.target.matches && e.target.matches("details.setextra") && e.target.open !== setExtraDrawnOpen) setExtraOpen = setExtraDrawnOpen = e.target.open;
  }, true);
  $("#setView").addEventListener("input", e => {   // a wishlist's Find more to add: each site's search, with your words
    if (!e.target.matches("[data-wishfind]")) return;
    WISH.find = e.target.value;
    for (const a of document.querySelectorAll("#setView [data-findon]")) a.href = storeSearch(a.dataset.findon, e.target.value);
  });
  $("#setView").addEventListener("keydown", e => {   // Enter: Nexyy, which searches them all
    if (e.key === "Enter" && e.target.matches("[data-wishfind]") && e.target.value.trim()) { e.preventDefault(); $("#setView [data-findon=nexyy]").click(); }
  });
  $("#setMore").addEventListener("toggle", e => {   // a wishlist's groups: folded or not, kept with your other folds
    const d = e.target;
    if (!d.matches || !d.matches("details.wishgroup") || ((UI.sections || {})[d.dataset.fold] !== false) === d.open) return;
    uiSave({ sections: { [d.dataset.fold]: d.open } });
  }, true);
  $("#setView").addEventListener("input", e => {   // a wishlist's price range (with its other tools, issue #272)
    const k = e.target.dataset && e.target.dataset.wish;
    if (!k) return;
    WISH[k] = e.target.value.trim();
    wishChanged();
  });
}
// Add a shared set...: its link or code pasted (or given by a hoard:// link, already in the box), then kept. How it's
// going shows at once, in a card (issue #470): the short link opened, the set read and its products added, then how
// it went (how many came in, any left out, or why it couldn't be added), whatever happens on the way.
async function addSharedSet(given = "") {
  let code = await askName("Paste the set's link or code", given, { max: 262144 });
  if (!code) return;
  const card = HoardUI.progress.start({ title: tr("Adding a shared set"), tr });
  let why = "";
  try {
    if (SHORT_LINK.test(code.replace(/\s+/g, ""))) {
      card.stage(tr("Opening the short link..."));
      code = await openShortLink(code, said => { why = said; });
      if (!code) { card.finish({ said: why || tr("That short link couldn't be opened."), how: "error" }); return; }
    }
    card.stage(tr("Reading the set, and adding its products..."));
    const r = await apiPost("/api/sets", { action: "import", code });
    if (!r.ok) { card.finish({ said: tr(r.data.error || "That set couldn't be added."), how: "error" }); return; }
    card.stage(tr("Opening it..."));
    await T.reload();   // (the Sets tab reads its sets again with the page)
    showSet(r.data.made);
    const got = r.data.imported || { name: (setById(r.data.made) || {}).name || "", items: 0, left_out: 0 };
    card.finish({ said: tr("Added the shared set."), how: got.left_out ? "warn" : "ok",
      more: [got.items ? tr(got.items === 1 ? "{0}: 1 product." : "{0}: {1} products.", got.name, got.items) : "",
             got.left_out ? tr(got.left_out === 1 ? "1 product couldn't be read, so it was left out." : "{0} products couldn't be read, so they were left out.", got.left_out) : "",
             tr("Products you don't own yet show where to buy them.")],
      act: { label: tr("Open it"), run: () => showSet(r.data.made) } });
  } catch (e) {
    card.finish({ said: tr("That set couldn't be added."), more: [String(e && e.message || "")], how: "error" });
  }
}
// Send to Hoard (issue #413): a bookmark for your usual browser that sends the page you're on to Hoard as a hoard://
// link (issue #396): a product's page on a store, to add to a wishlist you choose, or a set shared from Hoard's
// website, to add as a set. Only the page's address goes, and Hoard adds nothing until you say so there. Anywhere else
// it says what it works on. A link can't be dragged out of Hoard's own window into another browser, so "get it from
// its page" opens the website's page for it (site/send-to-hoard.html, the same bookmark: scripts/save_for_hoard.py),
// or it's copied from here. Its checks are Hoard's own (wishlists.product_page_link), which checks the link again.
const SEND_TO_HOARD = String.raw`(() => {
  const here = new URL(location.href), host = here.hostname.toLowerCase(), path = here.pathname.replace(/\/+$/, "");
  // A site, or a shop on it (shop.booth.pm, creator.gumroad.com).
  const on = site => host === site || host.endsWith("." + site);
  if (host === "hoard.furryup.link" && /^\/set(\.html)?$/.test(path)) {
    let code = "";
    try { code = decodeURIComponent(here.hash.slice(1)).replace(/\s+/g, ""); } catch (e) { /* a broken link: said below */ }
    if (!/^[SH]1\.[A-Za-z0-9_.-]+$/.test(code)) {
      alert("Send to Hoard: open a shared set's link first, then choose this bookmark again.");
    } else if (("hoard://set/" + code).length > 2000) {
      alert("Send to Hoard: this set is too big for a hoard:// link. Copy its code on this page, and add it in Hoard with Add a shared set.");
    } else {
      location.href = "hoard://set/" + code;
    }
    return;
  }
  // Jinxxy: Hoard no longer reads its pages (5.2.1: hoard/stores/policy.py), so nothing's sent from one.
  if (on("jinxxy.com")) {
    alert("Send to Hoard: Hoard no longer reads Jinxxy's pages, so it can't add a product from one.");
    return;
  }
  const product = on("booth.pm") && path.includes("/items/") || on("gumroad.com") && path.includes("/l/") ||
    (host === "payhip.com" || host === "www.payhip.com") && path.startsWith("/b/") ||
    host.endsWith(".itch.io") && path.length > 1;
  if (!product) {
    alert("Send to Hoard: open a product's page on Booth, Gumroad, Payhip or itch.io, or a set shared from Hoard, then choose this bookmark again.");
    return;
  }
  location.href = "hoard://add?link=" + encodeURIComponent(here.origin + here.pathname);
})()`;
// Send to Hoard's address, for a bookmark: "javascript:void " and the code.
const sendToHoardUrl = () => "javascript:void " + encodeURIComponent(SEND_TO_HOARD);
// Add products by link: store pages pasted, one a line; Hoard reads each one's public page (its name, creator, price
// and picture) and adds it to the set or wishlist, so a list of your own can hold what you don't own yet. given: a
// hoard:// link's, already in the box.
async function addByLinks(s, given = "") {
  const res = await askForm({ icon: "link", title: tr("Add products by link"), ok: tr("Add them"),
    detail: tr("Paste links to products on Booth, Gumroad, Payhip or itch.io, one per line. Hoard reads each product's public page for its name, creator, price and picture."),
    blocks: [{ type: "field", id: "addLinks", label: tr("Links"), rows: 6, value: given, placeholder: "https://booth.pm/en/items/..." }] });
  const links = res.ok ? res.fields.addLinks.split(/\s+/).map(x => x.trim()).filter(Boolean) : [];
  if (!links.length) return;
  toast(tr(links.length === 1 ? "Reading the product's page..." : "Reading the {0} products' pages...", links.length));
  const done = await changeSets({ action: "add-links", id: s.id, links: links.slice(0, 30) });
  if (!done) return;
  const added = (done.links || []).filter(x => x.added), failed = (done.links || []).filter(x => x.error);
  const later = (done.links || []).filter(x => x.browser);   // (refused to a plain request: read in Hoard's browser, #387)
  toast([added.length ? tr(added.length === 1 ? "Added {0}." : "Added {0} products.", added.length === 1 ? added[0].added : added.length) : "",
         later.length ? tr(later.length === 1 ? "Its store refused Hoard's request, so its page is being read in Hoard's browser (see Tasks). It'll be added once that's done."
                                              : "Their store refused Hoard's request, so {0} pages are being read in Hoard's browser (see Tasks). They'll be added once that's done.", later.length) : "",
         failed.length ? tr("Not added: {0}", failed.map(x => `${x.link} (${tr(x.error)})`).join("; ")) : ""].filter(Boolean).join(" "));
}
/* hoard:// links (issue #396): what a link asked Hoard to open, given once by /api/link when /api/status says one is
   waiting (hoard/links.py has checked it). It only opens what you'd open yourself, with the link's part already in it:
   nothing is added until you say so here. One at a time: a link that comes while another is open is let go. */
let linkOpen = false;
// Take the link that's waiting (let go of, while another is open), and open it.
async function takeLink() {
  if (linkOpen) { apiPost("/api/link"); return; }
  linkOpen = true;
  let asked = null;
  try { asked = (await apiPost("/api/link")).data.open; }
  finally { linkOpen = false; }
  return openLink(asked);
}
// Open what a link asked for: the dialog for it, with the link's part in it, or why it can't be opened.
async function openLink(asked) {
  if (!asked || typeof asked !== "object" || linkOpen) return;
  linkOpen = true;
  try {
    if (asked.do === "error") toast(asked.error ? tr(String(asked.error)) : tr("That Hoard link couldn't be opened."));
    else if (asked.do === "set" && typeof asked.code === "string") { if (await featureNeeded("sets")) await addSharedSet(asked.code); }
    else if (asked.do === "add" && typeof asked.link === "string") { if (await featureNeeded("wishlists")) await addFromLink(asked.link); }
    else if (asked.do === "product" && typeof asked.key === "string") await openFromLink(asked.key);
    else if (asked.do === "local") { if (await featureNeeded("local")) await openFromExplorer(asked.said); }
  } finally { linkOpen = false; }
}
// hoard://add: a wishlist you choose (or a new one), then Add products by link... with the link in it.
async function addFromLink(link) {
  const r = await api("/api/sets", { cache: "no-store" }).catch(() => null);
  if (!r || !r.ok) { toast(tr("Hoard couldn't read your wishlists. Try the link again in a moment.")); return; }
  const wishes = ((await r.json()).sets || []).filter(isWish);
  const value = await askChoice({ title: tr("Add to which wishlist?"), icon: "sets", find: wishes.length > 6 ? tr("Find a wishlist") : "",
    detail: tr("A link asked Hoard to add this product: {0}", link), keep: [link],
    groups: [{ title: tr("Wishlists"), items: wishes.map(s => setRow(s, setCounts(s).text)) },
             { title: "", items: [{ value: "\u0000new", name: tr("New wishlist..."), letters: "+", hue: 40 }] }] });
  let s = wishes.find(x => x.id === value);
  if (value === "\u0000new") {
    const name = await askName("Name the new wishlist");
    if (!name) return;
    const done = await changeSets({ action: "create", name, items: [], kind: "wishlist" });
    s = done && done.made ? { id: done.made } : null;
  }
  if (!s) return;
  showSet(s.id);
  await addByLinks(s, link);
}
// hoard://product: its details in the library, or that it isn't there (a hidden one too, while Hidden is locked).
async function openFromLink(key) {
  // (one left out because a part of Hoard is turned off, for adults or Local's: it says so, and it's shown if turned on)
  const off = ((APP.cache && APP.cache.library && APP.cache.library.items) || []).find(a => a.key === key && featureHides(a));
  if (off && !await featureNeeded(off.adult && !featureOn("adult") ? "adult" : "local")) return;
  if (off) await load(false, true);
  await navigateApp("/#open=" + encodeURIComponent(key));
  if (hasProduct(key)) return;
  closeDetail();   // (nothing to show: no details stay open, and no open= stays in the address)
  toast(tr("That product isn't in your library."));
}
// Issue #410: what Hoard did for File Explorer's right-click menu (Add to Hoard, Sync with Hoard now), or Finder's or
// a Linux file manager's (#411), by its code (hoard/explorer.py's do), in your language.
const EXPLORER_SAID = {
  copied: x => tr("{0} is now in the sync folder. Hoard will add it to Local.", x.name),
  there: x => tr("{0} is in the sync folder already.", x.name),
  big: x => x.gb ? tr("{0} is over {1} GB, so the sync folder can't take it.", x.name, x.gb)
                 : tr("{0} is over {1} MB, so the sync folder can't take it.", x.name, x.mb),
  gone: x => tr("{0} isn't there any more.", x.name),
  adding: x => tr("Adding {0} to Local.", x.name),
  queued: x => tr("{0} will be added to Local once what's running now is done.", x.name),
  waiting: x => tr("{0} is already waiting to be added.", x.name),
  refused: x => tr("{0} couldn't be added: {1}", x.name, tr(String(x.why || ""))),
  failed: x => tr("{0} couldn't be added.", x.name),
  looking: () => tr("Hoard is looking at the sync folder."),
  "no-sync": () => tr("There's no sync folder yet. Choose one in Settings, under Local sync folder."),
  "not-sync": () => tr("That folder isn't Hoard's sync folder."),
  "local-off": () => tr("Local was turned off, so nothing was added. Turn it on in Settings, under Features, and choose Add to Hoard again."),
  more: x => tr("{0} more weren't added, because Hoard takes {1} at a time. Choose them again.", x.count, x.most),
};
// File Explorer's menu brought Hoard to the front: Local, and what it did (the first few, when it was many).
async function openFromExplorer(said) {
  await navigateApp("/downloads#store=Local");
  const words = (Array.isArray(said) ? said : []).filter(x => x && Object.prototype.hasOwnProperty.call(EXPLORER_SAID, x.said))
    .map(x => EXPLORER_SAID[x.said]({ name: String(x.name || ""), mb: Number(x.mb) || 0, gb: Number(x.gb) || 0, why: x.why,
      count: Number(x.count) || 0, most: Number(x.most) || 0 }));
  if (words.length) toast(words.slice(0, 4).join(" ") + (words.length > 4 ? " " + tr("And {0} more.", words.length - 4) : ""));
}
// Open What's new.
function openNews() {
  const w = $("#newsWin");
  makeWindow(w);
  $("#newsBetas").checked = !!(typeof SETTINGS === "object" && SETTINGS && SETTINGS.beta_updates);
  w.hidden = false;
  loadNews();
}
// Read What's new (with the betas, when that's ticked).
async function loadNews() {
  const body = $("#newsBody");
  try {
    const d = await (await api(`/api/changelog?betas=${$("#newsBetas").checked ? 1 : 0}`, { cache: "no-store" })).json();
    body.innerHTML = d.releases.length ? d.releases.map(r =>
      `<article class="news-release"><h3>${esc(r.version)}${r.beta ? ' <span class="n">Beta</span>' : ""}` +
      `${r.version === d.version ? ' <span class="n">This version</span>' : ""}</h3>${r.html}</article>`).join("")
      : `<p class="none">This copy of Hoard doesn't include its changelog.</p>`;
    for (const a of body.querySelectorAll("a[href]")) { a.target = "_blank"; a.rel = "noopener noreferrer"; }
  } catch (e) { body.innerHTML = `<p class="none">Couldn't load the changelog.</p>`; }
}
// What's new's button, and showing betas.
function wireNews() {
  $("#newsOpen").addEventListener("click", () => { if (typeof closeSettings === "function") closeSettings(); openNews(); });
  $("#newsBetas").addEventListener("change", loadNews);
}
// The tasks window, its buttons, and stopping a task.
function wireTasks() {
  makeWindow($("#tasksWin"));
  $("#tasksTab").addEventListener("click", () => openTasks());
  $("#tasksWin").addEventListener("click", async e => {
    const background = e.target.closest("[data-background-action]");
    if (background) {
      const result = await apiPost("/api/tasks/background", { id: background.dataset.backgroundId, action: background.dataset.backgroundAction });
      if (!result.ok) toast(result.data.error || tr("Hoard didn't answer. Try again."));
      if (result.ok && background.dataset.backgroundId === "picture-matching" && background.dataset.backgroundAction === "resume") load();
      tasksShown = ""; loadTasks(); return;
    }
    const b = e.target.closest("[data-task]"); if (!b) return;
    const act = b.dataset.task;
    if (act === "stop") {   // (Hoard not answering isn't the job refusing to stop)
      const r = await apiPost("/api/cancel", { lane: b.dataset.lane || "" });
      if (!r.ok) toast(r.data.error || "Hoard didn't answer. Try again."); else if (!r.data.ok) toast("That job can't be stopped part-way.");
    }
    else if (act === "force") {   // any task, now: its store browser or sign-in window is closed at once
      if (!await ask("Force stop this task now? Hoard closes its store browser or sign-in window straight away. Anything " +
                     "that finished is kept, and a half-downloaded file picks up where it left off next time, where possible.",
                     "Force stop", true)) return;
      const r = await apiPost("/api/force-stop", { lane: b.dataset.lane || "" });
      if (!r.ok) toast(r.data.error || "Hoard didn't answer. Try again."); else if (!r.data.ok) toast("Nothing is running.");
    }
    else if (act === "remove") await apiPost("/api/queue/remove", { id: b.dataset.id });
    else if (act === "clear-queue") await apiPost("/api/queue/clear");
    else if (act === "clear-history") { if (!await ask("Clear the list of finished tasks?", "Clear")) return; await apiPost("/api/tasks/clear"); }
    tasksShown = ""; loadTasks();
  });
  const pill = $("#job");
  // (a download's panel that tucked itself away comes back from here: issue #402; anything else, Tasks)
  if (pill) pill.addEventListener("click", () => { if (dlActive && dlTucked) untuckDownload(); else openTasks(true); });
  watchJobs();
}
// Keeps the Tasks count up to date, and brings up a download or sync that was waiting its turn when it starts.
let lastTask = null;   // a check of the downloads that just ended: the Downloads page shows what it found
let lastSideTask = null;   // the same, in the side lane (issue #403)
// The tasks whose end changes what Downloads shows (it reads its products again).
const DISK_TASKS = ["verify", "add-local", "move", "rescan-local", "remove-local", "delete-files"];
// Ask before Hoard closes (saying what's still running).
async function askClose() {
  const d = $("#closeDialog");
  if (!d || d.open) return;
  let st = {};
  try { st = await (await api("/api/status", { cache: "no-store" })).json(); } catch (e) { /* stopped */ }
  const lanes = [st.job || {}, st.project_job || {}], on = lanes.filter(j => j.running);   // (and a project's task)
  const waiting = lanes.reduce((n, j) => n + (j.queue || []).length, 0);
  $("#closeWhat").textContent = (on.length ? `${on.map(j => j.job_label || "A job").join(" and ")} ${on.length === 1 ? "is" : "are"} running` : "Nothing is running")
    + (waiting ? `, and ${waiting} more ${waiting === 1 ? "is waiting its turn" : "are waiting their turn"}.` : ".");
  $("#closeChoices").hidden = false;
  d.querySelector('[data-close="wait"]').hidden = false;
  d.querySelector('[data-close="background"]').hidden = !DATA.can_background;
  d.showModal();
}
// The button that opens Hoard's logs folder.
function wireLogs() {
  const b = $("#openLogs");
  if (b) b.addEventListener("click", async () => {
    const r = await apiPost("/api/open-logs");
    toast(r.ok ? "Opened the logs folder." : (r.data.error || "The logs folder didn't open."));
  });
}
// The close dialog's buttons.
function wireClose() {
  wireLogs();
  const d = $("#closeDialog");
  if (!d) return;
  window.addEventListener("hoard-close", askClose);   // Hoard's window, asked to close while something runs
  d.addEventListener("click", async e => {
    const b = e.target.closest("[data-close]");
    if (!b) return;
    const how = b.dataset.close;
    if (how === "cancel") { d.close(); return; }
    const r = await apiPost("/api/app/close", { how });
    if (!r.ok) { toast(r.data.error || "That didn't work."); return; }
    if (how === "background") { d.close(); return; }
    if (how === "wait") {   // only Close now is left, for when stopping takes too long
      $("#closeWhat").textContent = "Stopping what's running. Hoard will close as soon as it's done.";
      d.querySelector('[data-close="wait"]').hidden = d.querySelector('[data-close="background"]').hidden = true;
      return;
    }
    $("#closeWhat").textContent = "Closing Hoard.";
    $("#closeChoices").hidden = true;
  });
}
// Something asked for while a job ran (taking an item out of Local, deleting downloaded files...) waits its turn as a
// job of its own: say so, and when it's done, show the page as it is then and say how it went.
async function afterQueuedJob(r, task, reload) {
  if (!queuedToast(r)) toast("Doing it now. Follow it in Tasks.");
  for (let n = 0; n < 2400; n++) {
    await new Promise(ok => setTimeout(ok, 1500));
    let t = {};
    try { t = await (await api("/api/tasks", { cache: "no-store" })).json(); } catch (e) { return; }
    if (taskBusy(t, task)) continue;
    await reload();
    const done = (t.history || []).find(h => h.task === task);   // how it went (newest first)
    if (done && done.message) toast(done.message);
    return;
  }
}
function queuedToast(r) {   // a job started while another runs waits its turn
  if (r && r.data && r.data.queued) { toast("Queued. It'll start once what's running now is done. See Tasks."); return true; }
  return false;
}

/* ---------- a few things to find. Nothing here reads or changes your library; each stays still with reduced motion */
const motionOk = () => !document.body.classList.contains("less-motion") && !matchMedia("(prefers-reduced-motion: reduce)").matches;
function confetti(n = 90) {   // the heap's boxes (issue #279): each store's colour, and the gold, falling
  if (!motionOk()) return;
  const box = document.createElement("div");
  box.className = "confetti heap-confetti"; box.setAttribute("aria-hidden", "true");
  const colours = [...Object.values(HEAP.colours).slice(0, 5), HEAP.gold];
  for (let i = 0; i < n; i++) {
    const p = document.createElement("i");
    p.style.left = `${Math.random() * 100}vw`;
    p.style.background = colours[i % colours.length];
    p.style.animationDuration = `${1.6 + Math.random() * 1.6}s`;
    p.style.animationDelay = `${Math.random() * 0.9}s`;
    p.style.setProperty("--spin", `${Math.round(Math.random() * 1080 - 540)}deg`);
    box.append(p);
  }
  document.body.append(box);
  setTimeout(() => box.remove(), 4000);
}
// up, up, down, down, left, right, left, right, B, A
const KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
let konami = 0;
document.addEventListener("keydown", e => {
  if (e.target.closest && e.target.closest("input, textarea, select, [contenteditable]")) { konami = 0; return; }
  const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
  konami = k === KONAMI[konami] ? konami + 1 : k === KONAMI[0] ? 1 : 0;
  if (konami === KONAMI.length) { konami = 0; confetti(); toast("Every store at once. A fine hoard."); }
});
// the logo: while an update waits, it opens Updates; on the Library with nothing filtered, poking it five times...
let pokes = [], tumbled = 0;
document.addEventListener("click", e => {
  const b = e.target.closest(".brand");
  if (!b || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
  if (b.classList.contains("has-update")) { e.preventDefault(); openSettings(true); return; }
  if (/downloads/.test(location.pathname) || location.hash) return;   // to the Library, or back to all of it
  e.preventDefault();
  const now = Date.now();
  pokes = [...pokes.filter(t => now - t < 2500), now];
  if (pokes.length < 5) return;
  pokes = [];   // (issue #279: the heap topples one box at a time and builds itself back up, the gold one last)
  clearTimeout(tumbled);
  b.classList.remove("tumble"); void b.offsetWidth; b.classList.add("tumble");
  tumbled = setTimeout(() => b.classList.remove("tumble"), 3600);   // (then pointing at it plays its loop again)
  toast("Careful: everything in here is somebody's treasure.");
});
// a few words in the search box
const SEARCH_EGGS = { hoard: "You're looking at it.", dragon: "Every hoard needs one. 🐉", treasure: "It's all treasure.",
                      gold: "Shiny." };
const eggSaid = new Set();
let eggTimer;
document.addEventListener("input", e => {
  if (e.target.id !== "q") return;
  clearTimeout(eggTimer);
  eggTimer = setTimeout(() => {
    const w = e.target.value.trim().toLowerCase();
    if (!SEARCH_EGGS[w] || eggSaid.has(w)) return;
    eggSaid.add(w);
    toast(SEARCH_EGGS[w]);
  }, 700);
});
// and on the 1st of April, the boxes have fallen over
if (new Date().getMonth() === 3 && new Date().getDate() === 1) document.documentElement.classList.add("april");

/* ---------- the tour: what Hoard can do, shown on your own library, one thing at a time. It's offered once, in the
   Library (when there's something in it, after setup), and Settings starts it again. Each step points at the part of
   the page it's about, the rest dimmed but still yours to use; a step that asks you to try something (open one of your
   own items, choose two) goes on by itself once you have. It carries on from the Library to Downloads (in
   sessionStorage), and a step about something you don't have yet (nothing downloaded, no updates) is passed by. */
const TOUR = { i: -1, timer: null, card: null, ring: null, pick: null, ready: 0, tags: 0, offered: false, drawn: -1, follow: null };
// Moving between the tour's steps is slow enough to follow by eye (issue #265): the page scrolls smoothly to what's
// next, the ring moves to it, and the card shows a moment later, beside it. With Reduce motion (motionOk), all at once.
const TOUR_FOLLOW = 650;   // ms: the ring's move (.tour-ring's transition), and a moment to take it in
// Navigation changes the active view without replacing this script.
const onDownloads = () => APP.active === "downloads";
const ON_MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
// A name, as the tour shows it.
const tourName = s => `<strong>${esc(s)}</strong>`;
// the items the tour shows you: ones drawn near the top of the grid, not a stack of copies, one with a picture first
function tourPick() {
  const drawn = [...document.querySelectorAll("#grid .slot")].slice(0, 60)
    .map(s => T.byId(s.dataset[T.slotKey])).filter(a => a && !T.membersOf(T.id(a)));
  // A product's picture.
  const pic = a => a.thumbnail || a.thumb;
  // Whether a product has a package or .zip downloaded, to look inside.
  const inside = a => (a.files || []).some(f => !f.missing && /\.(unitypackage|zip)$/i.test(f.path));
  const item = (onDownloads() ? drawn.find(a => inside(a) && pic(a)) || drawn.find(inside) : null) || drawn.find(pic) || drawn[0] || null;
  const words = item ? String(item.name).split(/[\s\-_|/()[\]【】「」『』〔〕.,:;!?+&]+/).filter(w => w.length >= 3) : [];
  return { item, word: words.sort((a, b) => b.length - a.length)[0] || (item ? String(item.name).slice(0, 12) : ""), inside: item && inside(item) };
}
// The tile of the product the tour shows.
const tourTile = () => TOUR.pick && TOUR.pick.item ? document.querySelector(`#grid .slot[data-${T.slotKey}="${CSS.escape(T.id(TOUR.pick.item))}"]`) : null;
// The tour's product, when its details are open.
const tourOpen = () => { const o = T.open(); return o && TOUR.pick && TOUR.pick.item && T.id(o) === T.id(TOUR.pick.item) ? o : null; };
// the stores your library is from, the one you have most from first, by name
function tourStores() {
  const n = {};
  for (const a of DATA.items || []) n[a.store] = (n[a.store] || 0) + 1;
  return Object.keys(n).sort((a, b) => n[b] - n[a]).map(s => (DATA.labels || {})[s] || s);
}
// How many products the page has.
const tourCount = () => (onDownloads() ? DATA.assets : DATA.items || []).length;
// Empty the search box, so the tour's product shows.
function tourClearSearch() {
  const q = $("#q");
  if (q && q.value) { q.value = ""; q.dispatchEvent(new Event("input", { bubbles: true })); }
  closeSearchMenu();   // (its list, under the search beside the logo, would cover the first tiles: issue #236)
}
// Open the tour's product's details, when they're not.
function tourEnsureDetail() {
  if (!tourOpen() && TOUR.pick && TOUR.pick.item) showDetail(TOUR.pick.item, false);
}
// a section of the details: its heading and what's under it, up to the next heading
function tourSection(el) {
  if (!el) return null;
  let h = el.closest("#detail > *");
  while (h && h.tagName !== "H3" && h.previousElementSibling) h = h.previousElementSibling;
  const out = [h];
  for (let n = h.nextElementSibling; n && n.tagName !== "H3" && !n.classList.contains("path"); n = n.nextElementSibling) out.push(n);
  return out;
}
// Whether Look inside is open.
const tourInsideOpen = () => { const w = $("#insideWin"); return !!w && !w.hidden; };
// Open Sets and Wishlists, for the steps about what's in it: as its tab does, when you went on without opening it, or
// came back to them (Skip on Sets and Wishlists passed them by, and Back from Asset updates went past them).
function tourSetsOn() {
  const tab = $('#storeSeg [data-store="Sets"]');
  if (!inSets() && tab) tab.click();
}
// Back to every store, from Sets and Wishlists.
function tourSetsOff() {
  if (inSets()) { state.store = ""; state.set = ""; T.render(); }
}

const TOUR_STEPS = [
  { id: "welcome", page: "library",
    title: () => tr("A quick tour of Hoard"),
    body: () => tourCount()
      ? trHTML("Hoard does a lot more than download. This tour shows you around with your own library, {0} items from {1}, and you can try each thing as you go. It takes a few minutes.",
               esc(tourCount().toLocaleString()), esc(listed(tourStores())))
      : esc(tr("Hoard does a lot more than download. This tour shows you around, and you can try each thing as you go. It takes a few minutes.")),
    next: () => tr("Start") },
  { id: "stores", page: "library", at: () => $("#storeSeg"),
    title: () => tr("Your stores"),
    body: () => esc(tr("Everything you own, from every store you use, in one place. Choose a store to see only what you bought there.")) },
  { id: "search", page: "library", at: () => $(".bar .search"), when: () => TOUR.pick.word,
    title: () => tr("Search"),
    body: () => trHTML("Search finds names, creators and tags as you type. Press / to come here from anywhere. Try it: type {0}.", tourName(TOUR.pick.word)),
    done: () => ($("#q").value || "").trim().length >= 2,
    leave: tourClearSearch },
  { id: "open", page: "library", at: tourTile, when: () => TOUR.pick.item,
    enter: () => { tourClearSearch(); T.closeDetail(); },
    title: () => tr("Open one"),
    body: () => trHTML("Click {0} to see everything about it.", tourName(TOUR.pick.item.name)),
    done: () => !!T.open() },
  { id: "detail", page: "library", at: () => $("#detail.open"), when: () => T.open(),
    title: () => tr("Its details"),
    body: () => esc(tr("Download it from here, or open its store page. Once it's downloaded, its details also have Show in Downloads, which takes you to its files. Tag it to find it again, and if you own it on another store too, it says so.")),
    leave: () => T.closeDetail() },
  { id: "choose", page: "library", at: () => $("#grid"), when: () => TOUR.pick.item,
    enter: () => T.closeDetail(),
    title: () => tr("Choose several"),
    body: () => esc(ON_MAC ? tr("⌘-click two or three products, or tick the box in a tile's corner. Shift-click chooses everything in between, and ⌘A everything shown.")
                           : tr("Ctrl-click two or three products, or tick the box in a tile's corner. Shift-click chooses everything in between, and Ctrl+A everything shown.")),
    done: () => chosenItems().length >= 2 },
  { id: "bar", page: "library", at: () => $("#bulk:not([hidden])"), when: () => chosenItems().length,
    title: () => tr("Do it to all of them"),
    body: () => esc(tr("This bar works on everything you chose: download them, tag them, or archive, hide or remove them. Right-click a tile for the same menu, and press Esc to deselect them.")),
    leave: () => clearSelection() },
  { id: "views", page: "library", at: () => $("#views"),
    title: () => tr("Archive, Removed and Hidden"),
    // (Removed shows once something's in it, Hidden once there's a PIN: renderViews)
    body: () => esc(tr("Archive puts away what you're done with, without losing it. Removed is for what doesn't belong: a sync never downloads it again. Hidden keeps things behind a PIN. Removed and Hidden show up here once you've removed or hidden something.")) },
  { id: "sync", page: "library", at: () => $("#syncBtn"),
    title: () => tr("Sync"),
    body: () => esc(tr("Sync reads what you own from your stores, then downloads anything new. Stores, in the Menu, is where you sign in, read one store again, or import saved pages instead. In Settings, a routine check can do this for you, and asks before it downloads anything.")) },
  { id: "to-downloads", page: "library", go: "downloads", at: () => $('.apptabs a[href="/downloads"]'),
    title: () => tr("On to your downloads"),
    body: () => esc(tr("Downloads shows what Hoard has saved on this computer, and there's a lot more you can do with each one. Click Downloads, or Next.")) },

  { id: "downloads", page: "downloads", at: () => (tourCount() ? $("#grid") : null),
    title: () => tr("Your downloads"),
    body: () => tourCount()
      ? esc(tr("{0} products, {1} on this computer, in folders by store, creator and product.", tourCount().toLocaleString(), sizeText(DATA.assets.reduce((t, a) => t + (a.size || 0), 0))))
      : esc(tr("Nothing's downloaded yet. Sync or Download new saves copies of what you own here, and the rest of the tour shows what you can do with them.")) },
  { id: "dl-open", page: "downloads", at: tourTile, when: () => TOUR.pick.item,
    title: () => tr("Open one"),
    body: () => trHTML("Click {0} to see its files.", tourName(TOUR.pick.item.name)),
    done: () => !!tourOpen() },
  { id: "inside", page: "downloads", at: () => $('#detail.open [data-act="inside"]'), when: () => TOUR.pick.inside,
    enter: tourEnsureDetail,
    title: () => tr("Look inside"),
    body: () => esc(tr("See what a Unity package or a zip holds, with pictures, without unpacking it or opening Unity. Try it: Look inside.")),
    done: tourInsideOpen },
  { id: "inside-win", page: "downloads", at: () => $("#insideWin:not([hidden])"), when: tourInsideOpen,
    title: () => tr("Search inside"),
    body: () => esc(tr("Open its folders, or search for a file by name. Hoard reads it where it is, and changes nothing.")),
    leave: () => { if (tourInsideOpen()) WINDOWS.insideWin(); } },
  { id: "needs", page: "downloads", at: () => tourSection($("#detail.open #needsHead")), when: () => TOUR.pick.item && TOUR.pick.item.needs,
    enter: tourEnsureDetail,
    title: () => tr("What it needs"),
    body: () => esc(tr("Hoard reads each package for what else it uses, such as a shader or a tool, with a link to get it. Hoard for Unity checks it too, and asks before importing something your project is missing.")) },
  { id: "tags", page: "downloads", at: () => tourSection($("#detail.open #tagInput")), when: () => TOUR.pick.item,
    enter: () => { tourEnsureDetail(); TOUR.tags = ((tourOpen() || {}).tags || []).length; },
    title: () => tr("Tags"),
    body: () => esc(tr("Tags are your own words for things: an outfit, a base, a style. Add one here, or to many at once from the selection bar. Suggested tags come from words in your products' names. In Tags, give a tag a kind, such as Avatar or Clothing, and your tags are grouped by it.")),
    done: () => ((tourOpen() || {}).tags || []).length > TOUR.tags },
  { id: "sets", page: "downloads", feature: "sets", at: () => $('#storeSeg [data-store="Sets"]'),
    enter: () => T.closeDetail(),
    title: () => tr("Sets and Wishlists"),
    body: () => esc(tr("A set gathers products that go together, such as an avatar and its outfits, downloaded or not, with a picture of your choosing. Make one in Sets, from the selection bar, or from a project in Projects. Share it as a short link that shows what's in it and where to buy each, for 14 days. Hoard for Unity imports a whole set at once.")) +
      " " + esc(tr("Try it: open Sets and Wishlists.")),
    done: inSets },
  // in the Sets tab, once it's open (else these two are passed by)
  { id: "wishlists", page: "downloads", feature: "wishlists", at: () => { const b = $('[data-setx="readwish"]'); return b && b.closest(".sets-top"); }, when: inSets,
    title: () => tr("Wishlists"),
    // (opened for you when it isn't, as Skip on Sets and Wishlists passed it by; closed again on the way back to it)
    open: tourSetsOn, leave: () => { if (TOUR.back) tourSetsOff(); },
    body: () => esc(tr("Your wishlists from the stores live here too, with what each product costs. Read my wishlists brings them in from the stores you're signed in to. Read them again later, and anything that got cheaper is marked.")) },
  { id: "mix", page: "downloads", feature: "sets", at: () => $('[data-setx="mix"]'), when: inSets,
    title: () => tr("Mix and match"),
    open: tourSetsOn,
    body: () => esc(tr("Mix and match picks an avatar and an outfit at random from what you own, by your tags' kinds: an Avatar tag on your bases, and Clothing tags on your clothes. Keep the picks you like, pick the rest again, and make a set of them.")),
    leave: tourSetsOff },
  { id: "updates", page: "downloads", at: () => $('#views [data-view="updates"]'),
    title: () => tr("Asset updates"),
    body: () => esc(tr("When a store has newer files for something you downloaded, it's listed here. Settings can keep the previous version too, so you can go back.")) },
  { id: "space", page: "downloads", at: () => $('#views [data-view="space"]'),
    title: () => tr("Disk space"),
    body: () => esc(tr("What takes the most room, files kept twice, what no project uses, and products you have from more than one store. Try it: Disk space.")),
    done: () => state.view === "space" },
  { id: "dupes", page: "downloads", at: () => $('[data-space="dupes"]') || $("#viewBar:not([hidden])"), when: () => state.view === "space",
    title: () => tr("Free some room"),
    body: () => esc(tr("Choose from any of these lists to move things to another library folder, archive them or delete their files. From more than one store keeps one store's copy, and the others won't download again.")),
    leave: () => showView("downloads") },
  { id: "local", page: "downloads", feature: "local", at: () => $('.apptabs a[href="/downloads#store=Local"]'),
    title: () => tr("Local"),
    body: () => esc(tr("Your own packages, textures and materials can live here alongside what you've bought. Tag, search and import them into Unity like everything else, each with a picture of your choosing. Add your own, in Local, brings them in.")) },
  { id: "projects", page: "downloads", feature: "projects", at: () => $("#projectsTab"),
    title: () => tr("Projects"),
    body: () => esc(tr("Projects lists your Unity projects: the same list as VRChat's Creator Companion and ALCOM (another app for managing VRChat projects). Make one from a template, with the packages and library products it needs, open it in Unity, and change its packages. With Hoard for Unity in a project, it also shows what the project uses and its credits.")) + " " +
      esc(tr("Backups, in Projects, lists your projects' backups, marks the old ones, and says when their drive is low on space. You choose which to delete or move to another drive: Hoard never does it by itself.")) },
  { id: "tasks", page: "downloads", at: () => $("#tasksTab"),
    title: () => tr("Tasks"),
    body: () => esc(tr("Everything Hoard does, such as a sync or a download, shows up here while it runs, along with what it found. You can keep working in the meantime.")) },
  { id: "settings", page: "downloads", at: () => $("#menuBtn"),
    title: () => tr("Menu"),
    body: () => esc(tr("Tags, Stores, Rescan and Settings. Settings has your language, light or dark, themes, styles and text size; the routine check; previous versions; more library folders; and Backup, for your tags, sets and settings. This tour is there too.")) },
  { id: "end", page: "downloads",
    title: () => tr("That's the tour"),
    // (the wiki a link, Help in the Menu's: its words translated around it, as a sentence in the page is)
    body: () => esc(tr("You've seen the main things. <0>Hoard's wiki</0> has the rest (Help, in the Menu, opens it too), and What's new, in Settings, lists every change."))
      .replace(/&lt;0&gt;(.*?)&lt;\/0&gt;/, (_, words) => !$("#helpLink") ? words
        : `<a href="${esc($("#helpLink").href)}" target="_blank" rel="noopener noreferrer">${words}</a>`),
    next: () => tr("Finish") },
];
// The tour's steps, leaving out those for a part of Hoard turned off in Features (its tab isn't there to show, and
// the count of steps doesn't count them), as Features has it each time it's read.
Object.defineProperty(TOUR, "steps", { get: () => TOUR_STEPS.filter(s => !s.feature || featureOn(s.feature)) });

function tourSave(id) { try { if (id) sessionStorage.setItem("hoard-tour", id); else sessionStorage.removeItem("hoard-tour"); } catch (e) { /* this page only */ } }
// Make the tour's ring and card, once.
function tourBuild() {
  if (TOUR.card) return;
  TOUR.ring = document.createElement("div");
  TOUR.ring.className = "tour-ring";
  TOUR.ring.setAttribute("aria-hidden", "true");
  TOUR.card = document.createElement("div");
  TOUR.card.className = "tour-card";
  TOUR.card.setAttribute("role", "dialog");
  TOUR.card.setAttribute("aria-labelledby", "tourTitle");
  TOUR.card.setAttribute("aria-describedby", "tourBody");
  TOUR.card.setAttribute("translate", "no");   // (in your language already: tr())
  TOUR.card.tabIndex = -1;
  TOUR.card.innerHTML = `<p class="tour-n" id="tourN"></p><h2 id="tourTitle"></h2><p id="tourBody"></p>` +
    `<p class="tour-try" id="tourTry" hidden></p>` +
    `<div class="tour-go"><button class="linkish" data-tour="end"></button>` +
    `<span><button class="ghost sm" data-tour="back"></button> <button class="primary sm" data-tour="next"></button></span></div>`;
  TOUR.card.addEventListener("click", e => {
    const b = e.target.closest("[data-tour]");
    if (b) tourMove(b.dataset.tour);
  });
  document.body.append(TOUR.ring, TOUR.card);
}
// Start the tour, at a step, closing any window open.
function tourStart(at = 0) {
  tourBuild();
  if ($("#tourNote")) $("#tourNote").hidden = true;
  for (const w of document.querySelectorAll(".win:not([hidden])")) if (WINDOWS[w.id]) WINDOWS[w.id]();   // (Settings, where it was started)
  uiSave({ toured: true, ...spotsAllSeen() });   // offered no more, however it ends (and it shows what's new)
  TOUR.pick = tourPick();
  TOUR.i = -1;
  tourShow(at, 1);
  clearInterval(TOUR.timer);
  TOUR.timer = setInterval(tourTick, 250);
}
// End the tour (remembering it was finished, when it was).
function tourEnd(finished) {
  clearInterval(TOUR.timer);
  const step = TOUR.steps[TOUR.i];
  if (step && step.leave) try { step.leave(); } catch (e) { /* gone already */ }
  TOUR.i = TOUR.drawn = -1;
  clearTimeout(TOUR.follow);
  if (TOUR.card) { TOUR.card.remove(); TOUR.ring.remove(); TOUR.card = TOUR.ring = null; }
  tourSave(null);
  if (finished) toast("Take the tour again any time, from Settings.");
}
// to step n, or the next one there's something to show for, going the way you went (dir 1 or -1)
function tourShow(n, dir) {
  const here = onDownloads() ? "downloads" : "library";
  for (; n >= 0 && n < TOUR.steps.length; n += dir) {
    const s = TOUR.steps[n];
    if (s.page !== here) break;
    let ok = true;
    try { ok = !s.when || !!s.when(); } catch (e) { ok = false; }
    // a step about something the page can show for you (Sets and Wishlists' own steps): shown, not passed by
    if (!ok && s.open) try { s.open(); ok = !!s.when(); } catch (e) { ok = false; }
    if (ok) break;
  }
  if (n < 0) n = TOUR.steps.findIndex(s => s.page === here);
  if (n >= TOUR.steps.length) { tourEnd(true); return; }
  const s = TOUR.steps[n];
  if (s.page !== here) {   // the next step is on the other page: off there
    tourSave(s.id);
    navigateApp(s.page === "downloads" ? "/downloads" : "/");
    return;
  }
  TOUR.i = n; TOUR.ready = Date.now() + 600;   // (what you did just before doesn't count for this step)
  tourSave(s.id);
  try { if (s.enter) s.enter(); } catch (e) { /* the page changed under it */ }
  const el = tourTarget(s)[0];
  if (el) el.scrollIntoView({ block: "center", inline: "nearest", behavior: motionOk() ? "smooth" : "auto" });
  tourDraw();
}
// Go to the tour's next or last step, or end it.
function tourMove(how) {
  const s = TOUR.steps[TOUR.i];
  if (how === "end") { tourEnd(false); return; }
  TOUR.back = how === "back";   // (which way, for a step's leave)
  if (s && s.leave) try { s.leave(); } catch (e) { /* gone already */ }
  if (how === "next" && s && s.go) { tourSave(s.id); navigateApp(s.go === "downloads" ? "/downloads" : "/"); return; }
  tourShow(TOUR.i + (how === "back" ? -1 : 1), how === "back" ? -1 : 1);
}
// Draw the tour's step: its words, its buttons, and the ring round what it's about.
function tourDraw() {
  const s = TOUR.steps[TOUR.i], c = TOUR.card;
  if (!s || !c) return;
  const last = TOUR.i === TOUR.steps.length - 1;
  c.querySelector("#tourN").textContent = tr("{0} of {1}", TOUR.i + 1, TOUR.steps.length);
  c.querySelector("#tourTitle").textContent = s.title();
  c.querySelector("#tourBody").innerHTML = s.body();
  c.querySelector("#tourTry").hidden = !s.done;
  c.querySelector("#tourTry").textContent = tr("Try it, and the tour goes on by itself.");
  c.querySelector("#tourTry").classList.remove("done");
  c.querySelector('[data-tour="end"]').textContent = last ? "" : tr("End the tour");
  c.querySelector('[data-tour="end"]').hidden = last;
  const back = c.querySelector('[data-tour="back"]');
  back.textContent = tr("Back");
  back.hidden = TOUR.i === 0 || TOUR.steps[TOUR.i - 1].page !== s.page;
  c.querySelector('[data-tour="next"]').textContent = s.next ? s.next() : s.done ? tr("Skip") : tr("Next");
  if (TOUR.drawn !== -1 && TOUR.drawn !== TOUR.i && motionOk()) {   // another step: the card follows the ring there
    c.classList.add("tour-wait");
    clearTimeout(TOUR.follow);
    TOUR.follow = setTimeout(() => c.classList.remove("tour-wait"), TOUR_FOLLOW);
  }
  TOUR.drawn = TOUR.i;
  tourPlace();
  // the card has the focus, so its words are read out and Next is a Tab away, unless you're typing (the search)
  if (!document.activeElement || !document.activeElement.matches("input, textarea, select")) c.focus({ preventScroll: true });
}
// what a step points at: one element, or a few together (a section of the details), as they are on the page now
function tourTarget(s) {
  let got = null;
  try { got = s.at ? s.at() : null; } catch (e) { got = null; }
  return (Array.isArray(got) ? got : [got]).filter(e => e && e.isConnected);
}
// the ring round the part the step is about (the rest dimmed), and the card beside it where there's room
function tourPlace() {
  const s = TOUR.steps[TOUR.i], c = TOUR.card, ring = TOUR.ring;
  if (!s || !c) return;
  const rects = tourTarget(s).map(e => e.getBoundingClientRect()).filter(b => b.width > 0 && b.height > 0);
  const r = rects.length ? { left: Math.min(...rects.map(b => b.left)), top: Math.min(...rects.map(b => b.top)),
                             right: Math.max(...rects.map(b => b.right)), bottom: Math.max(...rects.map(b => b.bottom)) } : null;
  if (r) { r.width = r.right - r.left; r.height = r.bottom - r.top; }
  const seen = r && r.bottom > 0 && r.top < innerHeight;
  const z = pageZoom(), pad = 6, gap = 14, m = 12, w = c.offsetWidth * z, h = c.offsetHeight * z;   // (the window's pixels: see pageZoom)
  ring.classList.toggle("none", !seen);
  c.classList.toggle("middle", !seen);
  if (!seen) { c.style.left = c.style.top = ""; c.classList.remove("docked"); ring.removeAttribute("style"); return; }
  const top = Math.max(r.top - pad, 0), bottom = Math.min(r.bottom + pad, innerHeight);
  Object.assign(ring.style, { left: `${(r.left - pad) / z}px`, top: `${top / z}px`, width: `${(r.width + pad * 2) / z}px`, height: `${(bottom - top) / z}px` });
  if (innerWidth <= 560) { c.style.left = c.style.top = ""; c.classList.add("docked"); return; }
  c.classList.remove("docked");
  let x, y;
  if (innerHeight - bottom >= h + gap + m) { y = bottom + gap; x = r.left; }
  else if (top >= h + gap + m) { y = top - gap - h; x = r.left; }
  else if (innerWidth - r.right >= w + gap + m) { x = r.right + pad + gap; y = r.top; }
  else if (r.left >= w + gap + m) { x = r.left - pad - gap - w; y = r.top; }
  else { x = innerWidth - w - m; y = innerHeight - h - m; }   // a big part (the grid): in its corner
  c.style.left = `${Math.max(m, Math.min(x, innerWidth - w - m)) / z}px`;
  c.style.top = `${Math.max(m, Math.min(y, innerHeight - h - m)) / z}px`;
}
// Keep the ring on what the step is about, and go on once it's been done.
function tourTick() {
  const s = TOUR.steps[TOUR.i];
  if (!s || !TOUR.card) return;
  tourPlace();
  let done = false;
  try { done = !!(s.done && Date.now() > TOUR.ready && s.done()); } catch (e) { done = false; }
  if (done) {   // said on the card at once, then on to the next step a moment later
    TOUR.ready = Infinity;
    const said = TOUR.card.querySelector("#tourTry");
    said.textContent = tr("Done: on to the next step.");
    said.classList.add("done");
    setTimeout(() => { if (TOUR.steps[TOUR.i] === s) tourMove("next"); }, 700);
  }
}
/* ---------- New here (issue #244): the first time Hoard opens after an update that brings something easy to miss, a
   short note beside it says so, once; Got it puts it away for good. Never on a new install: the tour shows it all, and
   answering the tour's offer counts every note as seen. */
const NEW_SPOTS = [
  { id: "product-type", at: '[data-sec="product-type"]',
    text: "New: Product type. Hoard works out what each product is, so you can show only avatars, clothing, hair and so on. To change one, open its details." },
  // 5.2.0 beta 5: each placed where it is, as that's drawn (showSpots runs there too)
  { id: "problems", at: "#views",
    text: "New: a product with something wrong (files missing or changed on disk, a download that didn't finish) has a red mark on its tile, and its details say what to do. Downloads' Problems lists them all." },
  { id: "adult", at: "#detail .d-adult",
    text: "New: a product for adults has an 18+ mark, and its picture is blurred until you click it (you can turn that off in Settings, under Accessibility). If Hoard gets it wrong, choose Mark as 18+ or It isn't for adults, and your choice wins." },
  { id: "photo-marks", at: ".setphotos-shown",
    text: "New: show where each product is on a photo with Mark products on it..., under the photo. The marks go with the set when you share it." },
  { id: "quick-store", at: "#storeRows .store-row",
    text: "New: Quick refresh for one store reads only the start of its library and of the wishlists you keep from it." },
];
// What the tour's offer, once answered, saves: every note seen.
const spotsAllSeen = () => ({ spots_seen: [...new Set([...(UI.spots_seen || []), ...NEW_SPOTS.map(s => s.id)])] });
// Put each note not seen yet beside what it's about (once the page has it to show).
function showSpots() {
  if (!UI.toured) return;   // (a new install: the tour)
  const seen = new Set(UI.spots_seen || []);
  for (const s of NEW_SPOTS) {
    const at = document.querySelector(s.at);
    if (seen.has(s.id) || !at || document.querySelector(`.new-spot[data-spot="${s.id}"]`)) continue;
    const note = document.createElement("div");
    note.className = "new-spot"; note.dataset.spot = s.id; note.setAttribute("role", "note");
    note.innerHTML = `<p>${esc(tr(s.text))}</p><button class="ghost sm" data-spot-ok>${esc(tr("Got it"))}</button>`;
    at.after(note);
  }
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-spot-ok]");
  if (!b) return;
  const note = b.closest(".new-spot");
  note.remove();
  uiSave({ spots_seen: [...new Set([...(UI.spots_seen || []), note.dataset.spot])] });
});
// on each page: carry on where the tour was (from the Library to Downloads), and the Library offers it, once
function tourResume() {
  let id = null;
  try { id = sessionStorage.getItem("hoard-tour"); } catch (e) { id = null; }
  if (!id) return false;
  const n = TOUR.steps.findIndex(s => s.id === id), here = onDownloads() ? "downloads" : "library";
  if (n < 0) { tourSave(null); return false; }
  const s = TOUR.steps[n];
  if (s.page === here) tourStart(n);
  else if (s.go === here) tourStart(n + 1);
  else tourSave(null);   // somewhere else since: it ends there
  return true;
}
// Offer the tour, or go on with one started on the other page.
function tourOffer() {
  const note = $("#tourNote");
  let going = null;
  try { going = sessionStorage.getItem("hoard-tour"); } catch (e) { going = null; }
  if (!note || going || TOUR.offered || TOUR.i >= 0 || (UI && UI.toured) || !DATA.setup_done || !tourCount() || ($("#setup") && !$("#setup").hidden)) return;
  TOUR.offered = true;
  note.hidden = false;
}
// The tour's buttons: Take the tour again, and its card's.
function wireTour() {
  const again = $("#tourAgain");
  if (again) again.addEventListener("click", () => {
    if (onDownloads()) { tourSave(TOUR.steps[0].id); navigateApp("/"); } else tourStart(0);
  });
  const note = $("#tourNote");
  if (note) note.addEventListener("click", e => {
    const b = e.target.closest("[data-tour-note]");
    if (!b) return;
    note.hidden = true;
    if (b.dataset.tourNote === "go") tourStart(0); else { uiSave({ toured: true, ...spotsAllSeen() }); toast("Take the tour any time, from Settings."); }
  });
  addEventListener("resize", () => { if (TOUR.i >= 0) tourPlace(); });
  document.addEventListener("scroll", () => { if (TOUR.i >= 0) tourPlace(); }, { capture: true, passive: true });
  // the bar settling (fitBar) moves everything under it, a moment after the window or the text size changes
  if ($(".bar")) new ResizeObserver(() => { if (TOUR.i >= 0) tourPlace(); }).observe($(".bar"));
}
