// Owned products and store management: a view over the app's cached data.
// The shell owns navigation, shared windows, requests and the product components.
function createLibraryView() {
// first, or it applies to nothing
const STORE_ORDER = ["booth", "gumroad", "jinxxy", "payhip", "itch"];
const shown = s => (DATA.enabled || {})[s] !== false;   // stores you don't use (Settings, or setup) are hidden
// The stores shown, in the page's order.
const usedStores = () => STORE_ORDER.filter(shown);
// A store Hoard no longer reaches (5.2.1: hoard/stores/policy.py), and why: its products stay, managed by hand. The
// server says which; Jinxxy, for before it has.
const retired = s => (DATA.retired || { jinxxy: true })[s] ? (DATA.retired || {})[s] || true : "";
// The stores you can import saved pages for, and the ones Hoard downloads from (Payhip is only read). The server
// says which; these are the same, for before it has. Neither is a store Hoard no longer reaches.
const importable = s => (DATA.importable || ["booth", "payhip", "itch"]).includes(s) && !retired(s);
// Whether Hoard downloads from a store.
const downloadable = s => (DATA.downloadable || ["booth", "gumroad", "itch"]).includes(s) && !retired(s);
let importStore = null, importing = null;
const state = { view: "library", q: "", store: "", set: "", tags: new Set(), creator: "", sort: "name", allTags: false, creatorFind: "", copies: null, disk: "", fresh: false, ptype: "" };
// Downloaded, or not yet (issue #17): "yes", "no", or "" for both
const DISK = { yes: "Downloaded", no: "Not downloaded yet" };
// Whether a product is downloaded.
const onDisk = a => a.on_disk != null;
let DATA = { items: [], stores: {}, labels: {}, job: {} }, byKey = new Map(), openKey = null, lastFocus = null, polling = null;

// A store's name.
const label = s => DATA.labels[s] || s;
// A tile's letters and colour, for a product with no picture.
const placeholder = a => `<span class="ph" style="--h:${hue(a.creator)}"><b>${esc(initials(a.name))}</b></span>`;
// A product's picture (or its letters).
const thumb = a => a.thumbnail ? `<img src="${keyed("/thumb/" + encodeURIComponent(a.key))}" alt="" loading="lazy" decoding="async">` : placeholder(a);
// How long ago a time was, in words ("5 min ago").

/* ---------- highlights and accessibility */

// Send a change to Hoard, as JSON, and return its answer. Throws with Hoard's reason when it says no.


// What a product is searched by, worked out again (read, or changed on the page: app.js's change).
function noted(a) {
  withStoreTags(a).hay = norm([a.name, a.creator, label(a.store), a.variants, ...a.tags, ...a.suggested, a.your_note].join(" "));
}
/* ---------- data */
async function refreshView(response) {
  DATA = featureData(response, "items");   // (what a part of Hoard turned off has is left out: issue #422)
  DATA.items.forEach(noted);
  byKey = new Map(DATA.items.map(a => [a.key, a]));
  if (APP.active !== "library") { if (!$("#stores").hidden) renderStores(); return; }   // (Stores opens over Downloads too)
  renderStores(); render(); showJob(DATA.job);
  if ((DATA.job && DATA.job.running) || (DATA.store_job || {}).running) startPolling();
  if (openKey && byKey.has(openKey)) showDetail(byKey.get(openKey), false);
  else if (openKey) forgetDetail();   // no longer shown (a hidden item, once locked): its details go too
  // copies on two stores whose pictures may be one picture saved twice: how they look decides (then read again)
  const wanted = DATA.items.filter(a => a.look_for && a.thumbnail).map(a => ({ look_for: a.look_for, src: keyed("/thumb/" + encodeURIComponent(a.key)) }));
  tourOffer();   // (once there's something in the library)
  showSpots();   // (what's new, after an update: issue #244)
  askCounts();   // (once: whether to share anonymous counts)
  if (wanted.length && await lookAtPictures(wanted)) load();
}

/* ---------- filtering */
function matches(a, skip) {
  if (inSets() && !state.set) return false;   // (every set's tile: no product's)
  if (!(inSets() ? setHas(a) : inView(a))) return false;   // a set's folder: all of it, archived or not
  if (state.copies && (a[state.copies.field] !== state.copies.key || (state.copies.store && a.store !== state.copies.store))) return false;
  if (skip !== "disk" && state.disk && (state.disk === "yes") !== onDisk(a)) return false;
  if (skip !== "fresh" && state.fresh && !a.new) return false;
  if (skip !== "store" && state.store && !inSets() && a.store !== state.store) return false;   // (Sets: every set's tile, or the one open)
  if (skip !== "creator" && state.creator && a.creator !== state.creator) return false;
  if (skip !== "ptype" && state.ptype && a.type !== state.ptype) return false;   // what it is (issue #223)
  if (!shown(a.store)) return false;
  for (const t of state.tags) if (!a.tags.includes(t) && !a.suggested.includes(t)) return false;
  if (state.q && !searchMatches(a, state.q)) return false;   // (words, and prefixes: creator:, tag:...)
  return true;
}
const SORTS = {
  name: (a, b) => coll.compare(a.name, b.name),
  creator: (a, b) => coll.compare(a.creator, b.creator) || coll.compare(a.name, b.name),
  store: (a, b) => STORE_ORDER.indexOf(a.store) - STORE_ORDER.indexOf(b.store) || coll.compare(a.name, b.name),
  // the newest first; items listed before Hoard kept the time they appeared go last (issue #18)
  added: (a, b) => (b.added || "").localeCompare(a.added || "") || coll.compare(a.name, b.name),
};
SORTS.season = seasonSort(SORTS.added);   // the season's first (issue #261: shared.js)
// Whether any search or filter is narrowing the library down.
const filtersActive = () => state.ptype || state.q || state.store || state.creator || state.tags.size || state.copies || state.disk || state.fresh;

/* ---------- rendering */
// issue #111: copies of the same product (bought more than once, in several versions, or on two stores, by the same
// picture, name and creator: hoard/library.py) show as one tile. Choosing it shows them all, as "Copies of". Not
// while selecting, so each can be chosen.
let STACK = true, stackSize = new Map(), stackStores = new Map();   // the first copy's key -> how many copies, and their stores
// The key a product's copies share, or null.
const stackKey = a => a.stack_key || null;
// Each stack's copies here: in this view, from stores you use, whatever the filters, as "Copies of" shows them (it
// clears the filters); in a set, those in it. One on another store's tab, or by the creator's other name, is still
// in its stack; one archived, removed or hidden isn't (issue #247).
function stacksHere(list) {
  const all = new Map();
  for (const a of inSets() ? list : DATA.items.filter(a => inView(a) && shown(a.store)))
    if (stackKey(a)) all.set(stackKey(a), [...(all.get(stackKey(a)) || []), a]);
  return all;
}
// The products with each one's copies shown as one tile (counting them), unless copies aren't stacked.
function stacked(list) {
  stackSize = new Map(); stackStores = new Map();
  if (!STACK || sel.on || state.copies) return list;
  const all = stacksHere(list), first = new Set(), out = [];
  for (const a of list) {
    const k = stackKey(a), copies = (k && all.get(k)) || [];
    if (copies.length > 1) {
      if (first.has(k)) continue;
      first.add(k); stackSize.set(a.key, copies.length); stackStores.set(a.key, new Set(copies.map(o => o.store)));
    }
    out.push(a);
  }
  return out;
}
// "Copies of": every copy, whatever the filters were: a stack's (stack_key), or the same product on any store ("others").
function showCopies(a, field = "match_key") {
  state.copies = { field, key: a[field], name: a.name, store: "" };
  setSearch(""); state.store = ""; state.creator = ""; state.disk = ""; state.fresh = false; state.tags.clear(); render();
}
// Draw the library as it is now: the tiles, filters, counts and status, and the address.
function render() {
  if (APP.active !== "library") return;
  if (state.view === "hidden" && !(DATA.privacy || {}).unlocked) state.view = "library";
  if (!inSets()) state.set = "";
  wishScope();
  const list = DATA.items.filter(a => matches(a)).sort(SORTS[state.sort]);
  renderViews(); renderStoreSeg(); renderGrid(stacked(list)); markSelected(); renderFacets(list); renderStatus(list); syncControls(); saveHash(); renderTagPanel();
  drawSets();
}
// The store tabs count what's in the view you're in (Library, Archive...), so they're drawn with everything else: drawn
// only as the library loaded, a load while you were in another view (a routine check finishing, say) left them
// counting that view (all 0 in Hidden) once you came back. ui/StoreTabs.svelte draws them (HoardUI.lists), again only
// when what they show changes (not on every keystroke).
function renderStoreSeg() {
  const counts = {};
  const here = DATA.items.filter(inView);
  for (const a of here) counts[a.store] = (counts[a.store] || 0) + 1;
  HoardUI.lists.show($("#storeSeg"), "storeTabs", { all: { on: !state.store, n: here.length.toLocaleString() },
    stores: usedStores().filter(s => counts[s] || DATA.stores[s]).map(s => ({ store: s, label: label(s), on: state.store === s, n: (counts[s] || 0).toLocaleString() })),
    sets: { on: inSets(), n: (DATA.sets || []).length.toLocaleString() } }, tr);
}
// The Stores panel: each store, whether you're signed in, its count, its buttons, and how its reads went (ui/StoreRows.svelte).
function renderStores() {
  const inUse = new Set(DATA.stores_busy || []);   // (the stores a running task uses: the rest can be read beside it)
  // (yours first; then any you haven't said you use, to add; then those Hoard no longer reaches)
  const yours = usedStores().filter(s => !retired(s)), others = STORE_ORDER.filter(s => !shown(s) && !retired(s));
  HoardUI.lists.show($("#storeRows"), "storeRows", [...yours, ...(others.length ? [null] : []), ...usedStores().filter(s => retired(s))].map(s => {
    if (!s) return { add: others.map(o => ({ store: o, label: label(o) })), first: !yours.length };
    const info = DATA.stores[s] || {};
    const busy = inUse.has(s);
    if (retired(s)) return retiredRow(s, info);   // (no sign-in, reading or downloading: why, and its products kept)
    // Sign in or Sign out, whichever applies (itch.io's sign-in is its API key); both, when a sign-in has ended and what it
    // read is still here
    const signedIn = s === "itch" ? !!DATA.itch_key : !!(DATA.signed_in || {})[s];
    const meta = (info.updated ? `${plural(info.count, "item", "items")}, ${info.source === "import" ? "imported" : "refreshed"} ${ago(info.updated)}` : "Not refreshed yet")
      + (downloadable(s) ? "" : ". Listed, not downloaded");
    return { store: s, label: label(s), meta, busy, itch: s === "itch", key: !!DATA.itch_key, signedIn, signOut: signedIn || (DATA.sign_out || []).includes(s), imported: info.source === "import",
      download: downloadable(s), import: importable(s), importing: !!importing,
      err: info.error ? { text: info.error, info: /^Signed out/.test(info.error) } : null,
      found: (info.found_shops || []).length ? tr(info.found_shops.length === 1 ? "Your library has products from {0} more Payhip shop on its own address."
                                                                               : "Your library has products from {0} more Payhip shops on their own addresses.", info.found_shops.length) : "",
      ...storeHealth(s) };
  }), tr);
  const running = !!((DATA.job || {}).running || (DATA.store_job || {}).running);   // (every store's, so they wait for whatever runs)
  $("#refreshAll").disabled = $("#quickRefresh").disabled = running || !yours.length;
  $("#downloadAll").hidden = !usedStores().some(downloadable);
  $("#importPages").disabled = $("#importFolder").disabled = !!importing;
  $("#signOutAll").disabled = running || !yours.length;
  $("#signinsPath").textContent = DATA.signins ? ` (${DATA.signins})` : "";
  // switch between the two messages; never replace them, since every refresh updates the parts inside
  const unprotected = (DATA.signins_note || "").startsWith("not saved");
  $("#signinsText").hidden = unprotected;
  $("#signinsMissing").hidden = !unprotected;
  if (DATA.signins_note && !unprotected) $("#signinsNote").textContent = DATA.signins_note;
  $("#warnDot").hidden = !Object.values(DATA.stores).some(s => s.error && !/^Signed out/.test(s.error));
  $("#menuDot").hidden = $("#warnDot").hidden;   // (Stores is in the Menu)
  showSpots();   // (what's new here, after an update: issue #244)
}
// A store Hoard no longer reaches, in Stores (5.2.1): why, how many of its products Hoard keeps, and its own site,
// which opens in your browser, to download from by hand. Nothing to sign in to, read or download here.
function retiredRow(s, info) {
  const kept = info.count ? tr(info.count === 1 ? "1 product kept from before." : "{0} products kept from before.", info.count) : "";
  return { retired: true, store: s, label: label(s), kept, site: safeUrl(RETIRED_SITES[s]) || "#",
    why: typeof retired(s) === "string" ? tr(retired(s)) : "" };
}
// A retired store's own site, to open in your browser (never by Hoard).
const RETIRED_SITES = { jinxxy: "https://jinxxy.com/my/inventory" };
// 5.2.2: a retired store's products from a backup you choose, put back in the library alone (5.2.1 removed Jinxxy's
// when Hoard started again), with pictures from your downloads: asked first, with how many the backup has.
async function bringBack(store) {
  const pick = Object.assign(document.createElement("input"), { type: "file", accept: ".json,application/json" });
  const file = await new Promise(ok => {
    pick.addEventListener("change", () => ok(pick.files[0]));
    pick.addEventListener("cancel", () => ok(null));
    pick.click();
  });
  if (!file) return;
  let content;
  try { content = await file.text(); } catch (err) { toast("That file couldn't be read."); return; }
  const check = await apiPost("/api/backup/check", { content, store });
  if (!check.ok) { toast(check.data.error || "That isn't a Hoard backup."); return; }
  const n = check.data.store_items || 0, when = check.data.made ? new Date(check.data.made).toLocaleString(document.documentElement.lang || undefined) : file.name;
  if (!n) { toast(tr("That backup has no {0} products.", label(store))); return; }
  if (!await ask(tr("Bring back {0}'s products from the backup made {1}? It has {2}.", label(store), when,
                    tr(n === 1 ? "1 product" : "{0} products", n.toLocaleString())) + "\n\n" +
                 tr("What's listed now stays as it is, and nothing else in the backup is used. Pictures come from what you downloaded."), "Bring back")) return;
  const r = await apiPost("/api/backup/bring-back", { content, store });
  if (!r.ok) { toast(r.data.error || "They couldn't be brought back."); return; }
  toast(tr("Brought back: {0}. Pictures from your downloads: {1}.", tr(r.data.items === 1 ? "1 product" : "{0} products", r.data.items.toLocaleString()), r.data.pictures.toLocaleString()));
  await load(true);
}
// What Stores says under a store's row about how its reads went (store health): only when one went wrong, with when
// it was last read successfully, counting the refresh the library itself records. Said every time, it disagreed with
// the row ("refreshed 34 minutes ago" beside "No successful read recorded yet.", for a read from before store health
// was kept, or an import), or said the same thing twice.
function storeReadNote(info, health) {
  const readings = Object.values((health || {}).operations || {});
  if (!readings.some(r => r.problem)) return "";
  const refreshed = info && info.source !== "import" ? info.updated || "" : "";
  const success = [...readings.map(r => r.last_success), refreshed].filter(Boolean).sort().pop();
  return success ? tr("Last read successfully: {0}", ago(success)) : tr("No successful read recorded yet.");
}
// How a store's reads went (store health), for its row: a note on when it was last read successfully, and each read
// that went wrong with what to do, from bounded server categories (and Report a problem: GitHub's fixed address only).
function storeHealth(store) {
  const operations = { library: tr("Library"), wishlists: tr("Wishlists"), list_files: tr("Files"),
    download_file: tr("Downloads"), check_updates: tr("Updates") };
  const problems = { signin: tr("Sign in again, then retry."), blocked: tr("The store blocked its automated browser."),
    network: tr("The store could not be reached."), layout: tr("The store page could not be read."),
    empty: tr("The store returned no items, so the previous library was kept."), partial: tr("Some products couldn't be read or downloaded."),
    closed: tr("Its window was closed before Hoard finished.") };
  const health = (DATA.store_health || {})[store] || {};
  return { health: storeReadNote(DATA.stores[store], health), problems: Object.entries(health.operations || {})
    .filter(([, info]) => info.problem && problems[info.problem]).map(([operation, info]) => {
      // The server creates a fixed GitHub URL containing only store/version/operation/failure.
      const address = new URL(info.report_url || "", location.href);
      return { text: (operations[operation] || "") + ": " + problems[info.problem],
               href: address.origin === "https://github.com" && address.pathname === "/Soloflighter1010/Hoard-Asset-Manager/issues/new" ? address.href : "" };
    }) };
}
// Gifts (issue #263) are wrapped until you first open one; the ones you've opened are remembered (Hoard's config: ui).
let giftsOpened = null;
// Is this a gift not opened yet?
const isWrapped = a => a.gift && !(giftsOpened ||= new Set(UI.unwrapped || [])).has(a.key);
// Open a gift: remembered, and its tile's paper lifts away.
function unwrap(a) {
  if (!isWrapped(a)) return;
  giftsOpened.add(a.key);
  uiSave({ unwrapped: [...giftsOpened] });
  const tile = document.querySelector(`.slot[data-key="${CSS.escape(a.key)}"]`);
  if (tile) { tile.classList.replace("wrapped", "unwrapping"); setTimeout(() => tile.classList.remove("unwrapping"), 800); }
}
// A product's tile: its picture, name, creator, store and marks (copies, downloaded, new).
// The Library's values for the shared product tile; productTile owns its DOM and accessibility.
const slotHTML = a => {
  const n = stackSize.get(a.key) || 0, wrapped = isWrapped(a), store = label(a.store);
  const [status, statusKind] = onDisk(a) ? (a.update ? ["Update", "upd"] : ["Downloaded", "ok"])
    : !downloadable(a.store) ? ["Listed", ""] : a.new ? ["New", "new"] : ["Not downloaded yet", ""];
  return productTile(a, { key: "key", id: a.key, current: a.key === openKey, store: a.store, storeName: store, tags: setTags(a),
    src: a.thumbnail ? keyed("/thumb/" + encodeURIComponent(a.key)) : "", count: n, wrapped, downloaded: onDisk(a),
    others: n > 1 ? [...a.also_in, ...(stackStores.get(a.key) || [])] : a.also_in,
    description: [tr("{0}, by {1}, from {2}", a.name, a.creator, store), n > 1 && tr("{0} copies: choose to see them all", n),
      a.also_in.length && tr("also on {0}", listed(a.also_in.map(label))), onDisk(a) && tr("downloaded"), a.new && tr("new"),
      wrapped && tr("a gift, not opened yet"), a.your_note && tr("has a note")],
    badges: [n > 1 && { kind: "count", text: `×${n}`, hidden: true }, a.new && { kind: "new", text: tr("New") },
      a.gift ? { text: tr("Gift") } : a.archived && { text: tr("Archived") }],
    status: tr(status), statusKind, added: shortDay(a.added),
  });
};
// What matches in your other stores when this store's tab has nothing that does: Show them, or "" for none.
function elsewhere() {
  if (!state.store || inSets()) return "";
  const n = DATA.items.filter(a => matches(a, "store")).length;
  return n ? tr(n === 1 ? "Show 1 from your other stores" : "Show {0} from your other stores", n.toLocaleString()) : "";
}
// Draw the tiles (or why there are none).
function renderGrid(list) {
  (cards = cards || lazyCards($("#grid"))).show(list, slotHTML);
  const empty = $("#empty");   // (why there are none: ui/GridEmpty.svelte)
  if (DATA.error) HoardUI.lists.show(empty, "empty", { kind: "error", title: "Can't reach your hoard", text: DATA.error });
  else if (!DATA.items.length) HoardUI.lists.show(empty, "empty", { kind: "library", boxes: heapBoxes(), heap: drawHeapIn, local: featureOn("local") });
  else if (!list.length) HoardUI.lists.show(empty, "empty", { kind: "nomatch", title: "Nothing in your hoard matches that", others: elsewhere() });
  empty.hidden = list.length > 0 || (inSets() && !DATA.error && DATA.items.length > 0);   // (Sets says what it has)
}
// The filters for the products shown: tags, downloaded or not, and creators.
function renderFacets(list) {
  renderTagFacets(list);

  const dn = { yes: 0, no: 0 };
  for (const a of DATA.items) if (matches(a, "disk")) dn[onDisk(a) ? "yes" : "no"]++;
  const fresh = DATA.items.filter(a => a.new && matches(a, "fresh")).length;
  HoardUI.lists.show($("#disk"), "chips", [...Object.entries(DISK).map(([k, l]) => ({ data: { "data-disk": k }, on: state.disk === k, label: l, n: dn[k] })),
    ...(fresh || state.fresh ? [{ data: { "data-fresh": "" }, on: !!state.fresh, label: "New", n: fresh }] : [])], tr);
  const wish = openWish(), cc = wish ? wishCreators(wish) : new Map();   // (a wishlist open: its products' creators)
  if (!wish) for (const a of DATA.items) if (matches(a, "creator")) cc.set(a.creator, (cc.get(a.creator) || 0) + 1);
  if (state.creator && !cc.has(state.creator)) cc.set(state.creator, 0);
  const f = norm(state.creatorFind);
  HoardUI.lists.show($("#creators"), "creators", [...cc].filter(([c]) => !f || norm(c).includes(f)).sort((x, y) => coll.compare(x[0], y[0]))
    .map(([c, n]) => ({ name: c, on: state.creator === c, n })), tr);
  const both = DATA.items.filter(a => a.also_in.length).length;
  const count = DATA.items.filter(a => inView(a) && shown(a.store)).length, from = Object.keys(DATA.stores).filter(s => DATA.stores[s].count).length;
  $("#totals").textContent = count   // (one thing, one store: not "1 things from 1 stores.")
    ? [tr(count === 1 ? (from === 1 ? "{0} thing from {1} store." : "{0} thing from {1} stores.")
                      : (from === 1 ? "{0} things from {1} store." : "{0} things from {1} stores."), count, from),
       both ? tr(both === 1 ? "{0} is owned on more than one store." : "{0} are owned on more than one store.", both) : ""]
      .filter(Boolean).join(" ")
    : "";
}
// The status line: what's searched and filtered (each to clear), and how many things are shown.
function renderStatus(list) {
  const pills = [];
  if (state.copies) pills.push(["copies", "", "Copies of", state.copies.name]);
  if (state.q) pills.push(["q", "", "Search", state.q]);
  if (state.store && !inSets()) pills.push(["store", "", "Store", label(state.store)]);   // (Sets says where you are)
  if (state.creator) pills.push(["creator", "", "Creator", state.creator]);
  if (state.disk) pills.push(["disk", "", "Show", DISK[state.disk]]);
  if (state.fresh) pills.push(["fresh", "", "Show", "New"]);
  for (const t of state.tags) pills.push(["tag", t, "Tag", t]);
  if (state.ptype) pills.push(["ptype", "", "Product type", tr(PRODUCT_TYPES[state.ptype] || state.ptype)]);
  const total = DATA.items.filter(a => inView(a) && shown(a.store)).length;   // this view: Library, Archive, ...
  markBar(inSets() ? "/#store=Sets" : "/");
  document.title = inSets() ? tr("Hoard: Sets") : "Hoard";
  $("#count").hidden = !total || (inSets() && !!state.set);   // (a set open has its own heading)
  // how many are shown (of how many), and what's searched and filtered, each a pill to clear it (ui/GridCount.svelte,
  // ui/StatusPills.svelte)
  HoardUI.lists.show($("#count"), "count", inSets() ? { text: setsCountText() } : filtersActive() ? { of: list.length, total }
    : { total, where: { archive: "in your archive", removed: "removed", hidden: "hidden" }[state.view] || "in your hoard" }, tr);
  HoardUI.lists.show($("#status"), "status", pills.map(([k, v, label, text]) => ({ k, v, label, text })), tr);
}
// Put the search box, tabs and sort as the state says, and the glow in the store's colour.
function syncControls() {
  if (!qTimer && $("#q").value !== state.q) $("#q").value = state.q;   // (never over what's typed and waiting)
  for (const b of $("#storeSeg").children) b.setAttribute("aria-checked", String(b.dataset.store === state.store));
  // the stores you're signed in to (read, and not signed out since), for Everything's glow
  setGlow(inSets() ? "" : state.store, usedStores().filter(s => { const i = DATA.stores[s] || {};
    return i.updated && !/^(Not signed in|Signed out)/.test(i.error || ""); }));
  $("#sort").value = state.sort;
}

/* ---------- refresh and sign-in */
function showJob(job) {
  const el = $("#job");
  el.hidden = !(job && job.running && job.message);
  el.textContent = job ? jobSaid(job) : "";
  taskCount(job && job.running ? 1 + (job.queue || []).length : 0);
}
const POLL_MISSES = 5;   // status reads in a row that can fail (Hoard busy or restarting, the computer waking) before it stops
// Follow a job while it runs, reading the library again when its counts change.
function startPolling() {
  if (polling) return;
  let lastCounts = JSON.stringify(DATA.stores), misses = 0;
  const follow = followStore(DATA);
  polling = setInterval(async () => {
    try {
      const r = await api("/api/status"); const s = await r.json();
      misses = 0;
      const j = follow(s);   // (the store being read, in whichever lane it is)
      DATA.job = s.job; DATA.store_job = s.store_job; DATA.stores_busy = s.stores_busy; showJob(j.running ? j : s.job);
      const counts = JSON.stringify(s.stores);
      if (counts !== lastCounts) { lastCounts = counts; await load(); }
      else renderStores();
      if (!j.running) {
        clearInterval(polling); polling = null; await load();
        const errs = Object.entries(DATA.stores).filter(([, v]) => v.error && !/^Signed out/.test(v.error)).map(([k]) => label(k));
        if (j.error) toast(j.error);
        else if (j.message && /^Signed out/.test(j.message)) toast(j.message);
        else toast(errs.length ? `Updated. ${errs.join(" and ")} need attention in Stores.` : "Hoard updated");
        if ((errs.length || j.error) && $("#setup").hidden) openStores(true);   // (never over setup: issue #373)
      }
    } catch (e) {   // one that fails is tried again next second; only after several in a row does it stop
      misses += 1;
      if (misses >= POLL_MISSES) { clearInterval(polling); polling = null; showJob(null); }
    }
  }, 1000);
}
// Start a sign-in, refresh or sign-out for some stores (all: every product, not only what's new).
async function runJob(url, stores, all = false, more = {}) {   // more: what else the job's asked (a quick refresh's quick)
  if (!navigator.onLine && !url.endsWith("logout")) {
    toast(url.endsWith("/login") ? "You're offline. Signing in needs a connection." : "You're offline. Refreshing needs a connection.");
    return;
  }
  try {
    const answer = await post(url, { ...more, stores, all });
    DATA.stores_busy = [...new Set([...(DATA.stores_busy || []), ...stores])];   // (theirs: the others' buttons still work)
    if (answer.queued) { toast("Queued. It'll start once what's running now is done. See Tasks."); startPolling(); return; }
    showJob({ running: true, message: url.endsWith("/login") ? "Opening a browser window" : url.endsWith("logout") ? "Signing out" : "Starting" });
    renderStores(); startPolling();
    if (url.endsWith("/login")) toast(`Sign in to ${label(stores[0])} in the window that opened, then close it.`);
  } catch (e) { toast(e.message); }
}
// Open the Stores panel or close it (open: which; else the other way).
function openStores(open) {
  const p = $("#stores"); const show = open ?? p.hidden;
  if (show) renderStores();   // (Hoard opened on Downloads: the Library's page, which draws the rows, hasn't been shown yet)
  p.hidden = !show; $("#storesBtn").setAttribute("aria-expanded", String(show));
}

/* ---------- detail */
// A Payhip purchase from a shop on its own address that isn't in your Payhip shops: Hoard opens no link of a shop you
// haven't added, so it has no Open on Payhip. Say why, and offer to add the shop (or, once added, to refresh).
function shopNote(a) {
  return a.payhip_shop ? { host: a.payhip_shop.replace(/^https:\/\//, ""), added: !!a.payhip_shop_added } : null;
}
// Add Payhip shops to the ones in your settings, read first: if they can't be, nothing is saved (it would replace them
// all). The response, or null.
async function addPayhipShops(add) {
  let current;
  try {
    const got = await api("/api/settings", { cache: "no-store" });
    if (!got.ok) throw new Error();
    current = (await got.json()).payhip_shops || [];
  } catch (e) { return null; }
  return apiPost("/api/settings", { payhip_shops: [...current, ...add] });
}
// Add a Payhip shop to read, once you say so.
async function addShop(shop) {
  const host = shop.replace(/^https:\/\//, "");
  if (!await ask(tr("Add {0} to your Payhip shops? Hoard will then open its products' links, and read your purchases there when you refresh Payhip. Only add a shop you bought from.", host), tr("Add it"))) return;
  const r = await addPayhipShops([shop]);
  toast(!r ? tr("Hoard didn't answer, so the shop wasn't added. Try again.")
    : r.ok ? tr("Added. Refresh Payhip to open its products from here.") : (r.data.error || tr("It wasn't added.")));
  if (r && r.ok) await load();
}
// Open a product's details: its picture, store, creator, tags, type, sets, files and buttons.
function showDetail(a, focus = true) {
  openKey = a.key;
  unwrap(a);   // (a gift, opened for the first time)
  markCurrent(`.slot[data-key="${CSS.escape(a.key)}"]`);
  const extra = [a.variants, a.gift && (a.gift_from ? tr("a gift from {0}", a.gift_from) : tr("gift")), a.archived && tr("archived on Gumroad")].filter(Boolean).join(", ");
  const store = label(a.store);
  // issue #108: one thing to do, in gold (download it, or see it in Downloads); the store's own pages, which open in
  // your browser, beside it and named for the store; archiving and the like under their own heading
  const dlPage = storeUrl(a.store, a.download_url), page = storeUrl(a.store, a.url);
  const main = onDisk(a) ? { kind: "disk", id: a.on_disk, update: !!a.update }
    : downloadable(a.store) ? { kind: "download" } : dlPage ? { kind: "page", href: dlPage } : { kind: "" };
  const links = [downloadable(a.store) && dlPage && { href: dlPage, text: `Open on ${store}` },
                 page && a.url !== a.download_url && { href: page, text: "Store page" }].filter(Boolean);
  const sections = {
    alsoIn: a.also_in.length ? a.also_in.map(label).join(" and ") : "",
    stack: stackNote(a), main, store, shop: shopNote(a), links,
    copy: { kind: onDisk(a) ? "disk" : downloadable(a.store) ? "download" : retired(a.store) ? "retired" : "listed", update: !!a.update },
    marks: markButtons(a), note: noteModel(a), tags: tagModel(a), sets: setsModel(a),
    files: a.files.length ? a.files.filter(f => storeUrl(a.store, f.url)).map(f => ({ name: f.name, href: storeUrl(a.store, f.url) })) : null,
  };
  saveHash();   // (first: the step left behind keeps the page's place as it was, for Back to return to, issue #329)
  renderProductDetail(a, { store: a.store, storeName: store, creatorUrl: storeUrl(a.store, a.creator_url), extra,
    copyUrl: a.public,   // (its public page: never the purchase's own link, which opens its files)
    src: a.thumbnail ? keyed("/thumb/" + encodeURIComponent(a.key)) : "",
    facts: [["Store", store], ["Files", a.files.length || "—"], ["Added", shortDay(a.added) || "—"], ["Tags", a.tags.length]],
  }, { part: "library", m: sections }, focus);
}
// Close the details, focusing the tile they were for.
function closeDetail() {
  if (!openKey) return;
  const back = document.querySelector(`.slot[data-key="${CSS.escape(openKey)}"]`) || lastFocus;
  keepTileInPlace(back && back.closest("#grid") ? back : null, () => {   // (its tile stays where it is on screen: #329)
    $("#detail").classList.remove("open"); document.body.classList.remove("panel-open"); $("#scrim").hidden = true;
  });
  openKey = null; markCurrent(null); glowBack(back); if (back) back.focus({ preventScroll: true });
  saveHash();
}
// Close the details and empty them, so nothing of the item stays in the page (it's only out of view once closed).
function forgetDetail() {
  closeDetail();
  HoardUI.detail.release($("#detail"));
}

/* ---------- URL state */
function saveHash() {
  const p = new URLSearchParams();
  if (state.q) p.set("q", state.q);
  if (state.store) p.set("store", state.store);
  if (state.set) p.set("set", state.set);
  if (state.creator) p.set("creator", state.creator);
  if (state.disk) p.set("downloaded", state.disk);
  if (state.fresh) p.set("new", "1");
  if (state.tags.size) p.set("tags", [...state.tags].join(","));
  if (state.sort !== "name") p.set("sort", state.sort);
  if (state.ptype) p.set("type", state.ptype);
  if (state.view !== "library") p.set("view", state.view);
  if (openKey) p.set("open", openKey);   // (a product's details: a place, for Back and Forward)
  setAddress(p);
}
// Read the search, filters and place from the address.
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  setSearch(p.get("q") || ""); state.store = p.get("store") || ""; state.creator = p.get("creator") || "";
  state.tags = new Set((p.get("tags") || "").split(",").filter(Boolean));
  state.disk = DISK[p.get("downloaded")] ? p.get("downloaded") : "";
  state.fresh = p.get("new") === "1";
  state.sort = sortFrom(p.get("sort"), SORTS);
  state.ptype = PRODUCT_TYPES[p.get("type")] ? p.get("type") : "";
  state.set = /^[0-9A-Za-z]{1,16}$/.test(p.get("set") || "") ? p.get("set") : "";
  if (state.set) state.store = "Sets";
  // (without one it's your library: the Library tab left you in Archive or Hidden, with everything you own out of sight)
  state.view = VIEWS[p.get("view")] ? p.get("view") : "library";
  // (an address for a part turned off in Settings, Features, as Back gives one: Everything instead, issue #422)
  if ((state.store === "Local" && !featureOn("local")) || (state.store === "Sets" && !featureOn("sets"))) { state.store = ""; state.set = ""; }
  if (p.get("open")) openKey = p.get("open").slice(0, 400);   // a product, from a set's folder in Downloads
}


/* ---------- events */
let qTimer;
// What's typed in the search box waits a moment (qTimer) before it's searched for, and a redraw meanwhile leaves the
// box as it is (it put the search before back: a clear, or what was being typed, was lost). A search set any other way
// (a link, Back, Escape, a filter's ×) is the search at once: what was typed and waiting is dropped.
function setSearch(q) { clearTimeout(qTimer); qTimer = null; state.q = q; }







   // (issue #300)
// Download what's new from some stores (choosing what, in the downloads dialog).
const downloadNew = stores => pickNew(stores, keys => keys ? startDownload(storesOf(keys), null, null, keys) : startDownload(stores));

// issue #106: download what's selected, from every store it's on, as one job
function downloadSelected(list) {
  const chosen = list.filter(a => downloadable(a.store));
  if (!chosen.length) { toast("Hoard can't download those. Payhip purchases are only listed, so download them from Payhip."); return; }
  const keys = [...new Set(chosen.map(a => a.tag_key))];
  startDownload(storesOf(keys), null, null, keys);
}


/* ---------- itch.io's API key: checked with itch.io and kept by Hoard (POST /api/itch-key), never shown again */
let itchDone = null;
// Ask for an itch.io API key (done runs once it's saved).
function openItchKey(done) {
  itchDone = done || null;
  $("#itchKey").value = ""; $("#itchNote").textContent = ""; $("#itchSave").disabled = false;
  $("#itchDialog").showModal(); $("#itchKey").focus();
}
// Check the itch.io key with itch.io, then keep it.
async function saveItchKey() {
  const key = $("#itchKey").value.trim();
  if (!key) { $("#itchNote").textContent = "Paste the key from itch.io first."; return; }
  $("#itchSave").disabled = true; $("#itchNote").textContent = "Checking the key with itch.io";
  const r = await apiPost("/api/itch-key", { key });
  $("#itchKey").value = "";
  if (!r.ok) { $("#itchSave").disabled = false; $("#itchNote").textContent = r.data.error || "That key wasn't saved."; return; }
  $("#itchDialog").close();
  toast(`Signed in to itch.io${r.data.user ? " as " + r.data.user : ""}. Reading your library.`);
  DATA.stores_busy = [...(DATA.stores_busy || []), "itch"];
  showJob({ running: true, message: "Reading itch.io" }); renderStores(); startPolling();
  if (itchDone) itchDone();
}





/* ---------- the Save for Hoard bookmark (Payhip): run on a shop's library page in your usual browser, it reads every
   page of that shop's library, as you, from that shop only, and saves them as one file to import, instead of saving
   each page by hand. It sends nothing anywhere: the file goes to your downloads. (No backticks or "${" in it: it's
   kept in a String.raw template.) */
const PAYHIP_SAVER = String.raw`(async () => {
  // Show a message on the shop's page.
  const say = m => { note.textContent = m; };
  const note = document.createElement("div");
  note.style.cssText = "position:fixed;z-index:2147483647;left:50%;top:16px;transform:translateX(-50%);max-width:90vw;" +
    "padding:10px 16px;border-radius:10px;background:#211C18;color:#F4EDE3;font:600 14px/1.4 system-ui,sans-serif;" +
    "box-shadow:0 8px 30px rgba(0,0,0,.45)";
  if (!/\/b-account(\/|$)/.test(location.pathname)) {
    alert("Save for Hoard: open your library on this shop first (the shop's address followed by /b-account), then choose this bookmark again.");
    return;
  }
  document.body.appendChild(note);
  const start = location.href.split(/[?#]/)[0].split("/b-account")[0] + "/b-account";
  // An element's text, its spaces collapsed.
  const text = e => ((e && e.textContent) || "").replace(/\s+/g, " ").trim();
  // Whether a link is to one of your products in the shop's library.
  const isProduct = h => /\/b-account\/(digital|products?|downloads?)\/[^/?#]+\/?$/i.test(h);
  const parts = [], seen = new Set(), products = new Set();
  let url = start, first = null;
  try {
    while (url && !seen.has(url) && seen.size < 200) {
      seen.add(url);
      say("Save for Hoard: reading page " + seen.size + " of your library on this shop...");
      const r = await fetch(url, { credentials: "include" });
      if (!r.ok) throw new Error("page " + seen.size + " answered " + r.status);
      const doc = new DOMParser().parseFromString(await r.text(), "text/html");
      for (const a of doc.querySelectorAll("a[href]")) {
        try { a.setAttribute("href", new URL(a.getAttribute("href"), url).href); } catch (e) { a.removeAttribute("href"); }
        if (isProduct(a.getAttribute("href") || "")) products.add(a.getAttribute("href").split(/[?#]/)[0].replace(/\/$/, ""));
      }
      for (const img of doc.querySelectorAll("img")) {
        const real = img.getAttribute("data-src") || img.getAttribute("data-lazy-src") || img.getAttribute("src");
        try { if (real) img.setAttribute("src", new URL(real, url).href); } catch (e) { img.removeAttribute("src"); }
        img.removeAttribute("srcset"); img.removeAttribute("loading");
      }
      const main = doc.querySelector("main, [role=main]") || doc.body;
      parts.push(main.innerHTML);
      if (!first) first = doc;
      const next = [...doc.querySelectorAll("a[rel=next], .pagination a, a.next")]   // (a last page's Next has no href)
        .find(x => x.getAttribute("href") && /next|\u203a|\u00bb/i.test(text(x) + " " + (x.getAttribute("rel") || "")));
      const here = url;
      url = null;
      if (next) {
        const n = new URL(next.getAttribute("href"), here);
        if (n.origin === location.origin && n.pathname.includes("/b-account")) url = n.href;
      }
    }
    for (const x of first.querySelectorAll("script, noscript, iframe, object, embed")) x.remove();
    (first.querySelector("main, [role=main]") || first.body).innerHTML = parts.join(" ");
    const html = "<!-- saved from url=(" + String(start.length).padStart(4, "0") + ")" + start + " -->\n<!DOCTYPE html>\n" +
      first.documentElement.outerHTML;
    const shop = start.replace(/^https?:\/\//, "").replace(/\/b-account$/, "").replace(/[\/:*?"<>|]+/g, " ").trim();
    const name = "Payhip library - " + shop + ".html";
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([html], { type: "text/html" }));
    link.download = name;
    document.body.appendChild(link);
    link.click();
    setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 10000);
    say("Save for Hoard: saved " + products.size + " products from " + seen.size + (seen.size === 1 ? " page" : " pages") +
        ' as "' + name + '". Import it in Hoard (Stores, Import pages).');
  } catch (e) {
    say("Save for Hoard couldn't read your library here: " + (e && e.message || e) + ". Try again, or save the page with Ctrl+S.");
  }
  setTimeout(() => note.remove(), 12000);
})()`;
// It runs in your usual browser, on a Payhip shop. A link can't be dragged out of Hoard's own window into another
// browser, so "get it from its page" opens the website's page for it there (site/save-for-hoard.html, the same
// bookmark: scripts/save_for_hoard.py), where it can; or it's copied from here.
const payhipSaverUrl = () => "javascript:void " + encodeURIComponent(PAYHIP_SAVER);


/* ---------- importing saved pages: any number at once, from the file picker, a folder, or dropped on the window.
   They go to Hoard a batch at a time, and each page gets its own result, so one bad page doesn't stop the rest. */
const PAGE_FILE = /\.(mhtml|mht|html|htm)$/i;
const IMPORT_BATCH = { pages: 10, bytes: 24 * 1024 * 1024 };   // per request, well inside what Hoard accepts
const MOST_PAGES = 2000;
// A count, with the word for one or many.
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const shopName = s => String(s).replace(/^https:\/\//, "");

// Import saved store pages (as many as MOST_PAGES), saying what was found in them.
async function importPages(files, store) {
  const all = files.filter(f => PAGE_FILE.test(f.name)), pages = all.slice(0, MOST_PAGES);
  if (!pages.length) {
    toast(files.length ? 'Those aren\'t saved pages. Save your library page as "Webpage, Single File" (.mhtml) and import that.'
                       : "There are no saved pages there.");
    return;
  }
  if (importing) { toast("Hoard is already importing pages. Wait for it to finish."); return; }
  importing = { stop: false };
  const done = { pages: 0, items: {}, totals: {}, problems: [], log: [], shops: new Map(), added: [] };
  if (all.length > pages.length) done.problems.push(`Only the first ${MOST_PAGES} pages were imported. Import the rest separately.`);
  renderStores();
  showImport(done, `Reading ${plural(pages.length, "page", "pages")}`);
  try {
    await sendPages(pages, store, [], done);
    if (done.shops.size && !importing.stop) {
      // Pages from Payhip shops that aren't in your list: a shop is only added when you say so, all of them at once
      const shops = [...done.shops.keys()], again = [...done.shops.values()].flat(), n = shops.length;
      done.shops = new Map();
      const head = again.length === 1
        ? (n === 1 ? tr("1 page is from a Payhip shop that isn't in your list:") : tr("1 page is from {0} Payhip shops that aren't in your list:", n))
        : (n === 1 ? tr("{0} pages are from a Payhip shop that isn't in your list:", again.length)
                   : tr("{0} pages are from {1} Payhip shops that aren't in your list:", again.length, n));
      const tail = n === 1 ? tr(again.length === 1 ? "Add it to your Payhip shops, and import that page?" : "Add it to your Payhip shops, and import those pages?")
                           : tr(again.length === 1 ? "Add them to your Payhip shops, and import that page?" : "Add them to your Payhip shops, and import those pages?");
      if (await ask(head + "\n\n" + shops.map(s => "   " + shopName(s)).join("\n") + "\n\n" + tail + " " + tr("Only add shops you bought from."),
          "Add and import")) {
        await sendPages(again, store, shops, done);
      } else {
        done.problems.push(tr("{0}: not imported, because it's from {1}, which isn't one of your Payhip shops.", listed(again.map(f => f.name)), listed(shops.map(shopName))));
      }
    }
  } finally {
    const stopped = importing.stop;
    importing = null;
    await load();
    finishImport(done, files.length - all.length, stopped);
  }
}
// Send the pages to Hoard a few at a time, adding up what was found, until they're all sent or it's stopped.
async function sendPages(files, store, trust, done) {
  let i = 0;
  while (i < files.length && !importing.stop) {
    const batch = [];
    let bytes = 0;
    while (i < files.length && batch.length < IMPORT_BATCH.pages && (!batch.length || bytes + files[i].size <= IMPORT_BATCH.bytes)) {
      bytes += files[i].size;
      batch.push(files[i++]);
    }
    showImport(done, `Reading ${batch.length === 1 ? batch[0].name : plural(batch.length, "page", "pages")} (${i} of ${files.length})`);
    let sent;
    try {
      sent = await Promise.all(batch.map(async f => ({ filename: f.name, content: await f.text() })));
    } catch (e) {
      batch.forEach(f => done.problems.push(`${f.name}: couldn't be opened.`));
      continue;
    }
    const r = await apiPost("/api/import", { store: store || "auto", files: sent, trust_shops: trust });
    if (!r.ok) {
      batch.forEach(f => done.problems.push(`${f.name}: ${r.data.error || "couldn't be imported."}`));
      if (r.status === 0 || r.status === 401 || r.status >= 500) break;   // Hoard stopped, doesn't know this page, or can't read pages now
      continue;
    }
    (r.data.results || []).forEach((res, k) => {
      if (res.count != null) {
        done.pages += 1;
        done.items[res.label] = (done.items[res.label] || 0) + res.count;
        done.log.push(`${res.filename}: ${plural(res.count, `${res.label} item`, `${res.label} items`)}`);
      } else if (res.confirm_shop) {
        if (!done.shops.has(res.confirm_shop)) done.shops.set(res.confirm_shop, []);
        done.shops.get(res.confirm_shop).push(batch[k]);
      } else {
        done.problems.push(`${res.filename}: ${tr(res.error)}`);
      }
    });
    for (const s of Object.values(r.data.totals || {})) done.totals[s.label] = s.total;
    done.added.push(...(r.data.added_shops || []));
  }
}
// Show the import panel's progress.
function showImport(done, message, finished = false, title = "Importing pages") {
  $("#impPanel").hidden = false;
  $("#impTitle").textContent = title;
  $("#impMessage").textContent = message;
  $("#impStop").hidden = finished;
  $("#impClose").hidden = !finished;
  $("#impProblems").hidden = !done.problems.length;
  HoardUI.lists.show($("#impProblems"), "items", { items: done.problems });
  $("#impLog").textContent = done.log.join("\n");
}
// Say what an import found: the products from each store, and anything that couldn't be read.
function finishImport(done, notPages, stopped) {
  if (notPages) done.problems.push(notPages === 1 ? tr("{0} file isn't a saved page (.mhtml or .html), so it was left alone.", notPages)
                                                  : tr("{0} files aren't saved pages (.mhtml or .html), so they were left alone.", notPages));
  const got = Object.entries(done.items), totals = Object.entries(done.totals);
  const said = [stopped && tr("Stopped."), got.length
    ? tr("Imported {0} from {1}.", listed(got.map(([l, n]) => tr(n === 1 ? "{0} {1} item" : "{0} {1} items", n, l))),
         tr(done.pages === 1 ? "{0} page" : "{0} pages", done.pages))
    : tr("Nothing was imported."),
    totals.length && tr("Your library now has {0}.", listed(totals.map(([l, n]) => tr("{0} from {1}", n, l)))),
    done.added.length && tr("Added {0} to your Payhip shops.", listed(done.added.map(shopName)))].filter(Boolean).join(" ");
  showImport(done, said, true,
             stopped ? "Import stopped" : done.problems.length ? (got.length ? "Imported, with problems" : "Nothing imported") : "Imported");
}






// The files dropped on the window, with everything in the folders dropped (at most most of them).
async function filesIn(entries, most = 5000) {
  // Files and folders dropped on the window, with everything inside the folders
  const out = [];
  // Add a dropped file, or everything in a dropped folder.
  const walk = async entry => {
    if (out.length >= most) return;
    if (entry.isFile) { out.push(await new Promise((ok, fail) => entry.file(ok, fail))); return; }
    if (!entry.isDirectory) return;
    const reader = entry.createReader();
    for (;;) {
      const some = await new Promise((ok, fail) => reader.readEntries(ok, fail));
      if (!some.length) return;
      for (const e of some) await walk(e);
    }
  };
  for (const e of entries) {
    try { await walk(e); } catch (x) { /* one that can't be read is left out */ }
  }
  return out;
}
let dragDepth = 0;





// Set the tiles' size.


   // kept with the other layout choices

// Show copies as one tile, or each on its own.
function applyStack(on) { STACK = on !== false; $("#stackCopies").setAttribute("aria-pressed", String(STACK)); }


// Add a value to a set, or take it out when it's there.
const toggle = (set, v) => set.has(v) ? set.delete(v) : set.add(v);











/* ---------- how the tag code below finds its way around this page */
   // (shared.js: a set made from a project shows in Sets)
const T = {
  slotKey: "key",
  id: a => a.key,
  art: a => thumb(a),   // its picture (through Hoard's own copy) or its initials
  letters: a => placeholder(a),   // its initials alone, for when its picture doesn't load (Mix and match)
  // the same, as the page's node (products.js), for a tile drawn in Svelte (Projects' tiles: ui/ProjectTiles.svelte)
  picture: a => productPicture(a, a.thumbnail ? keyed("/thumb/" + encodeURIComponent(a.key)) : ""),
  byId: id => byKey.get(id),
  open: () => (openKey ? byKey.get(openKey) : null),
  shown: () => DATA.items.filter(a => matches(a)),
  facets: () => renderFacets(DATA.items.filter(a => matches(a))),   // the filters drawn again, and nothing else
  reload: () => load(),
  closeDetail: () => closeDetail(),
  closeOtherPanels: () => {},   // windows stay open side by side
  render: () => render(),
  goTo: () => {   // Back or Forward (shared.js): the tab, set, filters and details the address names
    const want = new URLSearchParams(location.hash.slice(1)).get("open"), was = openKey;
    readHash();
    if (!want) { openKey = was; closeDetail(); }
    render();
    if (want && byKey.has(want) && (want !== was || !$("#detail").classList.contains("open"))) showDetail(byKey.get(want), false);
  },
  all: () => DATA.items,
  membersOf: key => {   // a stack's copies, all chosen together (as many as "Copies of" shows)
    const a = byKey.get(key), k = a && stackKey(a);
    return k && (stackSize.get(key) || 0) > 1 ? DATA.items.filter(x => stackKey(x) === k && inView(x) && shown(x.store)).map(x => x.key) : null;
  },
  download: keys => startDownload(storesOf(keys), null, null, keys),   // (the Sets tab)
  actions: () => ({   // what the selection bar and right-click offer here
    main: [{ label: "Download", primary: true, run: downloadSelected }],
    groups: [TAG_ACTIONS, SET_ACTIONS(), PROJECT_ACTIONS(), { name: "More", items: [...markActions(state.view), ...ADULT_ACTIONS(),
      ...(state.view === "removed" ? [{ label: "Delete for good", hint: "Out of Hoard's list entirely. Downloaded files stay.",
                                        danger: true, run: list => purgeItems(list) }] : []),
      { label: "Delete downloaded files", hint: DELETE_HINT, danger: true, run: list => deleteFiles(list) }] }],
  }),
};
// Do what a button in the tag manager says: keep a suggestion, hide it, rename a tag or delete one.

// The tag manager's buttons and fields.


/* ---------- settings and downloading, the same in both views. T (above) connects this to the page. */
/* ---------- library folders, in Settings (as on the Downloads page, hoard/libraries.py) */
/* ---------- issue #113: what the routine check found. It downloads nothing itself: you choose, from the same list
   Download new shows, or put it off (Not now) until the next check finds something. */



/* ---------- local support reports: everything stays on this computer until the user chooses to share the ZIP. */


/* ---------- Browse: the system's own folder (or file) picker, in Hoard's window (not in a web browser, where
   there's no way to ask for one; the path is typed there) */
/* ---------- updates: checked with GitHub when you ask (or daily, if you turned that on); installed by Hoard itself
   only in the app Hoard-Setup installed on Windows */


// Follow the download running, showing its progress, until it's done.

// Show a download's progress: what it's doing, each file's transfer, and what it found when it's done.


/* ---------- the download panels beside the details (issue #85): the page's styles place them by these */


/* ---------- the glow behind the page: the store you're looking at, in its colour, rising from the bottom of the
   window. For Everything, each store you use in turn, drifting slowly across. */
/* ---------- the panel (issue #84): Tags, Stores, Settings and Tasks each open in one panel over the page, one at a
   time; opening another takes its place. Escape, the × or a click on the page around it closes it. */

/* ---------- the sidebar: folds away to a strip, and each section in it (tags, suggestions, creators...) folds on its own.
   Both are remembered. */
/* ---------- Settings save as you change them: a box or list straight away, a folder or the Payhip shops when you
   leave the field. Only what changed is sent, so a setting a running job needs doesn't hold up the others. */
/* ---------- a file downloading: how much has come in, how fast, and how long is left */
/* ---------- Tasks: what's running, what's waiting its turn (issue #49), and what finished, with its progress */
/* ---------- Projects (shared.js): your Unity projects, the same list as ALCOM's and the Creator Companion's, with their
   packages and your library in them; and what Hoard for Unity reports about each (its products, and credits) */
const storeLabel = s => s === "Itch" ? "itch.io" : s;
/* ---------- What's new: Hoard's changelog, in the app. Betas are left out unless you tick them (ticked to begin
   with when you get beta updates). The changelog's HTML is made from CHANGELOG.md with everything escaped first. */

/* ---------- closing Hoard while it's working: stop it first, carry on in the background, or close at once */
/* ---------- the setup assistant: on first start, and from Settings (Set up Hoard) */
const SETUP = { asked: new Set(), step: 0,   // (asked: the stores whose sign-in it opened)
  st: null, timer: null, busy: false, watching: false, firstRun: false, picked: false,
  kono: "", installFailed: null };   // kono: a KonoAsset data folder to bring in once the stores are read (issue #305);
                                     // installFailed: the browser download's failure, {error, reason}, shown on its step
// Which stores the stores step ticks. The first time, only the ones you already have items from (all of them used to
// be ticked, so someone who'd never used Payhip was asked for Payhip shops); after that, the ones you chose.
function setupPicked(st, s) {
  if (SETUP.picked || !SETUP.firstRun) return !!st.stores[s].enabled;
  return !!((DATA.stores || {})[s] || {}).count;
}
// Whether any store is picked, as the setup assistant's stores step left it (all are, until then): Hoard works with only
// your own files too, and then there's no browser to install and nothing to sign in to.
const setupStores = () => !SETUP.st || STORE_ORDER.some(s => SETUP.st.stores[s].enabled && !SETUP.st.stores[s].retired);
// The setup assistant's steps (the stores', Payhip's, notifications and closing only when they apply).
const setupSteps = () => ["language", "access", "look", "welcome", "stores",
  ...(setupStores() ? ["browser", ...(SETUP.st && SETUP.st.stores.payhip.enabled ? ["payhip"] : []), "signin"] : []), "folder", "features",   // (#439)
  // (issue #288: Apprise, where it's installed, and Notifications on: #439's step can turn it off)
  ...(SETUP.st && (SETUP.st.apprise || {}).available && setupFeatureOn("notifications") ? ["notifications"] : []),
  ...(DATA.can_background ? ["closing"] : []), "done"];   // (Hoard's own window: in a browser, closing is the browser's)
// Whether a part of Hoard is on, as the setup assistant's features step has it so far (#439): what you chose there
// (not saved until you go on from it), else what Hoard has.
const setupFeatureOn = key => SETUP.features ? SETUP.features[key] !== false && (!featureNeeds(key) || setupFeatureOn(featureNeeds(key)))
                                             : featureOn(key);
// What the setup assistant needs to know (the stores, the browser, the folders...).
async function setupStatus() {
  const r = await api("/api/setup", { cache: "no-store" }), said = await r.json();
  if (!r.ok) throw new Error(said.error || `The library server answered ${r.status}.`);
  SETUP.st = said;
  return SETUP.st;
}
// Open the setup assistant at its first step.
async function openSetup() {
  try { await setupStatus(); } catch (e) { toast(e instanceof TypeError ? "Hoard isn't running. Open it again." : e.message); return; }
  closeSettings(); openStores(false); openTagPanel(false);
  SETUP.step = 0; SETUP.picked = false; SETUP.asked.clear(); SETUP.features = null; SETUP.installFailed = null;
  try {   // back after choosing a language (the page comes again in it): on to the next step
    const at = setupSteps().indexOf(sessionStorage.getItem("hoard-setup-step"));
    if (at > 0) SETUP.step = at;
    sessionStorage.removeItem("hoard-setup-step");
  } catch (e) { /* no storage: from the start */ }
  SETUP.firstRun = !SETUP.st.done;   // the first time, it's gone through to the end (issue #21); from Settings, it can be left
  $("#setup").hidden = false;
  renderSetup();
}
const SETUP_NUDGE_MS = 180000;   // (3 minutes)
// Issue #383: after 3 minutes with no key, click or pointer movement, Next shakes gently once, as a nudge that setup
// is waiting (with Reduce motion, Hoard's or the system's, a ring shows for a moment instead). Never while a step is
// busy (signing in, installing) or a pop-up is in front, and again only after another 3 quiet minutes.
function armSetupNudge() {
  clearTimeout(SETUP.nudge);
  if ($("#setup").hidden) return;
  SETUP.nudge = setTimeout(() => {
    const next = $("#setupNext");
    if (!next || $("#setup").hidden) return;
    if (!SETUP.busy && !SETUP.watching && document.visibilityState === "visible" && !document.querySelector("dialog[open]")) {
      const still = document.body.classList.contains("less-motion") || matchMedia("(prefers-reduced-motion: reduce)").matches;
      const kind = still ? "nudge-still" : "nudge";
      next.classList.remove("nudge", "nudge-still"); void next.offsetWidth;   // (so it plays again)
      next.classList.add(kind);
      setTimeout(() => next.classList.remove(kind), still ? 2000 : 900);
    }
    armSetupNudge();
  }, SETUP_NUDGE_MS);
}
// Close the setup assistant, following any sign-in it started.
function closeSetup() {
  $("#setup").hidden = true; clearTimeout(SETUP.timer); clearTimeout(SETUP.nudge);
  // A sign-in or browser install the assistant started keeps going once it's closed: the library page follows it
  // from here, so what it reads still shows up (in 2.8.4 nothing watched it any more, and the counts stayed 0).
  if (SETUP.watching) { SETUP.watching = false; startPolling(); }
}

// the first step, so someone who doesn't read English can set Hoard up in their own language. Each language is
// named in its own words; "Match my computer" says which one that is here.
const LANGUAGE_NAMES = { en: "English", ja: "日本語", ko: "한국어", "pt-BR": "Português (Brasil)" };
// What each of the setup assistant's steps shows (ui/SetupStep.svelte, by the step's name), from what Hoard has now
// (st: /api/setup); a step with none shows only its words.
const SETUP_MODELS = {
  // the first step: Match my computer says which language that is now (shown as only the name, beside the same name as
  // a choice of its own, it read as English twice, T-SETUP-4)
  language: () => ({ now: (DATA.display || {}).language || "system", here: LANGUAGE_NAMES[document.documentElement.lang] || "English" }),
  // easier to read and use, from the start: each choice shows at once, and is saved as it's made
  access: () => {
    const d = DATA.display || {};
    return { text_size: d.text_size, font: d.font || "standard", mode: d.mode || "system",
             colours: d.colours === "custom" ? "standard" : d.colours, spacing: !!d.spacing, card_outlines: !!d.card_outlines,
             reduce_motion: !!d.reduce_motion, pause_animations: !!d.pause_animations };
  },
  // how Hoard lays everything out (issue #159): shown as it's chosen, and saved at once
  look: () => ({ style: (DATA.display || {}).style, styles: styleList() }),
  // The browsers on this computer Hoard can sign in with (Edge, Chrome, Brave, Vivaldi, Opera...), and its own: one to
  // choose, saved at once (Settings can choose another by its program); whether it's ready, and why an install failed.
  browser: st => {
    const found = st.browser.found || [], names = { ...BROWSER_NAMES, ...(st.browser.names || {}) };
    return { browsers: found.length ? [...found, "chromium"].map(c => ({ value: c, label: names[c] })) : [],
             chosen: found.includes(st.browser.channel) ? st.browser.channel : "chromium", name: st.browser.name,
             ready: !!st.browser.ready, failed: SETUP.installFailed, canInstall: !!st.browser.can_install, note: st.browser.note || "" };
  },
  stores: st => ({ stores: STORE_ORDER.filter(s => !st.stores[s].retired).map(s => ({ store: s, label: st.stores[s].label, picked: setupPicked(st, s) })),
                   retired: STORE_ORDER.filter(s => st.stores[s].retired && st.stores[s].kept).map(s => ({ store: s, text: tr(st.stores[s].retired) })) }),
  payhip: st => ({ shops: st.payhip_shops.map(s => s.replace(/^https:\/\//, "")).join("\n") }),
  signin: st => ({ stores: STORE_ORDER.filter(s => st.stores[s].enabled && !st.stores[s].retired).map(s => {
    const on = !!st.stores[s].signed_in;
    return { store: s, label: st.stores[s].label, signedIn: on,
             button: s === "itch" ? (on ? "Change API key" : "Add API key") : on ? "Sign in again" : "Sign in" };
  }) }),
  folder: st => ({ root: st.root, canPick: canPick() }),
  // Issue #288: where Hoard can send its news, through Apprise; what's sent is ticked as chosen (or, the first time,
  // the routine check's finds and cheaper wishes)
  notifications: st => ({ services: appriseServices(), events: st.apprise.events.length ? st.apprise.events : ["new", "updates", "prices"] }),
  closing: st => ({ background: st.close_to_taskbar !== false }),
  done: () => ({ kono: !!SETUP.kono, canPick: canPick(), stores: setupStores(), local: setupFeatureOn("local") }),   // (issue #305: a KonoAsset library)
};

// Follow a sign-in or install the assistant started, drawing its step again as it goes, until onDone.
function pollSetup(onDone, show, follow = followStore(SETUP.st)) {   // (follow: which lane it's in)
  clearTimeout(SETUP.timer);
  SETUP.watching = true;
  SETUP.timer = setTimeout(async () => {
    let st;
    try { st = await setupStatus(); } catch (e) { return pollSetup(onDone, show, follow); }
    const job = st.job = follow(st);
    // show() fills in this step's progress, which isn't on the page once you've moved to another step: what it
    // throws mustn't end the watch, or what comes after (reading the library again) never happens
    if (job.running) { try { show(job); } catch (e) {} pollSetup(onDone, show, follow); }
    else { SETUP.watching = false; onDone(st); }
  }, 1000);
}
const SETUP_WIRES = {
  // the features step, in Svelte: what's chosen is kept until you go on (setupSave), as Next's steps follow it
  features: () => HoardUI.setup.features($("#setupFeatures"), {
    features: featureList(), on: SETUP.features || UI.features || {}, tr,
    change: next => { SETUP.features = next; HoardUI.setup.dots($("#setupSteps"), setupSteps().length, SETUP.step); } }),   // (a step more or less: Notifications)
  look: () => {
    viewListen("library", $("#setupBody .style-choices"), "change", async e => {
      const r = await apiPost("/api/settings", { display: { style: e.target.value } });
      if (!r.ok) { toast(r.data.error || "That wasn't saved."); return; }
      DATA.display = r.data.settings.display;
      applyDisplay(DATA.display);
    });
  },
  access: () => {
    // The display choices made in the assistant.
    const read = () => ({ text_size: Number($("#setupTextSize").value), font: $("#setupFont").value, mode: $("#setupMode").value,
                          colours: $("#setupColours").value, spacing: $("#setupSpacing").checked,
                          card_outlines: $("#setupCardOutlines").checked,
                          reduce_motion: $("#setupMotion").checked, pause_animations: $("#setupPause").checked });
    viewListen("library", $("#setupBody .access-pick"), "change", async () => {
      const display = read();
      if ((DATA.display || {}).colours === "custom" && display.colours === "standard") delete display.colours;   // your own stay
      const r = await apiPost("/api/settings", { display });
      if (!r.ok) { toast(r.data.error || "That wasn't saved."); return; }
      DATA.display = r.data.settings.display;
      applyDisplay(DATA.display);
      refitWindows();
    });
  },
  browser: () => {
    const pick = $("#setupBrowser");
    if (pick) viewListen("library", pick, "change", async () => {
      const r = await apiPost("/api/settings", { browser_channel: pick.value });
      if (!r.ok) { toast(r.data.error || "That setting wasn't saved."); return; }
      SETTINGS = r.data.settings;
      await setupStatus();
      renderSetup();
    });
    const b = $("#installBrowser");
    if (!b) return;
    viewListen("library", b, "click", async () => {
      const r = await apiPost("/api/setup/browser");
      if (!r.ok) { toast(r.data.error || "The browser didn't start installing."); return; }
      b.disabled = true;
      SETUP.installFailed = null;
      // A download that fails stays on the step, with Hoard's explanation and the installer's own words for it, until
      // it's tried again (T-SETUP-1: a toast behind the assistant was all there was, and the reason was only in the log).
      pollSetup(st => {
        const job = st.job || {};
        if (st.browser.ready) toast("Hoard's browser is installed.");
        else SETUP.installFailed = { error: job.error || job.message || "The browser didn't install.", reason: job.error ? job.reason || "" : "" };
        renderSetup();
      }, job => { const p = $("#installProgress"); if (p) p.textContent = job.message || ""; });
    });
  },
  signin: () => {
    for (const b of document.querySelectorAll("#setupBody [data-signin]")) {
      viewListen("library", b, "click", async () => {
        if (b.dataset.signin === "itch") { openItchKey(async () => { await setupStatus(); renderSetup(); }); return; }
        // (refresh: false: the store isn't read straight after, so setup isn't held up while it is; Finish reads every
        // store you signed in to, issue #373)
        const r = await apiPost("/api/login", { stores: [b.dataset.signin], refresh: false });
        if (!r.ok) { toast(r.data.error || "Signing in didn't start."); return; }
        SETUP.asked.add(b.dataset.signin);
        b.disabled = true;   // (only this store's: the others can be signed in to as well)
        const name = SETUP.st.stores[b.dataset.signin].label;
        $("#signinProgress").textContent = r.data.queued
          ? tr("{0}'s sign-in window opens once Hoard finishes what it's doing (see Tasks). You can carry on with setup in the meantime.", name)
          : tr("Opening {0}'s sign-in window...", name);
        $("#linkBox").hidden = false;
        pollSetup(st => { if (st.job && st.job.error) toast(st.job.error); renderSetup(); load(); },
                  job => { const p = $("#signinProgress"), l = $("#linkBox");
                           if (p) p.textContent = job.message || ""; if (l) l.hidden = job.task !== "login"; });
      });
    }
    viewListen("library", $("#openLink"), "click", async () => {
      const r = await apiPost("/api/signin-link", { url: $("#signinLink").value.trim() });
      toast(r.ok ? "Opening that link in Hoard's window." : (r.data.error || "That link didn't open."));
      if (r.ok) $("#signinLink").value = "";
    });
  },
  notifications: st => {
    const pick = $("#setupNotifyService"), fields = $("#setupNotifyFields"), note = $("#setupNotifyNote");
    // The addresses kept, each with its own Send a test.
    const list = () => HoardUI.fields.show($("#setupNotifyList"), "apprise",   // (ui/AppriseList.svelte)
      { rows: st.apprise.addresses.map(x => ({ id: x.id, service: tr(x.service), label: x.label || "" })), setup: true }, tr);
    // The chosen service's fields.
    const fill = () => { HoardUI.fields.show(fields, "appriseFields", appriseFields(pick.value), tr); note.textContent = ""; };
    viewListen("library", pick, "change", fill);
    fill(); list();
    viewListen("library", $("#setupNotifyAdd"), "click", async () => {
      const made = appriseBuilt(pick.value, fields);
      if (!made) { note.textContent = tr("Fill in the fields with what the service gives you. That isn't an address yet."); return; }
      const r = await apiPost("/api/apprise", { action: "add", urls: made });
      if (!r.ok) { note.textContent = r.data.error || tr("That can't be done."); return; }
      st.apprise.addresses = r.data.addresses;
      fill(); list();
      note.textContent = tr("Added. Send it a test to check it.");
    });
    viewListen("library", $("#setupNotifyList"), "click", async e => {
      const b = e.target.closest("[data-setup-test]");
      if (!b) return;
      b.disabled = true;
      note.textContent = tr("Sending a test...");
      const r = await apiPost("/api/apprise/test", { id: b.dataset.setupTest });
      b.disabled = false;
      note.textContent = r.ok && r.data.ok ? tr("Sent. Check that it arrived.") : (r.data.error || tr("That can't be done."));
    });
  },
  folder: st => {
    viewListen("library", $("#setupRootDefault"), "click", () => { $("#setupRoot").value = st.default_root; });
    viewListen("library", $("#setupRootBrowse"), "click", () => browseInto($("#setupRoot")));
  },
  done: () => {   // issue #305: a KonoAsset library, brought in after the stores are read (a task after theirs)
    syncBrowse();
    if (SETUP.kono) { $("#setupKono").value = SETUP.kono; $("#setupKonoResult").textContent = tr("It's brought in after Hoard reads your stores."); }
    viewListen("library", $("#setupKonoBrowse"), "click", async () => { if (await browseInto($("#setupKono"))) $("#setupKonoCheck").click(); });
    viewListen("library", $("#setupKono"), "input", () => { SETUP.kono = ""; $("#setupKonoResult").textContent = ""; });
    viewListen("library", $("#setupKonoCheck"), "click", async () => {
      const path = $("#setupKono").value.trim(), r = await apiPost("/api/konoasset/preview", { path });
      SETUP.kono = r.ok ? path : "";
      SETUP.konoLocal = r.ok && r.data.local > 0;   // (it makes Local products: Local needs to be on, issue #422)
      $("#setupKonoResult").textContent = r.ok
        ? tr("{0} in KonoAsset. They're brought in after Hoard reads your stores.", tr(r.data.total === 1 ? "1 product" : "{0} products", r.data.total))
        : (r.data.error || tr("That folder couldn't be read."));
    });
  },
};
// Draw the setup assistant's step.
function renderSetup() {
  const list = setupSteps(), name = list[Math.min(SETUP.step, list.length - 1)];
  HoardUI.setup.dots($("#setupSteps"), list.length, SETUP.step);
  HoardUI.setup.step($("#setupBody"), name, (SETUP_MODELS[name] || (() => ({})))(SETUP.st), tr);   // (ui/SetupStep.svelte)
  $("#setupBack").hidden = SETUP.step === 0;
  $("#setupSkip").hidden = name === "done" || SETUP.firstRun;
  $("#setupNext").textContent = name === "welcome" ? "Start" : name === "done" ? "Finish" : "Next";
  (SETUP_WIRES[name] || (() => {}))(SETUP.st);
  $("#setupNext").focus({ preventScroll: true });
  $("#setup .setup-card").scrollTop = 0;   // (each step from its start: Next, at the end of a long one, left the next one part way down)
  armSetupNudge();
}
async function setupSave(name) {   // what leaving a step saves; false keeps you on the step
  let body = null;
  if (name === "language") {
    const chosen = ($('#setupBody input[name="setupLang"]:checked') || {}).value || "system";
    if (chosen === ((DATA.display || {}).language || "system")) return true;
    const r = await apiPost("/api/settings", { display: { language: chosen } });
    if (!r.ok) { toast(r.data.error || "That wasn't saved."); return false; }
    // the page comes again in the language chosen, and the assistant with it, one step on
    try { sessionStorage.setItem("hoard-setup-step", "access"); } catch (e) { /* it starts at the language again */ }
    history.replaceState(null, "", location.pathname + "#setup");
    location.reload();
    return false;
  }
  if (name === "features") {   // (issue #439: as Settings' Features saves them, each part turned on or off)
    if (!SETUP.features) return true;
    const next = Object.fromEntries(featureList().map(f => [f.key, SETUP.features[f.key] !== false]));
    if (featureList().every(f => ((UI.features || {})[f.key] !== false) === next[f.key])) return true;
    uiSave({ features: next });
    uiFlush();   // (saved now: what comes next, the steps after and the first read, has them)
    applyFeatures();
    load(false, true);
    return true;
  }
  if (name === "stores") {
    body = { stores: {} };
    for (const c of document.querySelectorAll("#setupBody [data-pick]")) body.stores[c.dataset.pick] = { enabled: c.checked };
    SETUP.picked = true;
  } else if (name === "payhip") {
    body = { payhip_shops: $("#setupShops").value.split("\n").map(x => x.trim()).filter(Boolean) };
  } else if (name === "folder") {
    const root = $("#setupRoot").value.trim();
    body = { root: root === SETUP.st.default_root ? "" : root };
  } else if (name === "closing") {
    body = { close_to_taskbar: !!$('#setupBody input[name="setupClose"][value="background"]').checked };
  } else if (name === "notifications") {   // what's sent, once there's somewhere to send it (skipped: nothing changes)
    if (!SETUP.st.apprise.addresses.length) return true;
    const chosen = new Set([...document.querySelectorAll("#setupBody [data-setup-event]")].filter(c => c.checked).map(c => c.dataset.setupEvent));
    // (the ones it doesn't show, routine and other, stay as Settings has them)
    const kept = SETUP.st.apprise.events.filter(e => e === "routine" || e === "other");
    body = { apprise_events: [...new Set([...kept, ...chosen])] };
  }
  if (!body) return true;
  const r = await apiPost("/api/settings", body);
  if (!r.ok) { toast(r.data.error || "That wasn't saved."); return false; }
  await setupStatus();
  return true;
}
// The first time through, a step that isn't done yet asks before going on without it, and says what won't work until
// it is and where to do it later, so nobody ends up in an empty Hoard without knowing why (issue #21), and nobody whose
// browser won't install, or who hasn't bought from any of the stores yet, is kept out of Hoard.
function setupNotDone(name) {
  const st = SETUP.st;
  if (name === "browser" && !st.browser.ready && st.browser.can_install)
    return { ask: "Hoard's browser isn't installed, so Hoard can't sign in to or read your stores until it is. To install it later, open Settings and choose Set up Hoard again. Go on anyway?" };
  if (name === "stores" && ![...document.querySelectorAll("#setupBody [data-pick]")].some(c => c.checked))
    return { ask: "Go on without a store? Hoard then keeps only your own files, and reads no purchases. To add a store later, choose Stores in the Menu." };
  if (name === "payhip" && !$("#setupShops").value.trim())
    return { ask: "You haven't added a Payhip shop, so Hoard won't find your Payhip purchases until you do (in Settings, or by importing a shop's page). Go on anyway?" };
  if (name === "signin" && !STORE_ORDER.some(s => st.stores[s].enabled && st.stores[s].signed_in))
    return { ask: "You haven't signed in to any store yet, so Hoard can't read your library until you do. Go on anyway?" };
  return null;
}
// The setup assistant's buttons: Next, Back and Skip.
function wireSetup() {
  viewListen("library", $("#setupNext"), "click", async () => {
    if (SETUP.busy) return;
    SETUP.busy = true;
    try {
      const list = setupSteps(), name = list[SETUP.step];
      const missing = SETUP.firstRun && setupNotDone(name);
      if (missing && missing.ask && !await ask(missing.ask, "Go on anyway")) return;
      if (!(await setupSave(name))) return;
      if (name === "done") {
        await apiPost("/api/setup/done", { done: true });
        closeSetup();
        await load();
        // (only those you've signed in to, or whose sign-in may still be open: one read without has nothing to give)
        const on = STORE_ORDER.filter(s => SETUP.st.stores[s].enabled && !SETUP.st.stores[s].retired
                                           && (SETUP.st.stores[s].signed_in || SETUP.asked.has(s)));
        if (on.length) await runJob("/api/refresh", on, true);
        if (SETUP.kono && SETUP.konoLocal && !await featureNeeded("local")) SETUP.kono = "";   // (Local off: not brought in)
        if (SETUP.kono) {   // (queued after reading the stores, so what's in your library is matched)
          const r = await apiPost("/api/konoasset/bring-in", { path: SETUP.kono, confirm: true });
          if (!r.ok) toast(r.data.error || "Bringing in from KonoAsset didn't start.");
          SETUP.kono = "";
        }
        if (!setupStores() && featureOn("local")) navigateApp("/downloads#store=Local");   // (only your own files: where they're added)
        return;
      }
      SETUP.step += 1;
      renderSetup();
    } finally { SETUP.busy = false; }
  });
  viewListen("library", $("#setupBack"), "click", () => { SETUP.step = Math.max(0, SETUP.step - 1); renderSetup(); });
  for (const kind of ["keydown", "pointerdown", "pointermove", "wheel"])   // (issue #383: what counts as input)
    viewListen("library", $("#setup"), kind, armSetupNudge, { passive: true });
  viewListen("library", document, "keydown", e => { if (e.key === "Escape" && !$("#setup").hidden && !SETUP.firstRun && !document.querySelector("dialog[open]")) closeSetup(); });
  viewListen("library", $("#setupSkip"), "click", async () => {
    await apiPost("/api/setup/done", { done: true });
    closeSetup();
    toast("Setup skipped. Run it any time from Settings.");
  });
}

/* ---------- issue #217: why copies are shown together, and "Not a copy" for one that isn't */
const STACK_WHY = { picture: "the same picture", name: "the same name and creator", look: "the same name, and pictures that look alike",
                    alike: "names alike, by the same creator" };
// Why a product is shown with its copies (or isn't), with a button to change it: {apart}, {why}, or null.
function stackNote(a) {
  if (a.apart) return { apart: true };
  if (!a.stack_key || !(a.stack_why || []).length) return null;
  // (only when its tile stands for them: a copy archived, say, is on its own here, issue #247)
  if (!state.copies && ((stacksHere(DATA.items.filter(o => matches(o))).get(a.stack_key) || []).length < 2)) return null;
  return { why: listed(a.stack_why.map(w => tr(STACK_WHY[w]))) };
}

/* ---------- archive, hide and remove; the hidden library and its PIN */
const VIEWS = { library: "Library", archive: "Archive", removed: "Removed", hidden: "Hidden" };
// Each view's icon (ui/Icon.svelte, issue #448): a box for the library, an archive box, a bin, and an eye with a line
// through it (a lock is how Hidden says it's locked).
const VIEW_ICONS = { library: "package", archive: "archive", removed: "trash", hidden: "eye-off" };
// Whether a product belongs in the view shown (Library, Archive, Hidden or Removed).
const inView = a => state.view === "library" ? !a.mark : state.view === "archive" ? a.mark === "archived" : a.mark === state.view;
// The view a product is in.
const viewOf = a => !a.mark ? "library" : a.mark === "archived" ? "archive" : a.mark;
// The views to choose from, with their counts (Hidden only once there's a PIN, Removed only when it has some).
function renderViews() {
  const p = DATA.privacy || {}, count = {};
  for (const a of DATA.items) if (shown(a.store)) (count[viewOf(a)] ||= new Set()).add(a.key);   // as the grid counts
  // How many products a view has.
  const n = v => (count[v] || new Set()).size;
  HoardUI.views.show($("#views"), Object.keys(VIEWS).filter(v => v === "library" || v === "archive" || state.view === v
      || (v === "removed" && n(v)) || (v === "hidden" && p.pin_set)).map(v =>
    ({ key: v, label: viewName(VIEWS[v]), icon: VIEW_ICONS[v], count: n(v), checked: state.view === v, locked: v === "hidden" && !p.unlocked })));
  const bar = $("#viewBar");   // (the view's note, ui/ViewBar.svelte: Hidden's with Bring in all 18+ products, issue #450)
  bar.hidden = state.view === "library";
  HoardUI.lists.show(bar, "viewBar", ["archive", "removed"].includes(state.view) ? { kind: state.view }
    : state.view === "hidden" ? { kind: "hidden", phrase: !!(DATA.privacy || {}).recovery_set, adult: !!adultToHide().length } : null, tr);
  if (selecting()) markSelected();   // (the selection's actions follow the view)
}
// A product's buttons to archive, hide or remove it, or undo that.
function markButtons(a) {
  // One of those buttons.
  const b = (kind, on, text) => ({ act: "mark", kind, on: String(on), text });
  const del = onDisk(a) ? [{ act: "delete-files", text: "Delete downloaded files" }] : [];
  if (a.mark === "removed") return [b("removed", false, "Restore"), { act: "purge", text: "Delete for good" }, ...del];
  if (a.mark === "hidden") return [b("hidden", false, "Unhide"), b("removed", true, "Remove from library"), ...del];
  return [a.mark === "archived" ? b("unarchived", true, "Unarchive") : b("archived", true, "Archive"),
    b("hidden", true, "Hide"), b("removed", true, "Remove from library"), ...del];
}
function markActions(v) {   // Archive, Hide and Remove, or their undoing, for the view you're in
  // One of those actions, for the selection, with what it does (beta testers took Remove for Delete: issue notes)
  const m = (kind, on, label) => ({ label, hint: MARK_HINTS[`${kind} ${on}`], run: list => markItems(list, kind, on) });
  if (v === "removed") return [m("removed", false, "Restore")];
  if (v === "hidden") return [m("hidden", false, "Unhide"), m("removed", true, "Remove from library")];
  return [v === "archive" ? m("unarchived", true, "Unarchive") : m("archived", true, "Archive"), m("hidden", true, "Hide"), m("removed", true, "Remove from library")];
}
const MARK_HINTS = {   // what each of those does, under its name in the menu
  "archived true": "Still yours, out of the way: in Archive.",
  "unarchived true": "Back in your library.",
  "hidden true": "Out of sight everywhere, behind your PIN, in Hidden.",
  "hidden false": "Back in your library.",
  "removed true": "Out of your library, even after a refresh. Nothing is deleted: restore it from Removed.",
  "removed false": "Back in your library.",
};
const MARK_DONE = {   // [one, many]
  "archived true": ["Archived 1 product. You'll find it in Archive.", "Archived {0} products. You'll find them in Archive."],
  "unarchived true": ["Moved 1 product back to your library.", "Moved {0} products back to your library."],
  "removed true": ["Removed 1 product. You can restore it from Removed if you change your mind.", "Removed {0} products. You can restore them from Removed if you change your mind."],
  "removed false": ["Restored 1 product.", "Restored {0} products."],
  "hidden true": ["Hid 1 product. You'll find it in Hidden, behind your PIN.", "Hid {0} products. You'll find them in Hidden, behind your PIN."],
  "hidden false": ["1 product is no longer hidden.", "{0} products are no longer hidden."],
  "apart true": ["Shown on its own now, not stacked with other products.", "{0} products are shown on their own now."],
  "apart false": ["It's stacked with its copies again.", "{0} products are stacked with their copies again."],
};
// Archive, hide or remove products, or undo that (a PIN is set first, the first time anything is hidden).
async function markItems(list, kind, on) {
  const keys = [...new Set(list.filter(Boolean).map(a => a.tag_key))];
  if (!keys.length) { toast("Select some products first."); return; }
  if (kind === "removed" && on && !await askRemove(keys.length)) return;
  if (kind === "hidden" && on && !(DATA.privacy || {}).pin_set && !(await pinDialog("set"))) return;
  if (kind === "apart") state.copies = null;   // (its stack is changing: back to the library, where the change shows)
  const chosen = [...sel.ids];
  sel.ids.clear(); T.closeDetail();
  const r = await changeMarks(keys, kind, on);
  if (!r.ok) { for (const id of chosen) sel.ids.add(id); markSelected(); return; }   // (still chosen, to try again)
  if (kind === "apart") await load();
  toast(tr(MARK_DONE[`${kind} ${on}`][keys.length === 1 ? 0 : 1], keys.length));
  // issue #81: removing something you downloaded offers to delete its files too, so Downloads doesn't keep it
  if (kind === "removed" && on) {
    const downloaded = list.filter(a => a && onDisk(a));
    if (downloaded.length) await deleteFiles(downloaded, true);
  }
}
// Remove: what it does, asked first (beta testers took it for deleting what they'd bought, and were upset).
function askRemove(n) {
  const one = n === 1;
  return ask(tr(one ? "Remove this product from your library?" : "Remove {0} products from your library?", n) + "\n\n" +
             tr(one ? "It stays out of your library, even after a refresh, and isn't downloaded. Nothing is deleted from your store or your disk: restore it from Removed whenever you like."
                : "They stay out of your library, even after a refresh, and aren't downloaded. Nothing is deleted from your store or your disk: restore them from Removed whenever you like."),
             "Remove from library", false, "Don't remove");
}
// Delete products' downloaded files, once you say so.
async function deleteFiles(list, justRemoved = false) {
  const keys = [...new Set(list.filter(a => a && onDisk(a)).map(a => a.tag_key))];
  if (!keys.length) { toast("None of those are downloaded."); return; }
  const kept = list.some(a => a && onDisk(a) && a.mark !== "removed");   // still in your library: downloadable again
  const one = keys.length === 1;
  const head = one ? tr(justRemoved ? "It's downloaded. Delete its downloaded files too?" : "This product is downloaded. Delete its downloaded files?")
                   : tr(justRemoved ? "{0} of them are downloaded. Delete their downloaded files too?" : "{0} of them are downloaded. Delete their downloaded files?", keys.length);
  const body = [tr("Only the files Hoard downloaded are deleted. Anything of your own in the same folder stays."), tr("This can't be undone."),
                justRemoved ? tr("If you keep them, they stay under Removed in Downloads.")
                : kept ? tr(one ? "It stays in your library, so you can download it again." : "They stay in your library, so you can download them again.") : ""];
  if (!await ask(head + "\n\n" + body.filter(Boolean).join(" "), "Delete files", true, "Keep the files")) return;
  sel.ids.clear(); T.closeDetail();
  const r = await changeDeleted(list.filter(a => a && onDisk(a)));
  if (!r.ok) return;
  if (r.data.job) return afterQueuedJob(r, "delete-files", load);
  toast([tr(r.data.files === 1 ? "Deleted {0} file ({1})." : "Deleted {0} files ({1}).", r.data.files, sizeText(r.data.bytes)),
         r.data.kept.length && tr(r.data.kept.length === 1 ? "A folder still has other files, so it was kept." : "{0} folders still have other files, so they were kept.",
                                  r.data.kept.length)].filter(Boolean).join(" "));
}
// Delete products from Hoard for good, once you say so.
async function purgeItems(list) {
  const keys = [...new Set(list.filter(Boolean).map(a => a.tag_key))];
  if (!keys.length) return;
  if (!await ask(tr(keys.length === 1 ? "Delete this product from Hoard for good?" : "Delete {0} products from Hoard for good?", keys.length) + " " +
                 tr(keys.length === 1 ? "It stays out of your library even if a store lists it again. Downloaded files stay on disk."
                    : "They stay out of your library even if a store lists them again. Downloaded files stay on disk."), "Delete for good", true)) return;
  sel.ids.clear(); T.closeDetail();
  const want = new Set(keys);
  const r = await change("/api/purge", { keys }, put => put(DATA, { items: DATA.items.filter(a => !want.has(a.tag_key)) }));
  if (!r.ok) return;
  toast(tr(r.data.deleted === 1 ? "Deleted {0} product from Hoard's library." : "Deleted {0} products from Hoard's library.", r.data.deleted));
}
// Show a view (Hidden only once it's unlocked with the PIN).
async function showView(v) {
  if (v === "hidden" && !(DATA.privacy || {}).unlocked) {
    if (!(await pinDialog("unlock"))) return;
    await load();
  }
  state.view = v; sel.ids.clear(); T.closeDetail(); render();
}

/* the PIN dialog: choose a PIN, unlock, or change it */
const PIN = { mode: null, resolve: null };
const PIN_TEXT = {
  set: ["Choose a PIN", "Hidden items stay out of view until you enter this PIN. It's a privacy screen for Hoard, not encryption: anyone who can open your files can still find them."],
  unlock: ["Unlock hidden items", "Enter your PIN to show hidden items in this browser for a while."],
  change: ["Change your PIN", "Enter your current PIN, then the new one twice."],
  recover: ["Reset your PIN", "Enter your 6 recovery words, then choose a new PIN. Your hidden products stay hidden."],
  phrase: ["Your recovery phrase", "Write these 6 words down, in order, and keep them somewhere safe away from this computer. They're the only way to reset your PIN, and Hoard won't show them again."],
};
// Set the PIN dialog out for what it's doing: setting, changing or checking the PIN, or the recovery phrase.
function pinLayout(mode) {
  PIN.mode = mode;
  $("#pinTitle").textContent = PIN_TEXT[mode][0];
  $("#pinText").textContent = PIN_TEXT[mode][1];
  $("#pinCurrent").hidden = mode !== "change";
  $("#pinInput").hidden = mode === "phrase";
  $("#pinAgain").hidden = mode === "unlock" || mode === "phrase";
  $("#recoverWords").hidden = mode !== "recover";
  $("#phraseBox").hidden = mode !== "phrase";
  $("#pinInput").placeholder = mode === "unlock" ? "PIN" : "New PIN";
  $("#pinForgot").hidden = mode !== "unlock" && mode !== "change";
  $("#pinLost").hidden = mode !== "recover";
  $("#pinCancel").hidden = mode === "phrase";
  $("#pinOk").textContent = mode === "phrase" ? "I've written them down" : "OK";
  $("#pinNote").textContent = "";
}
// Show the recovery phrase, asking for two of its words back.
function showPhrase(phrase) {
  const words = phrase.split(" ");
  PIN.words = words;
  HoardUI.lists.show($("#phraseWords"), "items", { items: words });
  const picks = [0, 1, 2, 3, 4, 5].sort(() => Math.random() - 0.5).slice(0, 2).sort((a, b) => a - b);
  PIN.checks = picks;
  $("#checkA").textContent = picks[0] + 1; $("#checkB").textContent = picks[1] + 1;
  $("#checkWordA").value = ""; $("#checkWordB").value = "";
  pinLayout("phrase");
  $("#checkWordA").focus();
}
// Make a new recovery phrase, and show it.
async function newPhrase() {
  const r = await apiPost("/api/pin/phrase");
  if (!r.ok) { toast(r.data.error || "That didn't work."); return; }
  PIN.resolve = null;
  $("#pinDialog").showModal();
  showPhrase(r.data.recovery);
}
// Open the PIN dialog, resolving with whether it was done.
function pinDialog(mode) {
  return new Promise(resolve => {
    PIN.resolve = resolve;
    for (const id of ["#pinCurrent", "#pinInput", "#pinAgain", "#recoverWords"]) $(id).value = "";
    pinLayout(mode);
    $("#pinDialog").showModal();
    (mode === "change" ? $("#pinCurrent") : $("#pinInput")).focus();
  });
}
// Close the PIN dialog, saying whether it was done.
function pinDone(ok) {
  if ($("#pinDialog").open) $("#pinDialog").close();
  const r = PIN.resolve; PIN.resolve = null;
  if (r) r(ok);
}
// Send what was typed in the PIN dialog.
async function pinSubmit() {
  const pin = $("#pinInput").value, note = $("#pinNote");
  if (PIN.mode === "phrase") {   // both check words must match (the first four letters are enough)
    // Whether a word typed is the phrase's (its first four letters are enough).
    const same = (typed, word) => { const t = typed.trim().toLowerCase(); return t === word || (t.length >= 4 && word.startsWith(t)); };
    if (!same($("#checkWordA").value, PIN.words[PIN.checks[0]]) || !same($("#checkWordB").value, PIN.words[PIN.checks[1]])) {
      note.textContent = "Those don't match the words above. Check them and try again."; return;
    }
    PIN.words = null;
    toast("Recovery phrase saved. Keep those words safe.");
    pinDone(true); return;
  }
  if (PIN.mode === "recover") {
    if (pin.length < 4) { note.textContent = "Use at least 4 characters for the new PIN."; return; }
    if (pin !== $("#pinAgain").value) { note.textContent = "The two PINs don't match."; return; }
    const r = await apiPost("/api/pin/recover", { phrase: $("#recoverWords").value, pin });
    if (!r.ok) { note.textContent = r.data.error || "That didn't work."; return; }
    await apiPost("/api/unlock", { pin });
    toast("New PIN set. Your hidden products are still hidden, and unlocked in this browser.");
    pinDone(true); return;
  }
  if (PIN.mode !== "unlock") {
    if (pin.length < 4) { note.textContent = "Use at least 4 characters."; return; }
    if (pin !== $("#pinAgain").value) { note.textContent = "The two PINs don't match."; return; }
  }
  const r = PIN.mode === "unlock" ? await apiPost("/api/unlock", { pin })
    : await apiPost("/api/pin", { pin, current: $("#pinCurrent").value || null });
  if (!r.ok) { note.textContent = r.data.error || "That didn't work."; $("#pinInput").select(); return; }
  if (PIN.mode === "change") toast("PIN changed.");
  if (r.data.recovery) { showPhrase(r.data.recovery); return; }   // the first PIN: show its recovery phrase once
  pinDone(true);
}
// Hidden locked itself again, nobody having used it for a while (shared.js, issue #248): out of view, details and all.
async function hiddenLocked() {
  const open = openKey && byKey.get(openKey);
  if (open && open.mark === "hidden") forgetDetail();
  if (state.view === "hidden") state.view = "library";
  hideHidden(); toast("Hidden products locked again, since they hadn't been used for a while."); await load();
}
// The views, and the PIN, lock and phrase buttons.
function wirePrivacy() {
  viewListen("library", $("#views"), "click", e => { const b = e.target.closest("[data-view]"); if (b) showView(b.dataset.view); });
  viewListen("library", $("#viewBar"), "click", async e => {
    const b = e.target.closest("[data-privacy]");
    if (!b) return;
    if (b.dataset.privacy === "lock") {
      const open = openKey && byKey.get(openKey);
      if (open && open.mark === "hidden") forgetDetail();   // straight away, before the server answers
      state.view = "library"; hideHidden();
      await apiPost("/api/lock"); await load(); toast("Hidden products locked.");
    }
    else if (b.dataset.privacy === "adult") await hideAllAdult();   // (every product marked 18+, into Hidden: issue #450)
    else if (b.dataset.privacy === "phrase") {
      if ((DATA.privacy || {}).recovery_set && !await ask("Make a new recovery phrase? The old words will stop working.", "Make a new phrase", true)) return;
      await newPhrase(); await load();
    }
    else pinDialog("change");
  });
  viewListen("library", $("#pinOk"), "click", pinSubmit);
  viewListen("library", $("#pinCancel"), "click", () => pinDone(false));
  viewListen("library", $("#pinDialog"), "cancel", e => { e.preventDefault(); if (PIN.mode !== "phrase") pinDone(false); });
  viewListen("library", $("#pinDialog"), "keydown", e => { if (e.key === "Enter" && e.target.id !== "recoverWords") { e.preventDefault(); pinSubmit(); } });
  viewListen("library", $("#pinForgot"), "click", () => {
    if (!(DATA.privacy || {}).recovery_set) { $("#pinLost").click(); return; }
    for (const id of ["#pinInput", "#pinAgain", "#recoverWords"]) $(id).value = "";
    pinLayout("recover");
    $("#recoverWords").focus();
  });
  viewListen("library", $("#pinLost"), "click", async () => {
    if (!await ask("Forgot your PIN? Hoard can't show hidden items without it. Instead, it will delete them from its library and remove the PIN, so you can start again. They won't be shown. Downloaded files stay on disk.", "Delete them and start again", true)) return;
    const r = await apiPost("/api/hidden/forget", { confirm: true });
    pinDone(false);
    state.view = "library"; await load();
    toast(r.ok ? tr(r.data.deleted === 1 ? "Deleted {0} hidden product and removed the PIN." : "Deleted {0} hidden products and removed the PIN.", r.data.deleted)
               : (r.data.error || "That didn't work."));
  });
  viewListen("library", $("#storeRows"), "click", async e => {
    if (!e.target.closest("[data-review-shops]")) return;
    const found = (DATA.stores.payhip || {}).found_shops || [];
    if (!found.length) return;
    const list = found.map(s => s.replace(/^https:\/\//, "")).join("\n");
    if (!await ask(`Your Payhip library has products from these shops, on their own addresses:\n\n${list}\n\nAdd them to your Payhip shops? Hoard will then read your purchases there. Only add shops you bought from.`, "Add them")) return;
    const r = await addPayhipShops(found);
    if (!r) { toast("Hoard didn't answer, so the shops weren't added. Try again."); return; }
    toast(r.ok ? "Added. Refresh Payhip to read them." : (r.data.error || "They weren't added."));
  });
}

/* ---------- offline notice: everything here works offline except the store links and refreshing */
const showConnection = () => { $("#offline").hidden = navigator.onLine; };
  return {
    hasProduct: key => byKey.has(key),   // (in the library, as it's shown: a hoard:// link's product, issue #396)
    get STORE_ORDER() { return STORE_ORDER; },
    get shown() { return shown; },
    get usedStores() { return usedStores; },
    get importable() { return importable; },
    get downloadable() { return downloadable; },
    get importStore() { return importStore; }, set importStore(value) { importStore = value; },
    get importing() { return importing; }, set importing(value) { importing = value; },
    get state() { return state; },
    get DISK() { return DISK; },
    get onDisk() { return onDisk; },
    get DATA() { return DATA; }, set DATA(value) { DATA = value; },
    get byKey() { return byKey; }, set byKey(value) { byKey = value; },
    get openKey() { return openKey; }, set openKey(value) { openKey = value; },
    get lastFocus() { return lastFocus; }, set lastFocus(value) { lastFocus = value; },
    get polling() { return polling; }, set polling(value) { polling = value; },
    get label() { return label; },
    get placeholder() { return placeholder; },
    get thumb() { return thumb; },
    get refreshView() { return refreshView; },
    get noted() { return noted; },
    get matches() { return matches; },
    get SORTS() { return SORTS; },
    get filtersActive() { return filtersActive; },
    get STACK() { return STACK; }, set STACK(value) { STACK = value; },
    get stackSize() { return stackSize; }, set stackSize(value) { stackSize = value; },
    get stackStores() { return stackStores; }, set stackStores(value) { stackStores = value; },
    get stackKey() { return stackKey; },
    get stacksHere() { return stacksHere; },
    get stacked() { return stacked; },
    get showCopies() { return showCopies; },
    get render() { return render; },
    get renderStoreSeg() { return renderStoreSeg; },
    get renderStores() { return renderStores; },
    get storeHealth() { return storeHealth; },
    get giftsOpened() { return giftsOpened; }, set giftsOpened(value) { giftsOpened = value; },
    get isWrapped() { return isWrapped; },
    get unwrap() { return unwrap; },
    get slotHTML() { return slotHTML; },
    get renderGrid() { return renderGrid; },
    get renderFacets() { return renderFacets; },
    get renderStatus() { return renderStatus; },
    get syncControls() { return syncControls; },
    get showJob() { return showJob; },
    get startPolling() { return startPolling; },
    get runJob() { return runJob; },
    get openStores() { return openStores; },
    get shopNote() { return shopNote; },
    get addPayhipShops() { return addPayhipShops; },
    get addShop() { return addShop; },
    get showDetail() { return showDetail; },
    get closeDetail() { return closeDetail; },
    get forgetDetail() { return forgetDetail; },
    get saveHash() { return saveHash; },
    get readHash() { return readHash; },
    get qTimer() { return qTimer; }, set qTimer(value) { qTimer = value; },
    get downloadNew() { return downloadNew; },
    get downloadSelected() { return downloadSelected; },
    get itchDone() { return itchDone; }, set itchDone(value) { itchDone = value; },
    get openItchKey() { return openItchKey; },
    get saveItchKey() { return saveItchKey; },
    get PAYHIP_SAVER() { return PAYHIP_SAVER; },
    get payhipSaverUrl() { return payhipSaverUrl; },
    get PAGE_FILE() { return PAGE_FILE; },
    get IMPORT_BATCH() { return IMPORT_BATCH; },
    get MOST_PAGES() { return MOST_PAGES; },
    get plural() { return plural; },
    get shopName() { return shopName; },
    get importPages() { return importPages; },
    get sendPages() { return sendPages; },
    get showImport() { return showImport; },
    get finishImport() { return finishImport; },
    get filesIn() { return filesIn; },
    get dragDepth() { return dragDepth; }, set dragDepth(value) { dragDepth = value; },
    get applyStack() { return applyStack; },
    get toggle() { return toggle; },
    get T() { return T; },
    get storeLabel() { return storeLabel; },
    get SETUP() { return SETUP; },
    get setupPicked() { return setupPicked; },
    get setupSteps() { return setupSteps; },
    get setupStatus() { return setupStatus; },
    get openSetup() { return openSetup; },
    get closeSetup() { return closeSetup; },
    get LANGUAGE_NAMES() { return LANGUAGE_NAMES; },
    get SETUP_MODELS() { return SETUP_MODELS; },
    get pollSetup() { return pollSetup; },
    get SETUP_WIRES() { return SETUP_WIRES; },
    get renderSetup() { return renderSetup; },
    get setupSave() { return setupSave; },
    get setupNotDone() { return setupNotDone; },
    get wireSetup() { return wireSetup; },
    get STACK_WHY() { return STACK_WHY; },
    get stackNote() { return stackNote; },
    get VIEWS() { return VIEWS; },
    get inView() { return inView; },
    get viewOf() { return viewOf; },
    get renderViews() { return renderViews; },
    get markButtons() { return markButtons; },
    get markActions() { return markActions; },
    get MARK_DONE() { return MARK_DONE; },
    get markItems() { return markItems; },
    get deleteFiles() { return deleteFiles; },
    get purgeItems() { return purgeItems; },
    get showView() { return showView; },
    get PIN() { return PIN; },
    get PIN_TEXT() { return PIN_TEXT; },
    get pinLayout() { return pinLayout; },
    get showPhrase() { return showPhrase; },
    get newPhrase() { return newPhrase; },
    get pinDialog() { return pinDialog; },
    get pinDone() { return pinDone; },
    get pinSubmit() { return pinSubmit; },
    get hiddenLocked() { return hiddenLocked; },
    get wirePrivacy() { return wirePrivacy; },
    get showConnection() { return showConnection; },
    // Install this view's handlers once; viewListen routes events without duplicating shell handlers.
    wire() {
viewListen("library", window, "hashchange", () => {   // the bar's Sets, from here
  if (/(^|[#&])setup\b/.test(location.hash)) { if (typeof openSetup === "function") openSetup(); return; }
  const was = openKey;
  readHash(); render();
  if (openKey && openKey !== was && byKey.has(openKey)) showDetail(byKey.get(openKey), true);
});
viewListen("library", $("#q"), "input", e => { clearTimeout(qTimer); qTimer = setTimeout(() => { qTimer = null; state.q = e.target.value; render(); }, 90); });
viewListen("library", $("#storeSeg"), "click", e => { const b = e.target.closest("[data-store]"); if (b) { state.store = b.dataset.store; state.set = ""; render(); } });
viewListen("library", $("#sort"), "change", e => { state.sort = e.target.value; uiSave({ sort: state.sort }); render(); });
viewListen("library", $("#creatorFind"), "input", e => { state.creatorFind = e.target.value; render(); });
viewListen("library", $("#moreTags"), "click", () => { state.allTags = !state.allTags; render(); });
// (on Downloads too: the Menu has Stores on both pages, and it did nothing there)
$("#storesBtn").addEventListener("click", () => openStores(true));   // (never closing it: Hoard opens it itself when a store can't be read)
viewListen("library", $("#refreshAll"), "click", () => runJob("/api/refresh", usedStores().filter(s => !retired(s)), true));
viewListen("library", $("#quickRefresh"), "click", () => runJob("/api/refresh", usedStores().filter(s => !retired(s)), true, { quick: true }));
viewListen("library", $("#downloadAll"), "click", () => downloadNew(usedStores().filter(downloadable)));
// How many products signing out takes out of your library list: those from that store (or every store: "all") that
// Hoard reads. A store it no longer reads keeps its products, and so do Local and your own folders.
const signOutTakes = store => DATA.items.filter(a => (store === "all" ? a.store in DATA.labels : a.store === store) && !retired(a.store)).length;
// What signing out takes, said in the question before it: how many products leave the list, what stays, and (of one
// store: signing out of every store is how you take all of it off this computer, so none) the backup kept first.
function signOutWhat(n, backup) {
  return !n ? "" : " " + tr(n === 1 ? "1 product leaves your library list. Your downloaded files stay on disk."
                                    : "{0} products leave your library list. Your downloaded files stay on disk.", n.toLocaleString()) +
                   (backup ? " " + tr("Hoard keeps a backup from just before (Settings, Backup).") : "");
}
viewListen("library", $("#signOutAll"), "click", async () => {
  if (await ask(tr("Sign out of every store? Hoard signs out on each store's side where it can, then deletes all its saved sign-ins.") + signOutWhat(signOutTakes("all"), false),
                "Sign out of all", true)) runJob("/api/logout", ["all"]);
});
// Sign out of one store, once you've said so: it takes that store's products out of your library list (your
// downloaded files stay), so it asks first, with how many, and the server keeps a backup from just before. Sign in
// again changes the browser a store is read with on its own: a tester signed out of Payhip to read it with another
// browser, and its list of 540 went (6.0 beta 4).
async function signOutOf(store) {
  const name = label(store), browser = store !== "itch" && !retired(store);
  if (await ask(tr("Sign out of {0}? Hoard signs out on {0}'s side where it can and deletes its saved sign-in.", name) + signOutWhat(signOutTakes(store), true) +
                (browser ? "\n\n" + tr("To read {0} with another browser, choose Sign in again instead: you don't need to sign out, and your list stays.", name) : ""),
                "Sign out", true)) runJob("/api/logout", [store]);
}
// A store you hadn't said you use, from the Stores window: it's one of yours from now on, and its sign-in opens.
async function addStore(store) {
  const r = await apiPost("/api/settings", { stores: { [store]: { enabled: true } } });
  if (!r.ok) { toast(r.data.error || "That wasn't saved."); return; }
  await load();
  if (store === "itch") openItchKey(); else runJob("/api/login", [store]);
}
viewListen("library", $("#storeRows"), "click", e => {
  const add = e.target.closest("[data-add-store]");
  if (add) { add.disabled = true; addStore(add.dataset.addStore).finally(() => { add.disabled = false; }); return; }
  const l = e.target.closest("[data-login]"), r = e.target.closest("[data-refresh]"), i = e.target.closest("[data-import]");
  const o = e.target.closest("[data-logout]"), q = e.target.closest("[data-quick]");
  const d = e.target.closest("[data-download]"), b = e.target.closest("[data-bring-back]");
  if (b) bringBack(b.dataset.bringBack);
  else if (d) downloadNew([d.dataset.download]);
  else if (o) signOutOf(o.dataset.logout);
  else if (l && l.dataset.login === "itch") openItchKey();
  else if (l) runJob("/api/login", [l.dataset.login]);
  else if (r) runJob("/api/refresh", [r.dataset.refresh]);
  else if (q) runJob("/api/refresh", [q.dataset.quick], false, { quick: true });   // (one store's start: issue #331)
  else if (i) { importStore = i.dataset.import; $("#importFile").value = ""; $("#importFile").click(); }
});
viewListen("library", $("#itchSave"), "click", saveItchKey);
viewListen("library", $("#itchKey"), "keydown", e => { if (e.key === "Enter") saveItchKey(); });
viewListen("library", $("#itchCancel"), "click", () => { $("#itchKey").value = ""; $("#itchDialog").close(); });
viewListen("library", $("#itchDialog"), "close", () => { $("#itchKey").value = ""; });
viewListen("library", $("#payhipSaverCopy"), "click", async () => {
  try { await navigator.clipboard.writeText(payhipSaverUrl()); toast("Copied. Make a bookmark in your usual browser and paste this in as its address."); }
  catch (e) { toast("Couldn't copy it here. Get it from its page instead and drag it to your bookmarks bar from there."); }
});
viewListen("library", $("#impStop"), "click", () => {
  if (importing) { importing.stop = true; $("#impMessage").textContent = "Stopping after the pages being read now"; }
});
viewListen("library", $("#impClose"), "click", () => { $("#impPanel").hidden = true; });
viewListen("library", $("#importPages"), "click", () => { importStore = null; $("#importFile").click(); });
viewListen("library", $("#importFolder"), "click", () => $("#importDir").click());
viewListen("library", $("#importFile"), "change", e => {
  const files = [...e.target.files];
  e.target.value = "";   // so the same pages can be chosen again (say, after declining a shop)
  importPages(files, importStore);
});
viewListen("library", $("#importDir"), "change", e => {
  const files = [...e.target.files];
  e.target.value = "";
  importPages(files, null);
});
// Files brought in from outside the window (never a product or project dragged in Hoard: issue #313, shared.js's DRAG)
const fromOutside = e => !DRAG.what && e.dataTransfer.types.includes("Files");
viewListen("library", document, "dragenter", e => { if (fromOutside(e)) { dragDepth++; $("#drop").hidden = false; } });
viewListen("library", document, "dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; $("#drop").hidden = true; } });
viewListen("library", document, "dragover", e => { if (fromOutside(e)) e.preventDefault(); });
viewListen("library", document, "drop", e => {
  if (e.defaultPrevented) { dragDepth = 0; $("#drop").hidden = true; return; }   // (taken where it was dropped: a project's picture)
  if (DRAG.what || !e.dataTransfer.files.length) return;
  e.preventDefault(); dragDepth = 0; $("#drop").hidden = true;
  // What was dropped can only be read while the drop is happening, so take it now; folders are read after
  const entries = [...e.dataTransfer.items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  const files = [...e.dataTransfer.files];
  // a set's or wishlist's file comes in as one (issue #417); with saved pages among the rest, they're imported (and
  // anything beside them left alone, as it always was). Files with none are your own (issue #456): offered to Local,
  // and a folder with no saved pages in it is linked into Local where it is (shared.js's dropFoldersToLocal), with
  // any files dropped beside it offered after.
  const folders = entries.some(x => x.isDirectory);
  (folders ? filesIn(entries) : Promise.resolve(files)).then(async found => {
    const pages = found.some(f => PAGE_FILE.test(f.name));
    if (folders && !pages) {
      const dirs = new Set(entries.filter(x => x.isDirectory).map(x => x.name));
      await dropFoldersToLocal([...dirs]);
      const loose = files.filter(f => !dirs.has(f.name));
      const rest = loose.length ? await importSetFiles(loose, "") : [];
      if (rest.length) dropToLocal(rest);
      return;
    }
    const rest = await importSetFiles(found, "");
    if (pages || !found.length) importPages(rest, null);
    else dropToLocal(rest);
  });
});
viewListen("library", $("#filtersToggle"), "click", e => {
  const open = $("#filters").classList.toggle("open"); e.currentTarget.setAttribute("aria-expanded", String(open));
});
viewListen("library", zoom, "input", () => { setZoom(zoom.value); try { localStorage.setItem("hoard-tile-size", zoom.value); } catch (e) {} });
viewListen("library", zoom, "change", () => uiSave({ tile_size: Number(zoom.value) }));
try { const z = localStorage.getItem("hoard-tile-size"); if (z) setZoom(z); } catch (e) {}
viewListen("library", $("#stackCopies"), "click", () => { applyStack(!STACK); uiSave({ stack: STACK }); render(); });
viewListen("library", $("#filters"), "click", e => {
  const t = e.target.closest("[data-tag]"), c = e.target.closest("[data-creator]"), d = e.target.closest("[data-disk]");
  if (e.target.closest(".sec-toggle, .side-fold, #manageTags")) return;
  if (e.target.closest("[data-fresh]")) state.fresh = !state.fresh;
  else if (t) toggle(state.tags, t.dataset.tag);
  else if (c) state.creator = state.creator === c.dataset.creator ? "" : c.dataset.creator;
  else if (d) state.disk = state.disk === d.dataset.disk ? "" : d.dataset.disk;
  else return;
  render();
});
viewListen("library", document, "click", e => {
  if (e.target.closest("#openStores")) { openStores(true); return; }
  const b = e.target.closest("[data-clear]"); if (!b) return;
  const k = b.dataset.clear, v = b.dataset.v;
  if (k === "all") { setSearch(""); state.store = ""; state.creator = ""; state.tags.clear(); state.copies = null; state.disk = ""; state.fresh = false; state.ptype = ""; }
  else if (k === "fresh") state.fresh = false;
  else if (k === "copies") state.copies = null;
  else if (k === "disk") state.disk = "";
  else if (k === "q") setSearch(""); else if (k === "store") state.store = ""; else if (k === "creator") state.creator = "";
  else if (k === "tag") state.tags.delete(v);
  else if (k === "ptype") state.ptype = "";
  render();
});
viewListen("library", $("#grid"), "click", e => {
  const s = e.target.closest(".slot"); if (!s) return;
  if (selectClick(e, s)) return;
  if ((stackSize.get(s.dataset.key) || 0) > 1) { showCopies(byKey.get(s.dataset.key), "stack_key"); return; }   // a stack: every copy
  lastFocus = s; showDetail(byKey.get(s.dataset.key));
});
viewListen("library", $("#grid"), "error", e => {   // (a product's own picture asks again itself: productPicture, #406)
  if (e.target.tagName !== "IMG" || e.target.hasAttribute("data-pic")) return;
  e.target.replaceWith(productPicture(byKey.get(e.target.closest(".slot").dataset.key), ""));   // (its initials)
}, true);
viewListen("library", $("#detail"), "error", e => {
  if (e.target.tagName === "IMG" && !e.target.hasAttribute("data-pic") && openKey) e.target.replaceWith(productPicture(byKey.get(openKey), ""));
}, true);
viewListen("library", $("#detail"), "click", e => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const a = byKey.get(openKey);
  if (tagDetailAction(b.dataset.act, b, a)) return;
  if (b.dataset.act === "download") {   // which of its files, asked first (issue #225)
    askFiles({ key: a.tag_key, store: a.store, name: a.name, creator: a.creator, names: (a.files || []).map(f => f.name) },
             files => { DL_FILES = files; startDownload([a.store], a.name, a.key); });
    return;
  }
  if (b.dataset.act === "mark") { markItems([a], b.dataset.kind, b.dataset.on === "true"); return; }
  if (b.dataset.act === "purge") { purgeItems([a]); return; }
  if (b.dataset.act === "delete-files") { deleteFiles([a]); return; }
  if (b.dataset.act === "unset") { takeFromSet(b.dataset.set, [a.tag_key]); return; }
  if (b.dataset.act === "toset") { addToSet([a], $("#setPick").value); return; }
  if (b.dataset.act === "showset") { showSet(b.dataset.set); return; }
  if (b.dataset.act === "add-shop") { addShop(a.payhip_shop); return; }
  if (b.dataset.act === "close") closeDetail();
  else if (b.dataset.act === "tag") { toggle(state.tags, b.dataset.tag); b.setAttribute("aria-pressed", String(state.tags.has(b.dataset.tag))); render(); }
  else if (b.dataset.act === "others") showCopies(a);
  else if (b.dataset.act === "apart") markItems([a], "apart", b.dataset.on === "true");
});
viewListen("library", $("#scrim"), "click", closeDetail);
viewListen("library", document, "keydown", e => {
  const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName);
  if (e.key === "/" && !typing) { e.preventDefault(); $("#q").focus(); $("#q").select(); }
  else if (e.key === "Escape") {
    if (document.querySelector("dialog[open]")) return;   // a dialog closes itself
    if (closeTopWindow()) return;
    else if (selecting()) clearSelection();
    else if (openKey) closeDetail();
    else if (document.activeElement === $("#q")) { setSearch(""); render(); }
  }
});
viewListen("library", window, "online", showConnection);
viewListen("library", window, "offline", showConnection);
wireSetup();
wirePrivacy();
    },
  };
}
