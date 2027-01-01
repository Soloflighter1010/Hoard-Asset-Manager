/* Try Hoard (issue #394): Hoard's own pages, in the visitor's browser, with this standing in for Hoard's local server.
   scripts/build_site_demo.py builds the pages (index.html, downloads.html) from the app's, with what a real Hoard's
   server answered them (#demo-data): this runs before the app's own script, and answers its requests from that.

   - It starts by saying what Hoard is, with a picture of the demo's stores, signed in (a picture: no box to type
     in, as Hoard itself never asks for a password, and nothing is sent to any store). Look around shows the library.
   - Tags, marks (archive, remove, hide, 18+), sets and wishlists, and how Hoard looks (Settings) change as they do in
     Hoard, here in the page, until its tab is closed (sessionStorage).
   - Sets can be brought in as in Hoard: Add a shared set (a set's code, or its short link, fetched from Hoard's share
     server and unlocked here with its key, which is never sent), and Import JSON (a set's file, read here). The
     website's set viewer and set maker open one here: #import=<its code or short link>.
   - Add your own, in Local, tries a creator's own product: its asset-manifest.json, or the folder or zip they sell,
     read here (the website's manifest-rules.js and manifest-zip.js: HoardManifest) and shown in Local as Hoard shows
     it, with its picture, Hoard ready, until the page is left. The website's manifest maker hands one over (#try,
     with what it made in localStorage for a moment). Local has Hoard's example product (examples/) to look at.
   - It comes in each language the website is in (Brazilian Portuguese at demo/pt-br/), and Settings' language goes
     from one to the other. What's said here is written in English, and the app's own translator (web/shared.js) shows it
     in the page's language, from the words the build put in the page (site/i18n/pt-BR.scripts.json's "demo.js").
   - What needs Hoard on your computer (downloading, opening folders, Unity, reading the stores) says so, with
     Download Hoard.
   - Pictures come from the stores' own image hosts (and a shared set's photos from the photo sites Hoard takes). The
     page's policy lets nothing else leave the browser, but a short link's locked set from Hoard's share server: every
     other request the app makes is answered here. */
"use strict";
(() => {
  const DATA = JSON.parse(document.getElementById("demo-data").textContent);
  const KEPT = "hoard-demo";   // sessionStorage: what changed, and the sign-in, until the tab is closed
  const BASE = location.pathname.replace(/\/(downloads(\.html)?|index\.html)?$/, "");   // where the demo is: /demo
  const LANG = document.documentElement.lang || "en", LANGUAGES = DATA.languages || { en: "English" };
  // A language's folder, here and on the website, by its code: "pt-BR" is at pt-br/, and English has none.
  const folderOf = code => code === "en" ? "" : `${code.toLowerCase()}/`;
  const FOLDER = folderOf(LANG);   // this page's
  const HOME = FOLDER ? BASE.slice(0, -FOLDER.length) : BASE;   // the demo in English: /demo
  const CAME = location.hash;   // the address as it was opened (a set to bring in goes along to the demo in another language)
  // The demo in another language, at this site's own address whatever this page's is: path: the page in it, and what's after.
  const inLanguage = (code, path) => `${location.origin}${HOME}/${folderOf(code)}${path}`;
  const GO = "hoard-demo-language";   // sessionStorage: the language just chosen in Settings, for the page as it comes again
  const DOWNLOAD = `/${FOLDER}#download`, MAKER = `/${FOLDER}manifest.html`;
  const NEEDS = "That needs Hoard on your computer: this is the demo, in your browser.";
  const OURS = /^\/(api|thumb|setpic|setphoto|files|look|preview)\//;
  const SHARE = "https://hoard-share.furryup.link";   // Hoard's share server: where a short link's set is kept, locked
  const SHORT_ID = /^[0-9A-Za-z]{10}$/;
  // where each store keeps its products' pictures, and the photo sites a shared set's photos may be on (as the set
  // viewer and Hoard take them: site/set.js, hoard/sets.py)
  const PICTURE_HOSTS = { booth: ["booth.pximg.net"], gumroad: ["public-files.gumroad.com"], jinxxy: [],
                          payhip: ["images.payhip.com"], itch: ["img.itch.zone"] };
  const STORE_SITES = { booth: "booth.pm", gumroad: "gumroad.com", jinxxy: "jinxxy.com", payhip: "payhip.com", itch: "itch.io" };
  const PHOTO_HOSTS = ["i.imgur.com", "i.gyazo.com", "pbs.twimg.com", "cdn.bsky.app", "i.redd.it", "i.postimg.cc", "i.ibb.co",
                       "cdn.discordapp.com", "media.discordapp.net", "booth.pximg.net", "img.itch.zone", "public-files.gumroad.com"];
  const realFetch = window.fetch.bind(window);

  // An answer's key: its path, and its query as name and value pairs in order (but the access key).
  const keyOf = url => JSON.stringify([url.pathname, [...url.searchParams].filter(([k]) => k !== "k").sort()]);
  // Words for a name the demo gives something (a name is shown as it is), in the page's language: the app's tr().
  const inWords = words => typeof tr === "function" ? tr(words) : words;
  // A deep copy of something read from JSON.
  const copy = x => JSON.parse(JSON.stringify(x));

  // Another language chosen in Settings: the app has the page come again, and this goes on to the demo in it.
  try {
    const chosen = sessionStorage.getItem(GO);
    sessionStorage.removeItem(GO);
    if (chosen !== LANG && Object.keys(LANGUAGES).includes(chosen))
      location.replace(inLanguage(chosen, location.pathname.slice(BASE.length + 1) + location.search + CAME));
  } catch (e) { /* no storage: settingsChange says so */ }

  const answers = new Map();   // keyOf(url) -> the answer, as it is now
  for (const [key, value] of Object.entries(DATA.answers)) answers.set(keyOf(new URL(key, location.origin)), copy(value));
  const state = { signedIn: false, changed: {} };   // changed: answers changed here, by key, kept for the tab
  // a set to bring in, from the website's set viewer or set maker (#import=...): out of the address before the app
  // reads it, and offered once the library's shown
  const address = new URLSearchParams(location.hash.slice(1)), bringIn = address.get("import"), handedOver = address.has("try");
  if (bringIn !== null || handedOver) {
    address.delete("import");
    address.delete("try");
    history.replaceState(null, "", location.pathname + location.search + (address.toString() ? "#" + address : ""));
  }
  try {
    const kept = JSON.parse(sessionStorage.getItem(KEPT) || "null");
    if (kept && typeof kept === "object") {
      state.signedIn = kept.signedIn === true;
      for (const [key, value] of Object.entries(kept.changed || {})) if (answers.has(key)) answers.set(key, value);
      state.changed = kept.changed || {};
    }
  } catch (e) { /* no storage (a private window, say): it lasts until the page is left */ }
  // (a product tried in Local lasts until the page is left: its picture was the page's own, gone with it)
  const keptAssets = answers.get(keyOf(new URL("/api/assets", location.origin)));
  if (keptAssets && Array.isArray(keptAssets.assets)) keptAssets.assets = keptAssets.assets.filter(a => !a.tried);
  // (one handed over by the manifest maker: straight to it, the demo's welcome passed by)
  const TRY = "hoard-demo-try";
  let handed = null;
  if (handedOver) {
    try {
      handed = JSON.parse(localStorage.getItem(TRY) || "null");
      localStorage.removeItem(TRY);
      if (!handed || typeof handed.text !== "string" || !(Date.now() - handed.at < 10 * 60 * 1000)) handed = null;
    } catch (e) { handed = null; }
    if (handed) { state.signedIn = true; keep(); }   // (as the welcome's button is: kept for the tab)
  }

  // The answer at a path (no query), or null.
  const at = path => answers.get(keyOf(new URL(path, location.origin))) || null;
  for (const path of ["/api/settings", "/api/library", "/api/assets"]) {   // (what's kept may be from the demo in another)
    const view = at(path);
    if (view && view.display) view.display.language = LANG;
  }
  // Keep the answers that changed, for the rest of the tab's life.
  function keep(...paths) {
    for (const path of paths) {
      const key = keyOf(new URL(path, location.origin));
      if (answers.has(key)) state.changed[key] = answers.get(key);
    }
    try { sessionStorage.setItem(KEPT, JSON.stringify({ signedIn: state.signedIn, changed: state.changed })); }
    catch (e) { /* full, or none: it lasts until the page is left */ }
  }

  // ---- the requests the app makes, answered here

  let signedInNow, libraryShown;
  const signIn = new Promise(done => { signedInNow = done; });
  const shown = new Promise(done => { libraryShown = done; });   // once the app has the library (for #import)
  if (state.signedIn) signedInNow();

  // A JSON answer.
  const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });

  // Every product the library and Downloads list, wherever it is (for a change to reach both).
  function everyProduct() {
    return [...((at("/api/library") || {}).items || []), ...((at("/api/assets") || {}).assets || [])];
  }
  // The products a change names (by their tag_key).
  const named = keys => { const want = new Set(Array.isArray(keys) ? keys : []); return everyProduct().filter(p => want.has(p.tag_key)); };

  // Tags (hoard/tags.py's actions): onto and off products, and new ones.
  function tagsChange(body) {
    const tagset = (at("/api/library") || {}).tagset || { tags: [] };
    // A tag as Hoard keeps it (tags.clean_tag): lower case, letters, digits and a few marks, 40 at most.
    const tidy = t => String(t || "").toLowerCase().replace(/[^\p{L}\p{N} _.+&'-]+/gu, " ").replace(/\s+/g, " ").trim().slice(0, 40);
    // A tag in the list of tags, when it's new.
    const known = name => { if (name && !tagset.tags.some(t => t.name === name)) tagset.tags.push({ name, match: null, type: null, count: 0 }); };
    if (body.action === "assign") {
      const add = (body.add || []).map(tidy).filter(Boolean), remove = (body.remove || []).map(tidy).filter(Boolean);
      if (!add.length && !remove.length) return json({ error: "Choose products and a tag." }, 400);
      add.forEach(known);
      for (const p of named(body.keys)) p.tags = [...new Set([...(p.tags || []), ...add])].filter(t => !remove.includes(t)).sort();
    } else if (body.action === "create") {
      known(tidy(body.name));
    } else if (body.action === "note") {
      for (const p of named(body.keys)) p.your_note = String(body.note || "").slice(0, 2000);
    } else if (body.action === "set-type") {
      for (const p of named(body.keys)) { p.type = body.type || p.type; p.type_from = body.type ? "you" : p.type_from; }
    } else if (body.action === "delete") {
      const name = tidy(body.name);
      tagset.tags = tagset.tags.filter(t => t.name !== name);
      for (const p of everyProduct()) p.tags = (p.tags || []).filter(t => t !== name);
    } else return needs("Hoard's tag lists");
    const counts = new Map();
    for (const p of (at("/api/library") || {}).items || []) for (const t of p.tags || []) counts.set(t, (counts.get(t) || 0) + 1);
    for (const t of tagset.tags) t.count = counts.get(t.name) || 0;
    keep("/api/library", "/api/assets");
    return json({ ok: true });
  }

  // Marks (Archive, Remove, Hide, 18+, Not a copy): on or off for products.
  function marksChange(body) {
    const on = body.on !== false, products = named(body.keys);
    const mark = { archived: "archived", removed: "removed", hidden: "hidden" }[body.kind];
    for (const p of products) {
      if (mark) p.mark = on ? mark : (p.mark === mark ? null : p.mark);
      else if (body.kind === "unarchived") p.mark = p.mark === "archived" ? null : p.mark;
      else if (body.kind === "apart") p.apart = on;
      else if (body.kind === "adult") { p.adult = on; p.adult_from = on ? "you" : null; if (on) p.not_adult = false; }   // (adult.why's)
      else if (body.kind === "not_adult") { p.not_adult = on; if (on) { p.adult = false; p.adult_from = null; } }
      else return needs("That mark");
    }
    keep("/api/library", "/api/assets");
    return json({ ok: true });
  }

  // A value as plain text of at most n characters, or "".
  const text = (v, n) => typeof v === "string" ? v.normalize("NFC").replace(/[\p{Cc}\p{Cf}]/gu, " ").replace(/\s+/g, " ").trim().slice(0, n) : "";
  // An https address on one of these hosts (or, with subdomains, under one), or "".
  function https(value, hosts, subdomains = false) {
    if (typeof value !== "string" || value.length > 600) return "";
    let u;
    try { u = new URL(value); } catch (e) { return ""; }
    const host = u.hostname.toLowerCase();
    if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443")) return "";
    return hosts.some(h => host === h || (subdomains && host.endsWith("." + h))) ? u.href : "";
  }
  // A set's code unpacked (hoard/sets.py's _pack, as the set viewer reads it): its JSON. Throws when it isn't one.
  async function unpack(code) {
    if (!code.startsWith("H1.") || code.length > 256 * 1024) throw new Error("That isn't a Hoard set code. A set's code starts with H1.");
    try { return await unpacked(code); }
    catch (e) { throw e instanceof TooLarge ? e : new Error("That set code is damaged or cut short. Copy all of it and try again."); }
  }
  class TooLarge extends Error {}
  // A set code's JSON (unpack, which says what's wrong with one in Hoard's words).
  async function unpacked(code) {
    const b64 = code.slice(3).replace(/-/g, "+").replace(/_/g, "/");
    const bytes = Uint8Array.from(atob(b64 + "===".slice((b64.length + 3) % 4)), c => c.charCodeAt(0));
    const reader = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader(), parts = [];
    let size = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.length;
      if (size > 1024 * 1024) { reader.cancel(); throw new TooLarge("That set is too large."); }
      parts.push(value);
    }
    return JSON.parse(new TextDecoder().decode(await new Blob(parts).arrayBuffer()));
  }
  // A product a shared set or a set's file brings, checked as Hoard checks one: its store, name, creator, store page
  // and picture (from its store's own host). null when it isn't one.
  function product(store, id, name, creator, url, picture, adult) {
    store = String(store || "").toLowerCase();
    name = text(name, 300);
    if (!PICTURE_HOSTS[store] || !name) return null;
    return { store, id: text(id == null ? "" : String(id), 120), name, creator: text(creator, 200), url: https(url, [STORE_SITES[store]], true),
             picture: https(picture, PICTURE_HOSTS[store]), adult: adult === true || adult === 1 };
  }
  // A shared set from its code, or a link with it (hoard/sets.py's from_code).
  async function fromCode(given) {
    let code = String(given || "").trim();
    if (code.includes("#")) code = code.split("#")[1];
    const doc = await unpack(code.replace(/\s+/g, ""));
    if (!doc || doc.v !== 1 || !Array.isArray(doc.i)) throw new Error("That isn't a Hoard set code.");
    const items = doc.i.slice(0, 500).filter(Array.isArray).map(r => product(r[0], r[1], r[2], r[3], r[4], r[5], r[6])).filter(Boolean);
    if (!items.length) throw new Error("That set has no products Hoard can show.");
    const photos = (Array.isArray(doc.p) ? doc.p.slice(0, 8) : []).map(u => https(u, PHOTO_HOSTS)).filter(Boolean);
    const note = typeof doc.d === "string" ? doc.d.split(/\r?\n/).slice(0, 20).map(l => text(l, 1000)).join("\n").trim() : "";
    return { name: text(doc.n, 60) || inWords("A shared set"), note, photos, items };
  }
  // A set from its JSON file (Export JSON...'s: hoard/sets.py's import_json).
  function fromFile(raw) {
    const s = raw && raw.format === "hoard-set" && raw.version === 1 && raw.set;
    if (!s || !Array.isArray(s.items) || !text(s.name, 60)) throw new Error("That file isn't a set's or wishlist's JSON.");
    const known = s.products && typeof s.products === "object" ? s.products : {};
    const items = s.items.slice(0, 500).map(k => { const p = known[k] || {}; return product(p.store, p.id, p.name, p.creator, p.url || p.page, p.thumbnail || p.picture, p.adult); })
      .filter(Boolean);
    return { name: text(s.name, 60), note: typeof s.note === "string" ? s.note.slice(0, 4000) : "",
             photos: (Array.isArray(s.photos) ? s.photos.slice(0, 8) : []).map(u => https(u, PHOTO_HOSTS)).filter(Boolean),
             items, kind: s.kind === "wishlist" ? "wishlist" : null };
  }
  // A short link's locked set, from Hoard's share server (the page unlocks it with the link's key, never sent).
  async function fromShare(id) {
    if (!SHORT_ID.test(String(id || ""))) return json({ error: "That short link has run out (short links last 14 days), or whoever shared it deleted it." }, 404);
    try {
      const r = await realFetch(`${SHARE}/v1/sets/${id}`, { credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer" });
      const got = r.ok ? await r.json() : null;
      if (!got || typeof got.data !== "string" || !/^[A-Za-z0-9_-]{1,400000}$/.test(got.data))
        return json({ error: r.status === 404 || r.status === 410 ? "That short link has run out (short links last 14 days), or whoever shared it deleted it."
                                                                   : "That short link's set couldn't be had. Try again in a moment." }, r.ok ? 502 : 404);
      return json({ ok: true, data: got.data, expires: Number(got.expires) || 0 });
    } catch (e) { return json({ error: "Hoard's share server didn't answer. Try again in a moment." }, 502); }
  }

  // Sets and wishlists (hoard/sets.py's actions): made, renamed, deleted, noted, products in and out, and brought in
  // (a shared set's code or short link, or a set's file).
  async function setsChange(body) {
    if (body.action === "open-short") return fromShare(body.short);
    if (body.action === "import" || body.action === "import-json") {
      let got;
      try { got = body.action === "import" ? await fromCode(body.code) : fromFile(body.file); }
      catch (e) { return json({ error: e.message || "That isn't a set Hoard can add." }, 400); }
      return json({ ok: true, made: addSet(got, true, body.action === "import") });
    }
    return setsChangeOwn(body);
  }

  // A set (or wishlist) added to the Sets tab, its products shown as owned when they're in the library; brought in
  // (a shared one), its name made its own when it's taken. One from someone's link (a code or a short link) is kept
  // apart from your own, its photos shown when you ask, as Hoard does (hoard/sets.py's from_link). Returns its id.
  function addSet(got, broughtIn, fromLink = false) {
    const view = at("/api/sets") || { sets: [] }, lib = at("/api/library") || {};
    const summary = lib.sets || (lib.sets = []), library = (lib.items || []);
    let name = got.name;
    for (let n = 2; broughtIn && view.sets.some(s => s.name === name); n++) name = `${got.name} (${n})`;
    const id = Math.random().toString(16).slice(2, 10);
    const seen = new Set();
    const items = got.items.map(p => {
      // the library's own product: by its key, its store page, its id there, or its name (as Hoard matches them)
      const mine = library.find(i => i.tag_key === p.key) || (p.url && library.find(i => i.url === p.url)) ||
                   (p.id && library.find(i => i.store === p.store && String(i.id) === p.id)) ||
                   library.find(i => i.store === p.store && i.name.toLowerCase() === String(p.name).toLowerCase());
      return { key: mine ? mine.tag_key : `${p.store}:${p.id || p.name.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "")}`, store: p.store,
               name: mine ? mine.name : p.name, creator: mine ? mine.creator : p.creator, url: (mine && mine.url) || p.url,
               pic: "", picture: (mine && mine.thumbnail) || p.picture, owned: !!mine, lib: null, download: null, local: false,
               placeholder: false, mark: null, adult: !!(p.adult || (mine && mine.adult)) };
    }).filter(i => !seen.has(i.key) && seen.add(i.key));   // (each product once, as Hoard keeps a set)
    const made = { id, name, note: got.note || "", dependencies: [], photos: got.photos || [], marks: {}, photo_p: [],
                   cover: null, short: null, short_ended: null, items, ...(got.kind === "wishlist" ? { kind: "wishlist" } : {}),
                   ...(fromLink ? { from_link: true } : {}) };
    view.sets.push(pictured(made));
    summary.push({ id, name, kind: got.kind === "wishlist" ? "wishlist" : null, items: items.map(i => i.key),
                   owned: items.filter(i => i.owned).length, adult: items.some(i => i.adult) });
    downloadsSets();
    keep("/api/sets", "/api/library", "/api/assets");
    return id;
  }

  // Each of a set's products' picture, as Hoard gives it (hoard/api/sets.py): the library's own picture for one in
  // the library, else the one the set brought (a shared set's, from its store's own host), else none, and its
  // initials show. A set brought in or changed here had none, so every product showed its initials (issue #460).
  function pictured(s) {
    const library = new Map(((at("/api/library") || {}).items || []).filter(p => p.thumbnail).map(p => [p.tag_key, p]));
    s.items.forEach((i, n) => {   // (a /setpic/ address is the product's place in the list: given again after a change)
      i.pic = library.has(i.key) ? "/thumb/" + encodeURIComponent(i.key).replace(/%3A/g, ":")
            : i.picture || String(i.pic || "").startsWith("/setpic/") ? `/setpic/${s.id}/${n}` : i.pic || "";
    });
    return s;
  }

  // Sets' own changes: made, renamed, deleted, noted, and products in and out.
  function setsChangeOwn(body) {
    const view = at("/api/sets") || { sets: [] }, lib = at("/api/library") || {};
    const summary = lib.sets || (lib.sets = []);
    const one = view.sets.find(s => s.id === body.id), short = summary.find(s => s.id === body.id);
    const byKey = new Map(everyProduct().map(p => [p.tag_key, p]));
    // A product as a set lists it (what the Sets tab shows of it).
    const entry = key => {
      const p = byKey.get(key) || {};
      return { key, store: p.store, name: p.name || key, creator: p.creator, url: p.url, pic: "", owned: byKey.has(key),
               lib: null, download: null, local: false, placeholder: false, mark: p.mark || null, adult: !!p.adult };
    };
    const name = String(body.name || "").trim().slice(0, 120);
    if (body.action === "create") {
      if (!name) return json({ error: "Give the set a name." }, 400);
      const items = [...new Set(body.items || [])].map(entry);
      const id = addSet({ name, note: String(body.note || ""), photos: [], kind: body.kind,
                          items: items.map(i => ({ ...i, picture: (byKey.get(i.key) || {}).thumbnail || "" })) }, false);
      return json({ ok: true, made: id });
    }
    if (!one) return json({ error: "That set isn't there anymore." }, 400);
    if (body.action === "rename") { if (!name) return json({ error: "Give the set a name." }, 400); one.name = name; short.name = name; }
    else if (body.action === "delete") { view.sets = view.sets.filter(s => s !== one); lib.sets = summary.filter(s => s !== short); }
    else if (body.action === "note") one.note = String(body.note || "").slice(0, 4000);
    else if (body.action === "add" || body.action === "remove") {
      const keys = new Set(body.items || []);
      if (body.action === "add") { for (const k of keys) if (!one.items.some(i => i.key === k)) one.items.push(entry(k)); }
      else one.items = one.items.filter(i => !keys.has(i.key));
      pictured(one);   // (each picture's place in the list, again)
      short.items = one.items.map(i => i.key);
      short.owned = short.items.filter(k => byKey.has(k)).length;
    } else return needs("That change to a set");
    downloadsSets();
    keep("/api/sets", "/api/library", "/api/assets");
    return json({ ok: true });
  }

  // Downloads' own list of the sets (hoard/api/downloads.py's), from the Sets tab's: each set with what of it is
  // downloaded, so a set made, renamed or deleted shows there too.
  function downloadsSets() {
    const downloads = at("/api/assets"), view = at("/api/sets");
    if (!downloads || !view) return;
    const downloaded = new Set((downloads.assets || []).map(a => a.tag_key)), was = new Map((downloads.sets || []).map(s => [s.id, s]));
    downloads.sets = view.sets.map(s => ({ ...(was.get(s.id) || {}), id: s.id, name: s.name, note: s.note || "",
                                           ...(s.kind ? { kind: s.kind } : {}), items: s.items.map(i => i.key).filter(k => downloaded.has(k)),
                                           adult: s.items.some(i => i.adult) }));
  }

  // The language, chosen in Settings: the demo's in each that Hoard is (the page comes again there, see GO).
  function languageChange(chosen) {
    const has = Object.keys(LANGUAGES);
    if (chosen === "system")   // (your computer's: the first of the browser's that the demo has)
      chosen = (navigator.languages || []).map(l => has.find(h => h.split("-")[0] === l.toLowerCase().split("-")[0])).find(Boolean) || "en";
    if (!has.includes(chosen)) return needs("Hoard in another language");
    try { sessionStorage.setItem(GO, chosen); }
    catch (e) { return needs("Hoard in another language"); }
    return json({ ok: true, settings: at("/api/settings") });
  }

  // Settings: how Hoard looks (its theme, style, text and the rest) changes here, as do the page's own choices it
  // keeps (a sort, a layout, the tour taken: "ui"); the rest needs Hoard.
  function settingsChange(body) {
    const settings = at("/api/settings");
    if (!settings) return needs("Settings");
    if (body.display && "language" in body.display) return languageChange(body.display.language);
    if (Object.keys(body).some(k => k !== "display" && k !== "ui")) return needs("That setting");
    if (body.ui && typeof body.ui === "object") {   // (as Hoard keeps them: each part merged into what's there)
      for (const path of ["/api/library", "/api/assets"]) {
        const view = at(path);
        if (!view) continue;
        view.ui = view.ui || {};
        for (const [k, v] of Object.entries(body.ui))
          view.ui[k] = v && typeof v === "object" && !Array.isArray(v) ? { ...(view.ui[k] || {}), ...v } : v;
      }
      keep("/api/library", "/api/assets");
      if (!body.display) return json({ ok: true, settings });
    }
    const d = settings.display = { ...settings.display, ...body.display };
    const theme = (DATA.themes || {})[d.theme];
    if (theme) {   // (its colours, its look today and whether it has shapes of its own, as Hoard's own answer says)
      d.theme_css = theme[d.mode] || theme.system;
      d.look = (DATA.looks || {})[d.theme] || d.theme;
      d.shape = (DATA.shapes || {})[d.look] || "";
      d.shaped = !!d.shape;
    }
    // (the Library reads it from /api/library, Downloads and Local from /api/assets: issue #459)
    for (const path of ["/api/library", "/api/assets"]) { const view = at(path); if (view) view.display = d; }
    keep("/api/settings", "/api/library", "/api/assets");
    return json({ ok: true, settings });
  }

  // What the page asks for by itself, in the background (a set's prices, pictures' looks): answered as Hoard answers
  // when there's nothing to do, without a word, as nobody asked.
  const quiet = () => json({ ok: true, started: false });
  const CHANGES = { "/api/tags": tagsChange, "/api/marks": marksChange, "/api/sets": setsChange, "/api/settings": settingsChange,
                    "/api/unlock/touch": () => json({ unlocked: false, lock_in: 0 }), "/api/sets/prices": quiet,
                    "/api/picture-looks": quiet, "/api/tasks/pictures": quiet, "/api/tasks/background": quiet,
                    "/api/unity-picture": quiet,
                    // Local's sync folder, read (a POST with nothing in it, as the build kept it, with a folder to suggest, so
                    // the window that explains it shows here too); a change needs Hoard
                    "/api/local/sync": body => body.consider !== undefined ? json({ ok: true, place: { new: true, inside: 0 } })
                      : Object.keys(body).length ? needs("Local's sync folder")
                      : json({ ...(at("/api/local/sync") || { ok: true }), suggest: "D:\\Hoard Sync", explorer: { here: true, kind: "explorer", on: true } }) };

  // An answer saying what needs Hoard itself, and the note that says so on the page.
  function needs(what) {
    notice(what);
    return json({ error: NEEDS }, 409);
  }

  // One of the app's requests, answered.
  function answer(method, url, body) {
    if (method !== "GET") return (CHANGES[url.pathname] || (() => needs("")))(body || {});   // (a Response, or one to come)
    const got = answers.get(keyOf(url)) || answers.get(keyOf(new URL(url.pathname, location.origin)));
    if (!got) return json({ error: NEEDS }, 404);
    if (url.pathname === "/api/library") {   // signed in to the demo's stores, as the pretend sign-in said
      libraryShown();
      const signed = {};
      for (const s of Object.keys(got.signed_in || {})) signed[s] = (DATA.signin || []).some(x => x.store === s);
      return json({ ...got, signed_in: signed });
    }
    return json(got);
  }

  // The app's requests: Hoard's own answered here (once signed in), anything else as the browser would (the page's
  // policy refuses it).
  window.fetch = async (input, init = {}) => {
    const raw = input instanceof Request ? input.url : String(input);
    const url = new URL(raw, location.href);
    if (url.origin !== location.origin || !OURS.test(url.pathname)) return realFetch(input, init);
    await signIn;
    const method = String(init.method || (input instanceof Request ? input.method : "GET")).toUpperCase();
    let body = null;
    try { body = typeof init.body === "string" && init.body ? JSON.parse(init.body) : null; } catch (e) { body = null; }
    return answer(method, url, body);
  };

  // ---- pictures and files: the app's addresses for them, as the demo has them

  window.HOARD_DEMO = {
    // A picture's address (the app asks Hoard for /thumb/, /setpic/, /files/): the store's own, or none.
    keyed(url) {
      const u = new URL(url, location.origin), pictures = DATA.pictures || {};
      if (u.pathname.startsWith("/thumb/")) {
        const key = decodeURIComponent(u.pathname.slice(7));
        const p = everyProduct().find(x => x.key === key || x.tag_key === key);
        return (p && p.thumbnail) || pictures[key] || "data:,";
      }
      if (u.pathname.startsWith("/files/")) return pictures[decodeURIComponent(u.pathname.slice(7))] || "data:,";
      if (u.pathname.startsWith("/setpic/") || u.pathname.startsWith("/setphoto/")) {
        const [sid, n] = u.pathname.split("/").slice(2);
        const s = ((at("/api/sets") || {}).sets || []).find(x => x.id === sid);
        if (u.pathname.startsWith("/setphoto/")) return (s && s.photos[+n]) || "data:,";
        const item = s && s.items[+n];
        const p = item && (DATA.products || []).find(x => x.name === item.name && x.store === item.store);
        return (item && item.picture) || (p && p.thumbnail) || (item && pictures[item.key]) || "data:,";
      }
      return "data:,";
    },
  };

  // ---- the address: the app's / and /downloads are the demo's own

  // An address the app makes (/, /downloads...), where the demo is.
  const here = url => typeof url === "string" && /^\/(downloads)?([?#]|$)/.test(url) ? BASE + url : url;
  for (const name of ["pushState", "replaceState"]) {
    const real = history[name].bind(history);
    history[name] = (s, title, url) => real(s, title, url === undefined ? url : here(String(url)));
  }
  // A link opened in a new tab (middle click, or with a key held) opens the demo's page, not the website's.
  // (for that click only: the link's own address is back straight after, for the app's tabs to go on working)
  const newTab = e => {
    const a = e.target.closest && e.target.closest("a[href^='/']");
    if (!a || !(e.button === 1 || e.ctrlKey || e.metaKey || e.shiftKey)) return;
    const was = a.getAttribute("href"), demo = here(was);
    if (demo === was) return;
    a.setAttribute("href", demo);
    setTimeout(() => { if (a.getAttribute("href") === demo) a.setAttribute("href", was); });
  };
  window.addEventListener("click", newTab, true);
  window.addEventListener("auxclick", newTab, true);

  // ---- what's drawn: the pretend sign-in, the demo's note, and what needs Hoard

  // (the app's own colours, the website's too: as the theme chosen has them, issue #458)
  const STYLE = `
.demo-cover { position: fixed; inset: 0; z-index: 2147483000; display: grid; place-items: center; padding: 16px;
  background: color-mix(in srgb, var(--cave, #211C18) 88%, transparent); backdrop-filter: blur(6px); }
.demo-card { width: min(520px, 100%); max-height: calc(100vh - 32px); overflow: auto; padding: 28px; border-radius: 18px;
  background: var(--ledge, #2B2520); color: var(--bone, #F4EDE3); box-shadow: 0 20px 60px rgba(0,0,0,.45);
  font: 15px/1.5 "Zen Maru Gothic", system-ui, sans-serif; }
.demo-card h1 { margin: 0 0 6px; font: 28px var(--display, "Dela Gothic One", system-ui, sans-serif); }
.demo-card p { margin: 0 0 14px; opacity: .85; }
.demo-picture { margin: 10px 0; padding: 10px 14px 4px; border: 1px dashed color-mix(in srgb, currentColor 35%, transparent);
  border-radius: 12px; }
.demo-picture figcaption { font-size: 12px; font-weight: 700; letter-spacing: .04em; opacity: .7; }
.demo-picture p { margin: 6px 0 8px; font-size: 13px; }
.demo-store { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; margin: 8px 0; padding: 8px 12px;
  border-radius: 10px; background: color-mix(in srgb, currentColor 7%, transparent); font-size: 13px; }
.demo-store b { font-size: 15px; }
.demo-go { width: 100%; margin-top: 12px; padding: 12px; border: 0; border-radius: 12px; cursor: pointer;
  font: 700 16px "Zen Maru Gothic", system-ui, sans-serif; background: var(--gold, #F0B429); color: var(--gold-ink, #2A1D00); }
.demo-go[disabled] { opacity: .7; cursor: progress; }
.demo-languages { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 18px; margin: 12px 0; }
.demo-language { color: var(--gold-text, var(--gold, #F0B429)); font-weight: 700; }
/* Japanese and Korean headings: the fonts beside the page have English's letters only, and the computer's own for the
   rest are as heavy as they come, beside those */
:root:lang(ja):not([data-font="dyslexic"]) {
  --display: "Dela Gothic One", "Hiragino Sans", "Yu Gothic UI", "Meiryo", "Noto Sans JP", "Noto Sans CJK JP", system-ui, sans-serif; }
:root:lang(ko):not([data-font="dyslexic"]) {
  --display: "Dela Gothic One", "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", "Noto Sans CJK KR", system-ui, sans-serif; }
:lang(ja) :is(h1, h2), :lang(ko) :is(h1, h2), .demo-card:lang(ja) h1, .demo-card:lang(ko) h1 { font-weight: 900; font-synthesis: none; }
.demo-note { position: fixed; left: 16px; bottom: 16px; z-index: 2147482000; display: flex; gap: 10px; align-items: center;
  max-width: calc(100vw - 32px); padding: 8px 10px 8px 14px; border-radius: 999px; background: var(--ledge, #2B2520);
  color: var(--bone, #F4EDE3); box-shadow: 0 6px 24px rgba(0,0,0,.35); font: 13px/1.3 "Zen Maru Gothic", system-ui, sans-serif; }
.demo-note a { padding: 6px 12px; border-radius: 999px; background: var(--gold, #F0B429); color: var(--gold-ink, #2A1D00);
  font-weight: 700; text-decoration: none; white-space: nowrap; }
.demo-note.said { outline: 2px solid var(--gold, #F0B429); }
.demo-again { flex: none; padding: 6px 10px; border: 1px solid color-mix(in srgb, currentColor 30%, transparent); border-radius: 999px;
  background: transparent; color: inherit; font: inherit; font-weight: 700; cursor: pointer; white-space: nowrap; }
.demo-tour { display: block; margin-top: 8px; font-size: .92em; opacity: .85; }
.demo-try { width: min(560px, calc(100vw - 32px)); max-height: calc(100vh - 32px); overflow: auto; padding: 22px 24px; border: 0;
  border-radius: 18px; background: var(--ledge, #2B2520); color: var(--bone, #F4EDE3); box-shadow: 0 20px 60px rgba(0,0,0,.45);
  font: 15px/1.5 "Zen Maru Gothic", system-ui, sans-serif; }
.demo-try::backdrop { background: rgba(0,0,0,.5); }
.demo-try h2 { margin: 0 0 6px; font: 22px "Dela Gothic One", system-ui, sans-serif; }
.demo-try p { margin: 0 0 12px; }
.demo-try-drop { display: grid; place-items: center; min-height: 84px; margin: 4px 0 12px; border: 2px dashed
  color-mix(in srgb, currentColor 30%, transparent); border-radius: 14px; font-weight: 700; opacity: .8; }
.demo-try-drop.on { border-color: var(--gold, #F0B429); opacity: 1; }
.demo-try-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.demo-try-foot { justify-content: space-between; margin: 14px 0 0 !important; }
.demo-try-said ul { margin: 0 0 12px; padding-left: 20px; }
.demo-try-said li { margin: 2px 0; }
.demo-try a { color: var(--gold-text, var(--gold, #F0B429)); font-weight: 700; }
.side { padding-bottom: 72px; }   /* (the filters' last line, Downloads' Check now, scrolls clear of the note) */
.demo-fold { display: none; flex: none; width: 28px; height: 28px; margin-left: -4px; border: 0; border-radius: 50%; padding: 0;
  background: transparent; color: inherit; font: 20px/1 system-ui, sans-serif; cursor: pointer; opacity: .75; }
@media (max-width: 600px) {
  .demo-note { right: 16px; border-radius: 14px; font-size: 12.5px; padding: 6px 6px 6px 12px; }
  .demo-fold { display: inline-block; }
  .demo-note.folded { left: auto; right: 12px; bottom: 12px; padding: 4px; }   /* (Download Hoard alone, at the corner) */
  .demo-note.folded > span, .demo-note.folded .demo-fold, .demo-note.folded .demo-again { display: none; }
  body { padding-bottom: 72px; }   /* (the note never covers the last row) */
  .demo-cover { padding: 10px; }
  .demo-card { padding: 20px 18px; border-radius: 16px; font-size: 14px; }
  .demo-card h1 { font-size: 24px; }
  .demo-card p { margin-bottom: 10px; }
  .demo-picture { padding: 8px 12px 2px; }
  .demo-store { padding: 6px 10px; margin: 6px 0; }
  .demo-go { margin-top: 6px; padding: 11px; }
}`;

  // An element, with its text (never markup).
  function el(tag, props = {}, ...children) {
    const e = Object.assign(document.createElement(tag), props);
    for (const c of children) e.append(c);
    return e;
  }

  // Start over (issue #461): the demo as a first visit has it (signed out, the sample library, sets, tags and look,
  // the tour offered), in this tab. Only the demo's own: what it kept for the tab, and the pages' choices it keeps.
  async function startOver() {
    const said = "Start the demo over? What you've changed and brought in goes, and you're signed out of the demo.";
    if (!(typeof window.ask === "function" ? await window.ask(said, "Start over", true) : confirm(said))) return;   // (Hoard's own ask)
    try {
      for (const key of [KEPT, "hoard-tour", "hoard-setup-step", "hoard-pick-for"]) sessionStorage.removeItem(key);
      for (const key of ["hoard-tile-size", "hoard-dl-tile-size", "hoard-pj-log-levels"]) localStorage.removeItem(key);
    } catch (e) { /* none kept */ }
    location.replace(BASE + "/");   // (the demo's own page, without a set to bring in)
  }

  let note = null, noteText = null, noteTimer = 0;
  const SAYS = "This is the demo: nothing leaves your browser.";
  // The demo's note, at the page's corner: that it's the demo, with Download Hoard.
  // On a phone it folds down to Download Hoard alone (its ×), and opens again to say what needs Hoard.
  function drawNote() {
    noteText = el("span", { textContent: SAYS });
    const fold = el("button", { className: "demo-fold", type: "button", textContent: "×", title: "Hide this note" });
    fold.setAttribute("aria-label", "Hide this note");
    fold.addEventListener("click", () => note.classList.add("folded"));
    const again = el("button", { className: "demo-again", type: "button", textContent: "Start over",
                                 title: "The demo as it was when you came: your changes go" });
    again.addEventListener("click", startOver);
    note = el("div", { className: "demo-note", role: "status" }, noteText, again,
              el("a", { href: DOWNLOAD, textContent: "Download Hoard", target: "_top" }), fold);
    document.body.append(note);
    const bar = document.getElementById("bulk");
    if (bar) new MutationObserver(liftNote).observe(bar, { attributes: true, attributeFilter: ["hidden"], childList: true, subtree: true });
    window.addEventListener("resize", liftNote);
    liftNote();
  }
  // The note, above the selection bar while that's shown (it sat over the bar's buttons), else at the corner.
  function liftNote() {
    if (!note) return;
    const bar = document.getElementById("bulk"), r = bar && !bar.hidden ? bar.getBoundingClientRect() : null;
    const zoom = typeof pageZoom === "function" ? pageZoom() : 1;   // (the window's pixels, the page's own: shared.js)
    note.style.bottom = r && r.height ? `${Math.round((innerHeight - r.top + 10) / zoom)}px` : "";
  }
  // Say on the note what needs Hoard itself, for a while.
  function notice(what) {
    if (!note) return;
    noteText.textContent = what ? what + ": that needs Hoard on your computer." : "That needs Hoard on your computer.";
    note.classList.add("said");
    note.classList.remove("folded");
    clearTimeout(noteTimer);
    noteTimer = setTimeout(() => { noteText.textContent = SAYS; note.classList.remove("said"); }, 6000);
  }

  // The first thing shown: what Hoard is, and a picture (labelled as one) of the demo's stores, signed in. Never a
  // form to sign in with: Hoard itself never asks for a password (each store's own page does), and a box for one, on
  // a website, looks like a page fishing for it (the first-time tester's T-DEMO-1). Look around shows the library.
  function drawSignIn() {
    const stores = (DATA.signin || []).map(s => el("div", { className: "demo-store" },
      el("b", { textContent: s.label }), el("span", { textContent: "Signed in, to the demo's made-up account" })));
    const picture = el("figure", { className: "demo-picture" },
      el("figcaption", { textContent: "A picture, not a form" }), ...stores,
      el("p", { textContent: "In Hoard, you sign in to each store on the store's own page, in a window Hoard opens. " +
                             "Hoard never sees your password. The demo is signed in already, so there's nothing to type." }));
    picture.setAttribute("aria-label", "A picture of the demo's stores, signed in");
    const go = el("button", { className: "demo-go", type: "button", textContent: "Look around" });
    const others = Object.entries(LANGUAGES).filter(([code]) => code !== LANG).map(([code, name]) => {
      const a = el("a", { className: "demo-language", href: inLanguage(code, CAME), lang: code, hreflang: code, textContent: name });
      a.setAttribute("translate", "no");
      return a;
    });
    const card = el("div", { className: "demo-card" },
      el("h1", { textContent: "Try Hoard" }),
      el("p", { textContent: "Hoard keeps what you've bought for VRChat, from Booth, Gumroad, Payhip and itch.io, in one " +
                             "library on your computer: it downloads your products, keeps them in order, and puts them " +
                             "into your Unity projects. This is Hoard in your browser, with a library of real products." }),
      picture, go, el("div", { className: "demo-languages" }, ...others),
      el("p", { textContent: "Nothing you do here leaves your browser. Downloading, opening folders and Unity need " +
                             "Hoard on your computer." }));
    const cover = el("div", { className: "demo-cover", role: "dialog" }, card);
    cover.setAttribute("aria-modal", "true");
    cover.setAttribute("aria-label", "Try Hoard");
    go.addEventListener("click", () => {
      go.disabled = true;
      go.textContent = "Opening the demo…";
      setTimeout(() => {
        state.signedIn = true;
        keep();
        cover.remove();
        drawNote();
        signedInNow();
      }, 350);   // (a moment, as Hoard reading a library is: not long, on a phone)
    });
    document.body.append(cover);
    go.focus();
  }

  // A set from the address (the website's set viewer or set maker): offered as Add a shared set does, with its code
  // in the box, once the library's shown. Nothing's added until it's said so.
  if (bringIn) shown.then(() => setTimeout(() => { if (typeof window.addSharedSet === "function") window.addSharedSet(bringIn); }, 900));

  // ---- Try your product (Add your own, in Local): a creator's asset-manifest.json, or the folder or zip they sell,
  // read here and shown in Local as Hoard shows a product it added with it

  const PICTURE_MAX = 20 * 1024 * 1024;   // the biggest picture Hoard keeps for a tile (local.MAX_PICTURE)
  const PAGE_ORDER = ["booth", "gumroad", "payhip", "itch", "jinxxy"];   // (the page it keeps: asset_manifest.STORES's order)
  let tryBox = null;
  // A tag as Hoard keeps one (tags.clean_tag): what a manifest's kind and avatars suggest.
  const tagOf = t => String(t || "").toLowerCase().replace(/[^\p{L}\p{N} _.+&'-]+/gu, " ").replace(/\s+/g, " ").trim().slice(0, 40);

  // Local's new product, as Hoard lists one it added (Hoard's own answer for the example product, recorded, with
  // this one's): m, its checked manifest, or null for one added as if it had none (named as its folder or zip is);
  // asset, what's in it (assetFrom's, or a manifest's alone); picture, its picture's address here, or "".
  function triedProduct(m, asset, picture) {
    const list = at("/api/assets");
    if (!list) return null;
    const assets = list.assets || (list.assets = []);
    const model = copy(assets.find(a => a.store === "Local") || {});
    const name = String((m && m.name) || asset.name || inWords("Your product")).slice(0, 300), creator = (m && m.creator) || "";
    const folder = ["Local", creator, name].filter(Boolean).join("/");
    const listed = asset.sizes ? [...asset.sizes.entries()] : ((m && m.files) || []).map(f => [f, 0]);
    if (m && !listed.some(([f]) => f === "asset-manifest.json")) listed.push(["asset-manifest.json", 0]);
    const files = listed.sort(([a], [b]) => a.localeCompare(b)).slice(0, 2000).map(([path, size]) => ({ path, size }));
    const id = Math.max(0, ...assets.map(a => +a.id || 0)) + 1;
    const base = "local:" + (name.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "") || "product");
    let key = base;
    for (let n = 2; assets.some(a => a.tag_key === key); n++) key = base + n;
    const thumb = picture ? `_try/${id}` : null;
    // (its page: the first of its store links, as Hoard takes it; which store's, for Local's tabs and Open on the store)
    const pageStore = m && m.store_links ? PAGE_ORDER.find(s => m.store_links[s]) || null : null;
    const page = pageStore ? m.store_links[pageStore] : null;
    if (picture) (DATA.pictures || (DATA.pictures = {}))[thumb] = picture;
    const kept = m && { asset_id: m.asset_id, version: m.version, ...(m.thumbnail ? { thumbnail: m.thumbnail } : {}),
                        ...(m.dependencies ? { dependencies: m.dependencies } : {}), ...(m.generator ? { generator: m.generator } : {}) };
    const entry = { ...model, id, name, creator, tag_key: key, folder, catalog_folder: folder, abs_folder: `C:/Users/You/Hoard/${folder}`,
                    manifest: kept || null, note: m && m.compatible_avatars ? m.compatible_avatars.join(", ").slice(0, 300) : null,
                    tags: [], suggested: m ? [...new Set([m.category, ...(m.compatible_avatars || [])].map(tagOf).filter(Boolean))].slice(0, 30) : [],
                    files, types: [...new Set(files.map(f => (f.path.match(/\.([a-z0-9]{1,12})$/i) || [])[1]).filter(Boolean).map(t => t.toLowerCase()))].sort(),
                    size: files.reduce((n, f) => n + f.size, 0), added: new Date().toISOString(), modified: Date.now() / 1000,
                    thumb, thumb_v: null, page, public: page, source: pageStore,
                    url: null, linked: false, group: "", also_in: [], previous: [], copy_keys: [], mark: null, update: [], adult: false,
                    adult_from: null, store_tags: [], type: null, your_note: "", stack_key: "", problems: [], left_out: [],
                    own_picture: false, used_in: [], tried: true };
    assets.push(entry);
    return entry;
  }

  // A product in Local, its details open (Local opened first, when it isn't).
  async function showInLocal(entry) {
    // the app's views, once its page has made them
    const views = () => (typeof APP !== "undefined" && APP && APP.views) || null;
    const local = document.querySelector('nav.apptabs a[href*="store=Local"]');
    if (local) local.click();
    for (let n = 0; n < 40 && !(views() && APP.active === "downloads"); n++) await new Promise(go => setTimeout(go, 100));
    if (typeof window.load === "function") await window.load();
    const view = views() && views().downloads;
    const shownNow = view && view.byId && view.byId.get(entry.id);
    if (shownNow) view.showDetail(shownNow);
  }

  // What's in what was chosen, or dropped: a manifest alone (a .json file), else assetFrom's (a folder or a zip).
  async function readChosen(files) {
    files = [...files];
    if (files.length === 1 && /\.json$/i.test(files[0].name) && !files[0].webkitRelativePath && !files[0].hoardPath) {
      const f = files[0];
      const taken = HoardManifest.manifestOf(f.size <= 64 * 1024 ? new Uint8Array(await f.arrayBuffer()) : null, f.size);
      return { name: "", names: null, manifest: taken.text ?? null, manifestProblem: taken.problem || null, read: async () => null };
    }
    const got = await HoardManifest.assetFrom(files);
    if (got.error) return got;
    got.sizes = new Map();
    if (got.zip) {   // (each file's size, from the zip's directory)
      const listed = await HoardManifest.zipNamesOf(files[0]);
      for (const e of listed.entries || []) if (e.name.startsWith(got.base)) got.sizes.set(e.name.slice(got.base.length), e.size);
    } else for (const f of files) {
      const path = f.hoardPath || f.webkitRelativePath || f.name;
      got.sizes.set(path.split("/").slice(1).join("/") || f.name, f.size);
    }
    if (got.manifest !== null) got.sizes.set("asset-manifest.json", new Blob([got.manifest]).size);
    for (const name of [...got.sizes.keys()]) if (HoardManifest.systemFile(name, got.zip)) got.sizes.delete(name);
    return got;
  }

  // The files of a dropped folder (each with its path from the folder's parent: hoardPath), read through the drop.
  async function droppedFiles(items) {
    const out = [];
    // Every file under an entry, with its path.
    const walk = async (entry, path) => {
      if (entry.isFile) {
        const f = await new Promise((done, fail) => entry.file(done, fail));
        f.hoardPath = path + f.name;
        out.push(f);
      } else if (entry.isDirectory && out.length < 5000) {
        const reader = entry.createReader();
        for (let batch; (batch = await new Promise((done, fail) => reader.readEntries(done, fail))).length;)
          for (const child of batch) await walk(child, path + entry.name + "/");
      }
    };
    const entries = [...items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
    if (entries.length === 1 && entries[0].isDirectory) { await walk(entries[0], ""); return out; }
    return null;   // (files, not a folder: as they are)
  }

  // Try what was chosen: shown in Local when its manifest checks out; else what's wrong, and a way to see it as Hoard
  // shows it without one.
  async function tryChosen(files) {
    const said = tryBox.querySelector(".demo-try-said");
    said.replaceChildren(el("p", { textContent: "Reading it, here in your browser…" }));
    let asset;
    try { asset = await readChosen(files); } catch (e) { asset = { error: "notzip" }; }
    if (asset.error) {
      said.replaceChildren(el("p", { textContent: asset.error === "empty" ? "That folder has no files in it."
        : asset.error === "names" ? "That zip's file names aren't saved as UTF-8, so Hoard would read them differently. Make it again with a tool that saves names as UTF-8."
        : asset.error === "toobig" ? "That zip can't be read here (it's too big, or keeps its list of files elsewhere). Try its asset-manifest.json alone."
        : "That isn't a zip, a folder or an asset-manifest.json Hoard can read." }));
      return;
    }
    if (asset.manifestProblem) return explain(asset, [asset.manifestProblem]);
    if (asset.manifest === null) return explain(asset, ["There's no asset-manifest.json at its top" + (asset.zip ? " (or in the zip's one folder)" : "") + "."]);
    const { m, problems } = HoardManifest.readManifest(asset.manifest, asset.names);
    if (problems.length) return explain(asset, problems);
    let picture = "";
    if (m.thumbnail) {   // (shown when Hoard would keep it for the tile: PNG, JPEG or WebP, by its bytes)
      const bytes = await asset.read(m.thumbnail, PICTURE_MAX);
      const kind = HoardManifest.pictureKind(bytes);
      if (kind) picture = URL.createObjectURL(new Blob([bytes], { type: kind }));
    }
    const entry = triedProduct(m, asset, picture);
    tryBox.close();
    if (entry) await showInLocal(entry);
    if (typeof window.toast === "function")
      window.toast(`${m.name}: in Local, as Hoard shows it from its manifest. In Hoard, its files would be copied in too.`);
  }

  // Why it isn't shown as its manifest says (problems), and a way to see it as Hoard adds it without one.
  function explain(asset, problems) {
    const said = tryBox.querySelector(".demo-try-said");
    const plain = el("button", { type: "button", className: "ghost", textContent: "See it as Hoard would, without one" });
    plain.addEventListener("click", async () => {
      const entry = triedProduct(null, asset, "");
      tryBox.close();
      if (entry) await showInLocal(entry);
    });
    said.replaceChildren(
      el("p", { textContent: "Hoard would add it as if it had no manifest, named from its folder or zip, without Hoard ready:" }),
      el("ul", {}, ...problems.map(p => el("li", { textContent: p }))),
      el("p", { className: "demo-try-row" }, ...(asset.name ? [plain] : []),
         el("a", { href: MAKER, target: "_top", textContent: "Fix it in the manifest maker" })));
  }

  // The window Add your own opens, in the demo.
  function openTry() {
    if (!tryBox) {
      const folder = el("input", { type: "file", hidden: true, multiple: true });
      folder.webkitdirectory = true;
      const file = el("input", { type: "file", hidden: true, accept: ".zip,.json,application/zip,application/json" });
      // a button of the window's, running run when clicked
      const button = (text, cls, run) => { const b = el("button", { type: "button", className: cls, textContent: text }); b.addEventListener("click", run); return b; };
      const drop = el("div", { className: "demo-try-drop", textContent: "Drop it here" });
      tryBox = el("dialog", { className: "demo-try" },
        el("h2", { textContent: "Try your product in Hoard" }),
        el("p", { textContent: "See your product as Hoard shows it, from what its asset-manifest.json says. Choose the folder " +
                               "or zip you sell, or its asset-manifest.json alone. It's read here, in your browser: nothing is " +
                               "sent anywhere, and it's gone when you leave the page." }),
        drop,
        el("p", { className: "demo-try-row" }, button("Choose a folder", "primary", () => folder.click()),
           button("Choose a zip or manifest", "ghost", () => file.click()),
           button("See the example product", "ghost", async () => {
             const ex = ((at("/api/assets") || {}).assets || []).find(a => a.store === "Local" && !a.tried);
             tryBox.close();
             if (ex) await showInLocal(ex);
           })),
        folder, file, el("div", { className: "demo-try-said", role: "status" }),
        el("p", { className: "demo-try-row demo-try-foot" },
           el("a", { href: MAKER, target: "_top", textContent: "Make a manifest with the maker" }),
           button("Close", "ghost", () => tryBox.close())));
      for (const input of [folder, file]) input.addEventListener("change", () => { if (input.files.length) tryChosen(input.files); input.value = ""; });
      tryBox.addEventListener("dragover", e => { e.preventDefault(); drop.classList.add("on"); });
      tryBox.addEventListener("dragleave", () => drop.classList.remove("on"));
      tryBox.addEventListener("drop", async e => {
        e.preventDefault();
        drop.classList.remove("on");
        const dropped = [...(e.dataTransfer.files || [])];   // (taken now: the browser empties the drop once this returns)
        const folderFiles = await droppedFiles(e.dataTransfer.items || []).catch(() => null);
        const files = folderFiles || dropped;
        if (files && files.length) tryChosen(files);
      });
      document.body.append(tryBox);
    }
    tryBox.querySelector(".demo-try-said").replaceChildren();
    tryBox.showModal();
  }

  // What the manifest maker handed over (its manifest, the names of the files beside it, and its picture), shown in
  // Local once the library's there.
  async function tryHanded() {
    const names = Array.isArray(handed.names) ? handed.names.filter(n => typeof n === "string").slice(0, 2000) : null;
    const asset = { name: String(handed.name || "").slice(0, 300), sizes: names && new Map(names.map(n => [n, 0])), read: async () => null };
    const { m, problems } = HoardManifest.readManifest(handed.text, names);
    if (problems.length) { openTry(); return explain(asset, problems); }
    const ok = typeof handed.picture === "string" && /^data:image\/(png|jpeg|webp);base64,/.test(handed.picture);
    const entry = triedProduct(m, asset, ok ? handed.picture : "");
    if (entry) await showInLocal(entry);
    if (typeof window.toast === "function") window.toast(`${m.name}: in Local, as Hoard shows it from your manifest.`);
  }
  if (handed) shown.then(() => setTimeout(tryHanded, 600));

  // Steps that ask you to try what only Hoard on your computer does (Look inside: the demo has no files): here they
  // don't wait for you to try it (their button is Next, not Skip), and their note says it works in Hoard.
  const TRY_IN_HOARD = new Set(["inside"]);
  // The tour (issue #463), offered as Hoard offers it the first time: each step that shows something only Hoard on
  // your computer does says so, here (as a part of its own after the app's words: ui/TourCard.svelte draws it).
  const ONLY_IN_HOARD = { sync: "In the demo, Sync doesn't read any store: the library is the demo's own.",
                          inside: "The demo has no files to look inside, so here Look inside says it needs Hoard. In Hoard, it opens your own downloads.",
                          "inside-win": "The demo has no files to look inside: in Hoard, this shows what's in your own package.",
                          local: "Here, Add your own shows a product of yours as Hoard would, from its asset-manifest.json, read in your browser. Adding your files needs Hoard on your computer.",
                          projects: "Here, Projects shows a made-up project, My Avatar, with two of the demo's products in it. Making, opening and changing projects needs Hoard on your computer.",
                          space: "In Hoard, Disk space shows what's on your own drives. Here it shows the demo's sample files." };
  // Each of those steps, with its note after the app's own words.
  function tourNotes() {
    if (typeof TOUR_STEPS === "undefined" || !Array.isArray(TOUR_STEPS)) return;
    for (const step of TOUR_STEPS) {
      if (TRY_IN_HOARD.has(step.id)) delete step.done;
      const said = ONLY_IN_HOARD[step.id];
      if (!said || typeof step.body !== "function" || step.body.demo) continue;
      const body = step.body;
      step.body = Object.assign(() => [...body(), { cls: "demo-tour", text: said }], { demo: true });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.head.append(el("style", { textContent: STYLE }));
    // The page keeps its own choices (the tour taken, a sort, a layout) only with a key to send them with; the demo's
    // requests are all answered here, so any will do (it was none, and those choices went nowhere: issue #463)
    if (typeof ACCESS === "object" && ACCESS && !ACCESS.key) ACCESS.key = "demo";
    tourNotes();
    // Add your own: try a product of yours, here (the app's own window needs Hoard on your computer)
    document.addEventListener("click", e => {
      if (!e.target.closest || !e.target.closest('[data-local-do="add"]')) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      openTry();
    }, true);
    if (state.signedIn) drawNote(); else drawSignIn();
  });
})();
