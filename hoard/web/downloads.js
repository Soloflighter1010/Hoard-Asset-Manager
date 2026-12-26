// Downloaded files and local packages: a view over the app's cached data.
// The shell owns navigation, shared windows, requests and the product components.
function createDownloadsView() {
// first, or it applies to nothing
const grid = $("#grid"), detail = $("#detail");
const state = { view: "downloads", space: "", q: "", store: "", lib: "", source: "", group: null, tags: new Set(), types: new Set(), creator: "", sort: "name", spaceSort: "size", allTags: false, creatorFind: "", set: "", ptype: "" };
let DATA = { assets: [] }, byId = new Map(), openId = null, lastFocus = null;

// A store's name, from its folder's.
const storeName = folder => folder === "Itch" ? "itch.io" : folder;
const isLocal = a => a.store === "Local";   // your own (issue #80)   // a store as people write it, from its folder's name
// The address of a downloaded file (v: its version, so a changed picture isn't cached).
const fileUrl = (p, v) => keyed("/files/" + p.split("/").map(encodeURIComponent).join("/") + (v ? `?v=${+v}` : ""));
// A size in B, KB, MB, GB or TB.
function fmtSize(n) {
  if (n == null) return "";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return (i ? n.toFixed(n < 10 ? 1 : 0) : n) + " " + u[i];
}
// A tile's letters, colour and file type, for a download with no picture.
function placeholder(a) {
  return `<span class="ph" style="--h:${hue(a.creator)}"><b>${esc(initials(a.name))}</b>` +
         `<small>${a.types[0] ? "." + esc(a.types[0]) : ""}</small></span>`;
}
// A download's picture (or its letters).
const art = a => a.thumb ? `<img src="${fileUrl(a.thumb, a.thumb_v)}" alt="" loading="lazy" decoding="async">` : placeholder(a);

/* ---------- highlights and accessibility */


// What a download is searched by, worked out again (read, or changed on the page: app.js's change).
function noted(a) {
  withStoreTags(a).hay = norm([a.name, a.creator, a.store, storeName(a.store), a.variants, ...a.tags, ...a.suggested, ...a.files.map(f => f.path), a.your_note, a.group].join(" "));
}
/* ---------- data */
async function refreshView(response) {
  DATA = featureData(response, "assets");   // (what a part of Hoard turned off has is left out: issue #422)
  DATA.assets.forEach(noted);
  byId = new Map(DATA.assets.map(a => [a.id, a]));
  stackMembers = new Map();
  for (const a of DATA.assets) if (a.stack_key) stackMembers.set(a.stack_key, [...(stackMembers.get(a.stack_key) || []), a]);
  unityPictures(DATA.assets);
  if (APP.active !== "downloads") return;
  if (SPACE) mapSpace(SPACE);
  render();
  if (state.view === "space" && !SPACE) loadSpace();   // (opened at Disk space)
  if (openId != null && byId.has(openId)) showDetail(byId.get(openId), false);
  if (!UPDATE) showUpdate();   // (for the logo: it glows while an update is waiting)
  // copies on two stores whose pictures may be one picture saved twice: how they look decides (then read again)
  const wanted = (DATA.looks_wanted || []).map(w => ({ look_for: w.look_for, src: keyed("/thumb/" + encodeURIComponent(w.key)) }));
  if (wanted.length) lookAtPictures(wanted).then(found => { if (found) load(); });
  return DATA.assets.length;
}

// Hoard for Unity shows PNG, JPEG and GIF pictures only, and a store's picture can be WebP or AVIF (issue #407): this
// page can read those, so it makes each one a PNG (or JPEG) no bigger than Unity draws it, in the background, one at
// a time, and Hoard saves it beside it as _thumbnail.png (or .jpg). Each is tried once while Hoard runs.
const UNITY_SIDE = 480, UNITY_TRIED = new Set();
let unityBusy = false;
// Each product's WebP or AVIF picture that has no copy Unity can show yet, made one, one at a time.
async function unityPictures(assets) {
  if (unityBusy) return;
  unityBusy = true;
  try {
    for (const a of assets) {
      if (!a.thumb || a.linked || !/\/_thumbnail\.(webp|avif)$/i.test(a.thumb) || UNITY_TRIED.has(a.thumb)) continue;
      UNITY_TRIED.add(a.thumb);
      const png = await pngOf(fileUrl(a.thumb, a.thumb_v), UNITY_SIDE);
      if (png) await apiPost("/api/unity-picture", { thumb: a.thumb, png });
    }
  } finally { unityBusy = false; }
}
// A picture, as a PNG data: address no bigger than side across (a JPEG when a PNG would be too large); null when it
// can't be read.
function pngOf(src, side) {
  return new Promise(done => {
    const img = new Image();
    img.decoding = "async";
    img.onload = () => {
      try {
        const k = Math.min(1, side / Math.max(img.naturalWidth, img.naturalHeight));
        const c = document.createElement("canvas");
        c.width = Math.max(1, Math.round(img.naturalWidth * k)); c.height = Math.max(1, Math.round(img.naturalHeight * k));
        c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
        const fits = url => url.length < 680000;   // (what Hoard takes: 512 KB, as base64)
        const png = c.toDataURL("image/png"), jpeg = fits(png) ? "" : c.toDataURL("image/jpeg", 0.88);   // (a photo: JPEG)
        done(fits(png) ? png : fits(jpeg) ? jpeg : null);
      } catch (e) { done(null); }
    };
    img.onerror = () => done(null);
    img.src = src;
  });
}

/* ---------- filtering */
function matches(a, skip) {
  // Downloads, Archive, Removed or Hidden, as in the Library; a set's folder: all of it, archived or not
  if (inSets() && !state.set) return false;   // (every set's tile: no product's)
  if (!(inSets() ? setHas(a) : inView(a))) return false;
  if (state.store && !inSets() && a.store !== state.store) return false;   // (Sets: every set's tile, or the one open)
  if (state.lib !== "" && String(a.library || 0) !== state.lib) return false;   // a library folder's tab
  if (state.source && (a.store !== "Local" || (a.source || "none") !== state.source)) return false;   // Local's (#416)
  if (state.group !== null && (a.store !== "Local" || (a.group || "") !== state.group)) return false;   // Local's folders (#479)
  if (skip !== "creator" && state.creator && a.creator !== state.creator) return false;
  if (skip !== "ptype" && state.ptype && a.type !== state.ptype) return false;   // what it is (issue #223)
  for (const t of state.tags) if (!a.tags.includes(t) && !a.suggested.includes(t)) return false;
  for (const t of state.types) if (!a.types.includes(t)) return false;
  if (state.q && !searchMatches(a, state.q)) return false;   // (words, and prefixes: creator:, tag:...)
  return true;
}
const storeRank = folder => { const i = Object.keys(STORE_NAMES).indexOf(String(folder).toLowerCase()); return i < 0 ? 99 : i; };   // Local last
const SORTS = {
  name: (a, b) => coll.compare(a.name, b.name),
  creator: (a, b) => coll.compare(a.creator, b.creator) || coll.compare(a.name, b.name),
  store: (a, b) => storeRank(a.store) - storeRank(b.store) || coll.compare(a.name, b.name),   // as the Library's Store
  added: (a, b) => (b.added || "").localeCompare(a.added || "") || (b.modified || 0) - (a.modified || 0),
  size: (a, b) => b.size - a.size,
};
SORTS.season = seasonSort(SORTS.added);   // the season's first (issue #261: shared.js)
// The sort the list is shown in: Disk space's own (biggest first, unless another is chosen there), else the one chosen.
const sortShown = () => state.view === "space" ? state.spaceSort : state.sort;
// How many of a list have each value of a list-valued field (types, tags...).
const countBy = (list, key) => {
  const m = new Map();
  for (const a of list) for (const v of a[key]) m.set(v, (m.get(v) || 0) + 1);
  return m;
};
// Whether any search or filter is narrowing the downloads down.
const filtersActive = () => state.ptype || state.q || state.store || state.lib !== "" || state.source || state.creator || state.tags.size || state.types.size || state.set;

/* ---------- rendering */
function render() {
  if (APP.active !== "downloads") return;
  if (!VIEWS[state.view] || (state.view === "hidden" && !(DATA.privacy || {}).unlocked)) state.view = "downloads";
  if (!inSets()) state.set = "";
  wishScope();
  // (Local's tab by store, issue #416: only in Local, and only while one of its products is from that store)
  if (state.source && (state.store !== "Local" ||
      !DATA.assets.some(a => a.store === "Local" && inView(a) && (a.source || "none") === state.source))) state.source = "";
  // (one of Local's folders, issue #479: only in Local, and only while something is in it)
  if (state.group !== null && (state.store !== "Local" ||
      !DATA.assets.some(a => a.store === "Local" && inView(a) && (a.group || "") === state.group))) state.group = null;
  drawLocalFolders();
  const list = DATA.assets.filter(a => matches(a)).sort(SORTS[sortShown()]);
  const folders = localFolderTiles(list);   // (all of Local shown: each folder a tile, what's in it inside it)
  renderViews(); renderGrid(stacked(looseOf(list, folders)), folders); markSelected(); renderFacets(list); renderStatus(list); syncControls(); saveHash(); renderTagPanel();
  drawSets();
  showSpots();   // (what's new, after an update: issue #244)
}

/* ---------- views: the Library's archive, removed and hidden, for what's downloaded (issue #29) */
const VIEWS = { downloads: "Downloads", updates: "Asset updates", problems: "Problems", archive: "Archive", removed: "Removed", hidden: "Hidden", space: "Disk space" };
// Each view's icon (ui/Icon.svelte, issue #448): a download arrow, a refresh for updates, a warning, an archive box, a
// bin, an eye with a line through it (a lock is how Hidden says it's locked) and a disk.
const VIEW_ICONS = { downloads: "download", updates: "refresh", problems: "alert", archive: "archive", removed: "trash", hidden: "eye-off",
                     space: "disk" };
// The view a download is in (Downloads, Archive, Hidden or Removed).
const viewOf = a => !a.mark ? "downloads" : a.mark === "archived" ? "archive" : a.mark;
// Updates: what the last check found, from the Downloads and the Archive (issue #26)
const hasUpdate = a => !!(a.update && a.update.length);
// Problems (issue #334): files missing or changed, a download that didn't finish, a Local folder that's gone.
const hasProblem = a => !!(a.problems && a.problems.length);
// Whether a download belongs in the view shown (Updates, Problems and Disk space are views of their own).
const inView = a => state.view === "updates" ? hasUpdate(a) && a.mark !== "removed"
  : state.view === "problems" ? hasProblem(a) && a.mark !== "removed"
  : state.view === "space" ? inSpace(a) : viewOf(a) === state.view;
// A view's count, as its button shows it: Disk space's is the room downloads take, and Asset updates has none until
// updates have been checked (its 0 read as "checked, nothing new" beside "Not checked yet").
function viewCount(view, n, checked, onDisk) {
  return view === "space" ? sizeText(onDisk) : view === "updates" && !checked ? "" : n;
}
// The views to choose from, with their counts (Disk space's: the size downloads take).
function renderViews() {
  const p = DATA.privacy || {}, count = {};
  for (const a of DATA.assets) count[viewOf(a)] = (count[viewOf(a)] || 0) + 1;
  count.updates = DATA.assets.filter(a => hasUpdate(a) && a.mark !== "removed").length;
  count.problems = DATA.assets.filter(a => hasProblem(a) && a.mark !== "removed").length;
  // How many downloads a view has.
  const n = v => count[v] || 0;
  const onDisk = DATA.assets.filter(takesSpace).reduce((t, a) => t + a.size, 0);   // Disk space: its count is the size
  HoardUI.views.show($("#views"), Object.keys(VIEWS).filter(v => v === "downloads" || v === "updates" || v === state.view || n(v)
      || (v === "hidden" && p.pin_set) || (v === "space" && onDisk)).map(v =>
    ({ key: v, label: VIEWS[v], icon: VIEW_ICONS[v], count: viewCount(v, n(v), !!whenChecked(), onDisk), checked: state.view === v,
       locked: v === "hidden" && !p.unlocked })));
  const bar = $("#viewBar");   // (the view's note, ui/ViewBar.svelte: Hidden's with Bring in all 18+ products, issue #450)
  bar.hidden = state.view === "downloads";
  HoardUI.lists.show(bar, "viewBar", state.view === "updates" ? updatesBar(n("updates")) : state.view === "space" ? { kind: "space", space: spaceBar() }
    : state.view === "problems" ? { kind: "problems" } : state.view === "archive" ? { kind: "dlArchive" } : state.view === "removed" ? { kind: "dlRemoved" }
    : state.view === "hidden" ? { kind: "dlHidden", adult: !!adultToHide().length } : null, tr);
  renderGlance();
}
/* ---------- updates (issue #26): a check reads your stores without downloading anything, and lists what each
   download is missing that its store has now: files the creator added or changed. Update downloads just those. */
const STORE_IDS = { booth: "booth", gumroad: "gumroad", jinxxy: "jinxxy", itch: "itch", payhip: "payhip" };
// A download's store, as Hoard's settings name it.
const storeId = a => STORE_IDS[a.store.toLowerCase()] || a.store.toLowerCase();
// Whether Hoard can download a product again (not Payhip's or your own).
// A store Hoard no longer reaches (5.2.1: hoard/stores/policy.py), and why: its downloads stay, managed by hand.
const retiredWhy = a => (DATA.retired || { jinxxy: true })[storeId(a)] ? (DATA.retired || {})[storeId(a)] || " " : "";
// Whether Hoard downloads a product's files: not Payhip's (listed only), Local's (yours), nor a retired store's.
const canDownload = a => storeId(a) !== "payhip" && !isLocal(a) && !retiredWhy(a);
// When updates were last checked, in words.
function whenChecked() {
  const times = Object.values(DATA.updates_checked || {}).filter(Boolean).sort();
  if (!times.length) return "";
  const d = new Date(times[times.length - 1]);   // the latest check
  return isNaN(d) ? "" : d.toLocaleString(document.documentElement.lang || undefined, { dateStyle: "medium", timeStyle: "short" });
}
// The Updates view's bar: how many have newer files, when they were checked, and its buttons.
function updatesBar(n) {
  const when = whenChecked();
  const say = [n ? tr(n === 1 ? "1 download has newer files on the store, added or changed by the creator since you downloaded it."
                               : "{0} downloads have newer files on the store, added or changed by the creator since you downloaded them.", n)
                 : tr("Nothing to update."), when ? tr("Last checked {0}.", when) : tr("Not checked yet.")];
  return { kind: "updates", say: say.join(" "), n };
}
   // (shared.js: a set made from a project shows in Sets)
// Previous versions (hoard/previous.py): what updates replaced, kept in the product's folder, to put back
function previousSection(a) {
  const list = a.previous || [];
  if (!list.length) return null;
  // A previous version's time, as this computer writes one.
  const when = s => { const m = /^(\d{4})-(\d\d)-(\d\d) (\d\d)(\d\d)/.exec(s);
    return m ? new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5]).toLocaleString(document.documentElement.lang || undefined,
      { dateStyle: "medium", timeStyle: "short" }) : s; };
  return { size: sizeText(list.reduce((t, v) => t + v.size, 0)),
    list: list.map(v => ({ file: v.file, when: when(v.stamp), size: fmtSize(v.size), stamp: v.stamp })) };
}
// Put a previous version of a file back, once you say so (the current one is kept as a previous version).
async function restorePrevious(a, b) {
  if (!await ask(tr("Put back {0} from {1}? The current one is kept here as a previous version.", b.dataset.file, b.closest("li").querySelector(".muted").textContent),
                 "Restore")) return;
  const r = await apiPost("/api/previous/restore", { folder: a.folder, stamp: b.dataset.stamp, file: b.dataset.file });
  if (!r.ok) { toast(r.data.error || "That version couldn't be put back."); return; }
  toast(tr("Put back {0}.", b.dataset.file));
  await load();
}
// What it needs (hoard/needs.py): the tools and other products its packages use, from what Hoard has read of them
function needsSection(a) {
  const n = a.needs, R = DATA.needs_reading || {};
  if (!n) return null;
  if (!n.read) return { wait: R.reading && R.total
    ? tr("Hoard is reading your packages to find out ({0} of {1}).", R.done.toLocaleString(), R.total.toLocaleString())
    : tr("Hoard reads your packages to find out, while nothing else is running.") };
  return {
    tools: n.tools.map(t => ({ name: t.name + (t.versions.length ? " " + t.versions.join(", ") : ""), common: !!t.common,
      url: t.common ? "" : safeUrl(t.url) || "" })),
    products: n.products.map(o => ({ name: o.name, creator: o.creator, id: o.id })),
    unknown: !!n.unknown,
  };
}
// A download's details: its update (what's newer, to download), or a button to check for one.
function updateSection(a) {
  if (retiredWhy(a) && !isLocal(a)) return { kind: "retired" };   // (never checked now: said so, with what to do instead)
  if (!canDownload(a)) return null;
  if (!hasUpdate(a)) return { kind: "check" };
  return { kind: "update", files: a.update.map(f => ({ file: f.file, kind: f.kind })) };
}
// Download the updates of some downloads.
function updateItems(list) {
  const chosen = list.filter(a => canDownload(a));
  if (!chosen.length) { takeFiles(); return; }
  startDownload([...new Set(chosen.map(storeId))], null, null, chosen.map(a => a.tag_key));
}
// Check the stores for updates (of some downloads, or all of them).
async function checkUpdates(list) {
  if (!navigator.onLine) { toast("You're offline. Checking for updates needs a connection."); return; }
  const body = list ? { stores: [...new Set(list.map(storeId))], keys: list.map(a => a.tag_key) } : {};
  const r = await apiPost("/api/check-updates", body);
  if (!r.ok) { toast(r.data.error || "Checking for updates didn't start."); return; }
  if (queuedToast(r)) return;
  dlActive = true;
  showDownload({ running: true, task: "check-updates", message: "Starting", log: [] });
  pollDownload();
}

/* ---------- disk space: the biggest downloads, the same file kept more than once (hoard/space.py, from the
   fingerprints the integrity check keeps), and what no Unity project uses. Each can be moved to another library
   folder, archived or deleted, a few at a time with Select. */
let SPACE = null;   // /api/space: {groups, unchecked, projects}, read when Disk space is opened
const takesSpace = a => !a.linked;   // (a folder of your own, listed where it is, isn't Hoard's to free)
// The files of a download that are kept elsewhere too, or null.
const copiesOf = a => (SPACE && SPACE.of.get(a.id)) || null;
// Whether a download is in Disk space's list, as its chips choose (all, copies, unused...).
function inSpace(a) {
  if (!takesSpace(a)) return false;
  if (state.space === "copies") return !!copiesOf(a);
  if (state.space === "unused") return !isLocal(a) && !(a.used_in || []).length;
  if (state.space === "dupes") return dupeIds().has(a.id);
  if (state.space === "archived") return a.mark === "archived";
  return true;
}
/* products you have from more than one store, each downloaded (the same product, as Hoard stacks copies): keep
   one store's copy and remove the others. A copy removed leaves your library (Library, Removed, where Restore
   brings it back), so syncing doesn't download it again, and its downloaded files are deleted. */
const dupeKeep = new Map();   // stack_key -> the id of the copy to keep; none chosen: all of them stay
// The products downloaded from more than one store, each as a group of its copies.
function dupeGroups() {
  const by = new Map();
  for (const a of DATA.assets) if (a.stack_key && takesSpace(a) && !isLocal(a) && !a.mark) by.set(a.stack_key, [...(by.get(a.stack_key) || []), a]);
  return [...by.values()].filter(g => new Set(g.map(a => a.store)).size > 1)
    .map(g => g.sort((x, y) => coll.compare(storeName(x.store), storeName(y.store)) || y.size - x.size))
    .sort((x, y) => coll.compare(x[0].name, y[0].name));
}
// Every download that's in such a group.
const dupeIds = () => new Set(dupeGroups().flat().map(a => a.id));
/* A copy is removed (marked Removed, its files deleted) by its product key, the key tags use: a store and a name
   without versions or (labels), so "Hair Pack 1" and "Hair Pack 2" from one store share one. So a copy goes only
   when its key is neither the kept copy's nor any download's outside this group: else the copy you keep, or
   another product, would go with it. */
function dupeRemovals(groups = dupeGroups()) {
  const count = new Map();
  for (const a of DATA.assets) count.set(a.tag_key, (count.get(a.tag_key) || 0) + 1);
  return groups.flatMap(g => {
    const keep = g.find(a => a.id === dupeKeep.get(g[0].stack_key));
    if (!keep) return [];
    const here = new Map();
    for (const a of g) here.set(a.tag_key, (here.get(a.tag_key) || 0) + 1);
    return g.filter(a => a.tag_key !== keep.tag_key && here.get(a.tag_key) === count.get(a.tag_key));
  });
}
// The products downloaded from more than one store: which copy of each to keep.
function dupesPanel() {
  const groups = dupeGroups();
  if (!groups.length) return { none: true };
  const stores = [...new Set(groups.flat().map(a => a.store))].sort((x, y) => coll.compare(storeName(x), storeName(y)));
  const going = dupeRemovals(groups), bytes = going.reduce((t, a) => t + a.size, 0);
  return { count: tr(groups.length === 1 ? "1 product is downloaded from more than one store." : "{0} products are downloaded from more than one store.", groups.length.toLocaleString()),
    stores: stores.map(st => ({ value: st, label: storeName(st) })), going: going.length, goText: dupeGoText(going, bytes),
    groups: groups.map(g => {
      const k = g[0].stack_key, keep = dupeKeep.get(k);
      const twice = st => g.filter(a => a.store === st).length > 1;   // two from one store: which is which, by name
      // each copy to keep, as a radio button, and Keep all
      return { name: g[0].name, by: tr("by {0}", g[0].creator), radio: `dk-${g[0].id}`, stack: k,
        opts: [...g.map(a => ({ value: String(a.id), text: tr("Keep {0}", storeName(a.store)), twice: twice(a.store) ? a.name : "", size: sizeText(a.size), on: keep === a.id })),
               { value: "", text: tr("Keep all"), twice: "", size: null, on: keep == null || !g.some(a => a.id === keep) }] };
    }) };
}
// The button's words: how many copies go, and the room it frees.
function dupeGoText(going, bytes) {
  return going.length ? tr(going.length === 1 ? "Remove 1 copy ({1})" : "Remove {0} copies ({1})", going.length.toLocaleString(), sizeText(bytes))
                      : tr("Choose the copies to keep");
}
// Remove the copies not kept (their files deleted), once you say so.
async function removeDupes() {
  const going = dupeRemovals();
  if (!going.length) return;
  const bytes = going.reduce((t, a) => t + a.size, 0);
  if (!await ask(tr(going.length === 1 ? "Remove 1 copy, and delete its downloaded files ({1})?" : "Remove {0} copies, and delete their downloaded files ({1})?",
                    going.length.toLocaleString(), sizeText(bytes)) + "\n\n" +
                 going.map(a => `${a.name} (${storeName(a.store)})`).slice(0, 12).join("\n") + (going.length > 12 ? "\n..." : "") + "\n\n" +
                 tr("They're removed from your library, so syncing won't download them again, and the copy you keep stays. You can bring one back with Restore, under Removed in the Library."),
                 "Remove them", true)) return;
  const keys = [...new Set(going.map(a => a.tag_key))];
  const marked = await changeMarks(keys, "removed", true);   // first: a sync never brings them back
  if (!marked.ok) return;
  const r = await changeDeleted(going);
  dupeKeep.clear();
  if (!r.ok) { toast(r.data.error || "They were removed from your library, but their files couldn't be deleted just now."); return; }
  if (r.data.job) return afterQueuedJob(r, "delete-files", () => load().then(() => state.view === "space" && loadSpace()));
  if (state.view === "space") loadSpace();
  toast(tr(going.length === 1 ? "Removed 1 copy and deleted {1}." : "Removed {0} copies and deleted {1}.", going.length.toLocaleString(), sizeText(r.data.bytes)));
}
// Read Disk space's findings: the same files kept twice, and how much room that takes.
async function loadSpace() {
  let j;
  try { const r = await api("/api/space", { cache: "no-store" }); if (!r.ok) throw new Error(); j = await r.json(); }
  catch (e) { j = { groups: [], unchecked: 0, projects: 0, failed: true }; }
  mapSpace(j);
  if (state.view === "space") render();
}
function mapSpace(j) {   // (again after each reload of the downloads, whose ids are new)
  // each copy, matched to the download it's in: the same library folder, the same product folder
  const where = new Map(DATA.assets.map(a => [`${a.library || 0}\n${a.catalog_folder}`, a]));
  const of = new Map();
  let saving = 0, files = 0;
  for (const g of j.groups || []) {
    const here = g.copies.map(c => where.get(`${c.library}\n${c.folder}`)).filter(Boolean);
    if (here.length < 2) continue;
    saving += g.size * (here.length - 1); files++;
    for (const a of here) {
      const e = of.get(a.id) || { files: 0, bytes: 0, others: new Set() };
      e.files++; e.bytes += g.size;
      for (const o of here) if (o !== a) e.others.add(o.id);
      of.set(a.id, e);
    }
  }
  SPACE = { ...j, of, saving, files };
}
// Disk space's bar: how much room downloads take, and its chips.
function spaceBar() {
  const here = DATA.assets.filter(takesSpace), total = here.reduce((t, a) => t + a.size, 0);
  const unused = here.filter(a => !isLocal(a) && !(a.used_in || []).length);
  const notes = [];
  if (SPACE && SPACE.failed) notes.push({ text: "Couldn't look for copies just now." });
  else if (SPACE && SPACE.unchecked) notes.push({ check: true, text: tr(SPACE.unchecked === 1 ? "1 file hasn't been checked yet, so copies of it aren't shown."
                                                                                              : "{0} files haven't been checked yet, so copies of them aren't shown.",
                                                                       SPACE.unchecked.toLocaleString()) });
  if (state.space === "unused" && SPACE && !SPACE.projects)
    notes.push({ text: "Hoard hasn't found any Unity projects yet. Open a project with Hoard for Unity, or add one in Projects." });
  const said = here.length === 1 ? "1 download takes up {1}." : state.spaceSort === "size" ? "{0} downloads take up {1}, shown biggest first."
    : "{0} downloads take up {1}.";   // (biggest first unless another sort is chosen here)
  // (Same file kept twice: none while it's still looking; its count, and the room freeing them would make)
  return { said: tr(said, here.length.toLocaleString(), sizeText(total)), space: state.space,
    copies: !SPACE ? null : SPACE.files ? `${SPACE.of.size.toLocaleString()} · ${sizeText(SPACE.saving)} to free` : "0",
    dupes: dupeGroups().length.toLocaleString(), unused: unused.length.toLocaleString(),
    archived: here.filter(a => a.mark === "archived").length.toLocaleString(), notes, panel: state.space === "dupes" ? dupesPanel() : null };
}
/* Disk space at a glance (HoardUI.space, ui/SpaceOverview.svelte, issue #447): above the tiles, what takes the
   room by file type, store and creator, each drive, what could be freed and how it grew, from the downloads the tiles
   count, so the totals agree. */
// Each kind of file (CONTENT_KINDS), named as a group: what takes the room, by file type.
const kindNames = () => ({ unitypackage: tr("Unity packages"), substance: tr("Substance Painter projects"),
  pawpaint: tr("PawPaint projects"), blender: tr("Blender files"), model: tr("3D models"), layered: tr("Layered images"),
  picture: tr("Pictures"), archive: tr("Compressed files"), audio: tr("Sound files"), video: tr("Videos"),
  document: tr("Documents"), other: tr("Other files") });
const glanceOf = new WeakMap();   // a download: its figures (the downloads are read again, as new objects, when they change)
// A download as the overview counts it: its size, its files' bytes by kind, its store, creator, date and folder.
function glanceFigures(a) {
  let g = glanceOf.get(a);
  if (!g) {
    const kinds = {};
    for (const f of a.files || []) if (!f.missing && f.size > 0) { const k = kindOfFile(f.path); kinds[k] = (kinds[k] || 0) + f.size; }
    g = { size: a.size, kinds, store: storeName(a.store), creator: a.creator || tr("Unknown"), added: a.added, library: a.library || 0 };
    glanceOf.set(a, g);
  }
  return g;
}
// What could be freed, each with its size and a button that shows those downloads (the chips' own choices).
function glanceFreeable(here) {
  // The size downloads take together.
  const sum = list => list.reduce((t, a) => t + a.size, 0);
  // "1 download", "3 downloads".
  const downloads = n => tr(n === 1 ? "1 download" : "{0} downloads", n.toLocaleString());
  const groups = dupeGroups(), unused = here.filter(a => !isLocal(a) && !(a.used_in || []).length);
  const archived = here.filter(a => a.mark === "archived");
  const failed = !!(SPACE && SPACE.failed);   // (/api/space couldn't be read: nothing it would say is known)
  const projects = !SPACE || SPACE.projects;   // (with no Unity project found, every download is in none)
  return [
    { key: "copies", label: tr("Same file kept twice"), count: SPACE && !failed ? SPACE.of.size : 0,
      bytes: SPACE && !failed ? SPACE.saving : null,
      // (none found, while some files haven't been checked: not known yet, not none)
      detail: !SPACE ? tr("Looking for copies…") : failed ? tr("Couldn't look for copies just now.")
        : !SPACE.of.size && SPACE.unchecked ? tr("None found so far. Some files haven't been checked yet.") : !SPACE.of.size ? tr("None here.")
        : tr("In {0}: the space the extra copies take up", downloads(SPACE.of.size)) },
    { key: "dupes", label: tr("From more than one store"), count: groups.length,
      bytes: groups.reduce((t, g) => t + sum(g) - Math.max(...g.map(a => a.size)), 0),
      detail: !groups.length ? tr("None here.")
        : tr(groups.length === 1 ? "1 product, keeping the biggest copy of each" : "{0} products, keeping the biggest copy of each", groups.length.toLocaleString()) },
    { key: "unused", label: tr("Not in any Unity project"), count: projects && !failed ? unused.length : 0,
      bytes: failed ? null : projects ? sum(unused) : 0,
      detail: failed ? tr("Couldn't look for Unity projects just now.") : !projects ? tr("Hoard hasn't found any Unity projects yet.")
        : unused.length ? downloads(unused.length) : tr("None here.") },
    { key: "archived", label: tr("Archived"), count: archived.length, bytes: sum(archived),
      detail: archived.length ? downloads(archived.length) : tr("None here.") },
  ].map(f => ({ ...f, pressed: state.space === f.key }));
}
const glanceList = { assets: null, figures: [] };   // the downloads, as the overview counts them (glanceFigures)
let glanceKinds = null;   // the kinds of file, named (the page's language is set once)
// Draw the overview while Disk space is shown (and only then: its charts are built from every download).
function renderGlance() {
  const box = $("#spaceGlance");
  box.hidden = state.view !== "space";
  if (box.hidden || typeof HoardUI !== "object") return;
  const here = DATA.assets.filter(takesSpace);
  // the downloads' figures, made again only when the downloads are read again (not on every search or sort): the
  // overview redraws its charts only when they're new
  if (glanceList.assets !== DATA.assets) Object.assign(glanceList, { assets: DATA.assets, figures: here.map(glanceFigures) });
  glanceKinds = glanceKinds || Object.entries(kindNames());
  HoardUI.space.show(box, {
    downloads: glanceList.figures,
    kinds: glanceKinds,
    libraries: (DATA.libraries || []).map(l => ({ n: l.n, name: libText(l) })),
    drives: SPACE && !SPACE.failed ? SPACE.drives || [] : null,
    drivesFailed: !!(SPACE && SPACE.failed),
    freeable: glanceFreeable(here),
    open: UI.space_glance !== false,
    size: sizeText,
    onOpen: open => { uiSave({ space_glance: open }); renderGlance(); },
    onFree: key => { state.space = state.space === key ? "" : key; sel.ids.clear(); render(); },
  });
}
// A download's details: the files of it that are kept elsewhere too.
function spaceSection(a) {
  const e = copiesOf(a);
  if (!e) return null;
  return { head: tr(e.files === 1 ? "1 file is kept elsewhere too" : "{0} files are kept elsewhere too", e.files.toLocaleString()),
    size: sizeText(e.bytes),
    others: [...e.others].map(id => byId.get(id)).filter(Boolean).map(o => ({ name: o.name, id: o.id,
      where: storeName(o.store) + ((DATA.libraries || []).length > 1 ? `, ${libName(o.library || 0)}` : "") })) };
}


// Show a view (Hidden only once it's unlocked with the PIN).
async function showView(v) {
  if (v === "hidden" && !(DATA.privacy || {}).unlocked) {   // the same PIN as the Library's Hidden
    if (!(await unlockDialog())) return;
    await load();
    if (!(DATA.privacy || {}).unlocked) return;
  }
  // (Disk space starts biggest first, in a sort of its own: the one you chose is never changed, so it's there as you leave)
  if (v === "space" && state.view !== "space") { state.spaceSort = "size"; state.space = ""; SPACE = null; loadSpace(); }
  state.view = v; sel.ids.clear(); closeDetail(); render();
}
// Hidden locked itself again, nobody having used it for a while (shared.js, issue #248): out of view, details and all.
async function hiddenLocked() {
  const open = openId != null && byId.get(openId);
  if (open && open.mark === "hidden") closeDetail();
  if (state.view === "hidden") { state.view = "downloads"; sel.ids.clear(); }
  hideHidden(); toast("Hidden products locked again, since they hadn't been used for a while."); await load();
}

/* unlocking hidden items: setting, changing or resetting the PIN is the Library's */
let pinResolve = null;
// Ask for the PIN, resolving with whether it unlocked Hidden.
function unlockDialog() {
  return new Promise(resolve => {
    pinResolve = resolve;
    $("#pinInput").value = ""; $("#pinNote").textContent = "";
    $("#pinDialog").showModal();
    $("#pinInput").focus();
  });
}
// Close the PIN dialog, saying whether it unlocked.
function pinDone(ok) {
  if ($("#pinDialog").open) $("#pinDialog").close();
  const r = pinResolve; pinResolve = null;
  if (r) r(ok);
}
// Send the PIN typed.
async function pinSubmit() {
  const r = await apiPost("/api/unlock", { pin: $("#pinInput").value });
  if (!r.ok) { $("#pinNote").textContent = r.data.error || "That didn't work."; $("#pinInput").select(); return; }
  pinDone(true);
}







/* copies of one product (bought twice, in versions, or on two stores: hoard/library.py's stack_key) as one tile, as in
   the Library: its details list the others. Every copy shows while selecting, and in Disk space (each takes space). */
let stackSize = new Map();   // the first copy's id -> how many copies its tile stands for
// The downloads with each one's copies shown as one tile (counting them), unless copies aren't stacked.
function stacked(list) {
  stackSize = new Map();
  if (UI.stack === false || sel.on || state.view === "space") return list;
  const first = new Map(), out = [];
  for (const a of list) {
    const f = a.stack_key && first.get(a.stack_key);
    if (f) { stackSize.set(f.id, (stackSize.get(f.id) || 1) + 1); continue; }
    if (a.stack_key) first.set(a.stack_key, a);
    out.push(a);
  }
  return out;
}
// the other copies of a product: on another store by the same creator (also_in), or in its stack
let stackMembers = new Map();   // stack_key -> its copies (made with byId, in load)
// A download's copies: on other stores, and versions of it.
function otherCopies(a) {
  const ids = new Set(a.also_in.map(o => o.id));
  for (const o of (a.stack_key && stackMembers.get(a.stack_key)) || []) if (o.id !== a.id) ids.add(o.id);
  return [...ids].map(id => byId.get(id)).filter(Boolean);
}
// A download's tile: its picture, name, creator, store, size and marks.
// Downloads' file/status values for the same product tile used by the Library.
const slotHTML = a => {
  const n = stackSize.get(a.id) || 0, others = otherCopies(a), store = storeName(a.store);
  const also = [...new Set(others.filter(o => o.store !== a.store).map(o => storeName(o.store)))];
  const [status, statusKind] = a.away ? [tr("Drive not connected"), "bad"] : a.folder_gone ? [tr("Folder gone"), "bad"] : a.missing ? [tr("Missing files"), "bad"]
    : a.sync_gone ? [tr("Not in the sync folder any more"), "bad"] : hasUpdate(a) ? [tr("Update"), "upd"]   // (issue #388)
    : [tr(a.files.length === 1 ? "{0} file, {1}" : "{0} files, {1}", a.files.length, fmtSize(a.size)), ""];
  return productTile(a, { key: "id", id: a.id, current: a.id === openId, store: a.store.toLowerCase(), storeName: store, tags: setTags(a),
    src: a.thumb ? fileUrl(a.thumb, a.thumb_v) : "", type: a.types[0], count: n, others: others.map(o => o.store.toLowerCase()),
    description: [tr("{0}, by {1}, from {2}", a.name, a.creator, store), n > 1 && tr("{0} copies", n),
      also.length && tr("also from {0}", listed(also)), a.your_note && tr("has a note")],
    badges: [n > 1 && { kind: "count", text: `×${n}`, hidden: true }, hasUpdate(a) && { kind: "upd", text: tr("Update") },
      state.view === "space" && copiesOf(a) && { kind: "upd", text: tr("Copies") }],
    size: state.view === "space" ? fmtSize(a.size) : "", status, statusKind,
    added: shortDay(a.added || (a.modified && new Date(a.modified * 1000).toISOString())),
  });
};
// Draw the tiles (or why there are none), Local's folders' tiles first (folders: localFolderTiles's).
function renderGrid(list, folders = []) {
  const lead = HoardUI.localfolders.tiles(folders, tr), first = {};   // (Svelte's: ui/LocalFolderTile.svelte)
  (cards = cards || lazyCards(grid)).show(lead ? [first, ...list] : list, a => a === first ? lead : slotHTML(a));

  const empty = $("#empty");   // (why there are none: ui/GridEmpty.svelte)
  if (DATA.error) {
    HoardUI.lists.show(empty, "empty", { kind: "error", title: "Can't reach your downloads", text: DATA.error });
  } else if (!DATA.assets.length) {   // (where it looked, and what it found there)
    const st = DATA.status || { stores: {}, elsewhere: [] };
    HoardUI.lists.show(empty, "empty", { kind: "downloads", boxes: heapBoxes(), heap: drawHeapIn, root: DATA.root, found: Object.values(st.stores).some(i => i.found),
      rows: Object.entries(st.stores).map(([s, i]) => ({ store: storeName(s), found: !!i.found, assets: i.assets, manifest: i.manifest })), other: st.elsewhere });
  } else if (!list.length && !filtersActive() && state.view === "space") {
    const unchecked = SPACE && SPACE.unchecked;   // (some files not checked yet: no copies found so far, not none)
    HoardUI.lists.show(empty, "empty", { kind: "title",
      title: { copies: unchecked ? "No copies found so far" : "No file is kept twice", unused: "Every download is in a Unity project" }[state.space] || "Nothing here",
      note: state.space === "copies" && unchecked ? "Some files haven't been checked yet. Check now to include them too." : "" });
  } else if (!list.length && !filtersActive()) {
    HoardUI.lists.show(empty, "empty", { kind: "title", title: { updates: "Nothing to update", archive: "Nothing archived is downloaded", removed: "Nothing removed is downloaded",
                                                                 hidden: "Nothing hidden is downloaded" }[state.view] || "Nothing here",
      note: state.view === "downloads" ? "Everything downloaded is archived, removed or hidden in the Library." : "" });
  } else if (!list.length) {
    HoardUI.lists.show(empty, "empty", { kind: "nomatch", title: "Nothing in your downloads matches that" });
  }
  empty.hidden = list.length > 0 || folders.length > 0 || (inSets() && !DATA.error && DATA.assets.length > 0);   // (Sets says what it has)
}

// The filters for the downloads shown: tags, file types, library folders and creators.
function renderFacets(list) {
  renderTagFacets(list);

  const typeCounts = countBy(list, "types");
  for (const t of state.types) if (!typeCounts.has(t)) typeCounts.set(t, 0);
  HoardUI.lists.show($("#types"), "chips", [...typeCounts].sort((x, y) => y[1] - x[1] || coll.compare(x[0], y[0])).map(([t, n]) =>
    ({ data: { "data-type": t }, on: state.types.has(t), label: "." + t, n })), tr);

  const wish = openWish(), creatorCounts = wish ? wishCreators(wish) : new Map();   // (a wishlist open: its products' creators)
  if (!wish) for (const a of DATA.assets) if (matches(a, "creator")) creatorCounts.set(a.creator, (creatorCounts.get(a.creator) || 0) + 1);
  if (state.creator && !creatorCounts.has(state.creator)) creatorCounts.set(state.creator, 0);
  const f = norm(state.creatorFind);
  HoardUI.lists.show($("#creators"), "creators", [...creatorCounts].filter(([c]) => !f || norm(c).includes(f))
    .sort((x, y) => coll.compare(x[0], y[0])).map(([c, n]) => ({ name: c, on: state.creator === c, n })), tr);

  const total = DATA.assets.reduce((s, a) => s + a.size, 0);
  const missing = DATA.assets.reduce((s, a) => s + a.missing, 0);
  const gone = DATA.gone || 0;   // downloaded before, every file since deleted from disk (issue #24)
  renderIntegrity();
  $("#totals").textContent = [
    DATA.assets.length && tr(DATA.assets.length === 1 ? "1 thing, {1} on disk." : "{0} things, {1} on disk.", DATA.assets.length, fmtSize(total)),
    DATA.assets.length && missing && tr(missing === 1 ? "1 file missing." : "{0} files missing.", missing),
    gone && tr(gone === 1 ? "1 download was deleted from disk, so it isn't shown here. You can download it again from the library."
                          : "{0} downloads were deleted from disk, so they aren't shown here. You can download them again from the library.", gone),
  ].filter(Boolean).join(" ");
}

/* issue #83: when the downloads were last checked to be as Hoard downloaded them, and what that found */
function renderIntegrity() {
  const v = DATA.integrity || {}, el = $("#integrity");   // (ui/Integrity.svelte)
  if (!el || !DATA.assets.length) { if (el) HoardUI.lists.show(el, "integrity", null); return; }
  const every = { 6: "every 6 hours", 12: "every 12 hours", 24: "every day", 168: "every week", 720: "every month" }[v.every_hours];
  const when = !v.checked ? tr("Not checked yet.") : !v.complete ? tr("Checked {0} (stopped part way).", ago(v.checked))
    : tr("Checked {0}:", ago(v.checked));
  const done = v.checked && v.complete, bad = done && (v.changed || v.missing || v.data_changed);
  // (Disk space's own note on files not checked yet has the same Check now: one is enough)
  const offered = state.view === "space" && SPACE && !SPACE.failed && SPACE.unchecked;
  HoardUI.lists.show(el, "integrity", { when, warn: bad ? { summary: v.summary, listed: !!v.listed } : null, summary: done && !bad ? v.summary : null,
    every: every ? tr("Hoard checks {0} as part of its routine check (Settings).", tr(every)) : tr("Hoard checks only when you ask (Settings)."), check: !offered }, tr);
}
// Issue #231: the files the last check found changed or missing, each with what can be done about it: a change kept as
// it is (it's fine from then on), a missing file forgotten (and left out of its product's downloads), either
// downloaded again (a changed one kept in _Previous versions first), or shown in its folder
const CHECK = { list: [], hidden: 0, more: 0 };
// Open what the last integrity check found, each file to deal with.
async function openCheck() {
  const r = await api("/api/integrity", { cache: "no-store" });
  if (!r.ok) { toast(tr("That can't be done.")); return; }
  const v = await r.json();
  Object.assign(CHECK, { list: v.problems || [], hidden: v.hidden_left_out || 0, more: v.more || 0 });
  $("#checkWhen").textContent = v.checked ? tr("Checked {0}.", ago(v.checked)) + (CHECK.hidden ? " " +
    tr("Hidden items are left out while your hidden library is locked.") : "") : "";
  drawCheck();
  if (!$("#checkDialog").open) $("#checkDialog").showModal();
}
// Draw what the check found, by product, each with Keep, Forget and Download again.
function drawCheck() {
  const by = new Map();
  CHECK.list.forEach((x, i) => { const k = `${x.store}:${x.name}`; if (!by.has(k)) by.set(k, []); by.get(k).push([x, i]); });
  HoardUI.lists.show($("#checkList"), "check", { more: CHECK.more, groups: [...by.values()].map(xs => ({ store: xs[0][0].store, name: xs[0][0].name,
    files: xs.map(([x, i]) => ({ path: x.path, changed: x.kind === "changed", i })) })) }, tr);   // (a missing file: nothing there to show, issue #259)
  $("#checkKeepAll").hidden = !CHECK.list.some(x => x.kind === "changed");
  $("#checkAgainAll").hidden = CHECK.list.length < 2;
}
// Deal with files the check found (forgetting them once you say so).
async function resolveCheck(action, list) {
  if (action === "forget" && !await ask(tr(list.length === 1 ? "Forget {0}? Hoard will stop looking for it and leave it out of that product's downloads from now on."
      : "Forget these {0} files? Hoard will stop looking for them and leave them out of their products' downloads from now on.",
      list.length === 1 ? list[0].path : list.length), tr("Forget"))) return;
  const r = await apiPost("/api/integrity/resolve", { action, problems: list });
  if (!r.ok) { toast(r.data.error || tr("That can't be done.")); return; }
  if (action === "show") return;
  if (r.data.failed && r.data.failed.length) toast(r.data.failed[0].error);
  else if (action === "again") toast(r.data.started === "queued" ? tr("Downloading them again once what's running now is done.")
    : tr("Downloading them again. Follow it in Tasks."));
  await openCheck();
  load();
}

// Start an integrity check of the downloads.
async function checkDownloads() {
  const r = await apiPost("/api/verify");
  if (!r.ok) { toast(r.data.error || "The check didn't start."); return; }
  if (queuedToast(r)) return;
  toast("Checking your downloads. Follow it in Tasks.");
}


// The status line: what's searched and filtered (each to clear), and how many things are shown.
function renderStatus(list) {
  const total = DATA.assets.filter(inView).length;   // this view: Downloads, Archive, ...
  const pills = [];
  if (state.q) pills.push(["q", "", `Search`, state.q]);
  if (state.store && !inSets()) pills.push(["store", "", "Store", storeName(state.store)]);   // (Sets says where you are)
  if (state.lib !== "") pills.push(["lib", "", "Folder", libName(state.lib)]);
  if (state.source) pills.push(["source", "", "Where it's from", tr(LOCAL_SOURCES[state.source] || "")]);
  if (state.group !== null) pills.push(["group", "", "Folder", state.group || tr("Not in a folder")]);
  if (state.creator) pills.push(["creator", "", "Creator", state.creator]);
  for (const t of state.tags) pills.push(["tag", t, "Tag", t]);
  for (const t of state.types) pills.push(["type", t, "Type", "." + t]);
  if (state.ptype) pills.push(["ptype", "", "Product type", tr(PRODUCT_TYPES[state.ptype] || state.ptype)]);
  // Local, from the bar, is a place of its own: the bar says so, and so do the heading and the window's title
  const local = state.store === "Local";
  markBar(local ? "/downloads#store=Local" : "/downloads");
  document.title = local ? tr("Hoard: Local") : tr("Hoard: Downloads");
  $("#count").hidden = !total || (inSets() && !!state.set);   // (a set open has its own heading)
  // how many are shown (of how many), and what's searched and filtered, each a pill to clear it (ui/GridCount.svelte,
  // ui/StatusPills.svelte)
  HoardUI.lists.show($("#count"), "count", inSets() ? { text: setsCountText() } : local && pills.length === 1 && state.view === "downloads"
    ? { text: tr(list.length === 1 ? "1 package of your own" : "{0} packages of your own", list.length) }
    : filtersActive() ? { of: list.length, total }
    : { total, where: { archive: "archived", removed: "removed", hidden: "hidden" }[state.view] || "on disk",
        size: state.view === "space" ? sizeText(list.reduce((t, a) => t + a.size, 0)) : "" }, tr);
  HoardUI.lists.show($("#status"), "status", pills.map(([k, v, label, text]) => ({ k, v, label, text })), tr);
}

// Put the search box, store tabs, library folders and sort as the state says.
function syncControls() {
  const q = $("#q"); if (!qTimer && q.value !== state.q) q.value = state.q;   // (never over what's typed and waiting)
  renderDrives();
  // a store's tab only when there's something of it in this view (Downloads, Archive...), or it's the one you chose
  // (the Local link in the bar, with nothing in Local yet)
  const here = DATA.assets.filter(inView), have = {};
  for (const a of here) have[a.store] = (have[a.store] || 0) + 1;
  have.Sets = (DATA.sets || []).length || 0.5;   // (Sets is always there: its count is how many sets)
  for (const b of $("#storeSeg").querySelectorAll("[data-store]")) {   // Everything: every store, on every drive
    b.hidden = b.dataset.store !== "" && !have[b.dataset.store] && b.dataset.store !== state.store;
    const n = (b.dataset.store === "" ? here.length : Math.floor(have[b.dataset.store] || 0)).toLocaleString();   // as in the Library
    if (b.lastChild.textContent !== n) b.lastChild.textContent = n;
    b.setAttribute("aria-checked", String(b.dataset.store === state.store && (b.dataset.store !== "" || state.lib === "")));
  }
  for (const b of $("#drives").querySelectorAll("[data-lib]")) b.setAttribute("aria-checked", String(b.dataset.lib === state.lib));
  for (const b of $("#drives").querySelectorAll("[data-source]")) b.setAttribute("aria-checked", String(b.dataset.source === state.source));
  // the stores you have downloads from, for Everything's glow
  setGlow(inSets() ? "" : state.store.toLowerCase(), GLOW_COLORS.filter(s => DATA.assets.some(a => a.store.toLowerCase() === s)));
  $("#sort").value = sortShown();
}

/* ---------- detail */
function showDetail(a, focus = true) {
  openId = a.id;
  markCurrent(`.slot[data-id="${a.id}"]`);
  const sections = {
    usedIn: (a.used_in || []).length && featureOn("projects") ? tr("Used in {0}.", listed(a.used_in)) : "",
    others: otherCopies(a).map(o => ({ id: o.id, text: tr(o.store === a.store ? (o.creator !== a.creator ? "You have another copy of this (by {1})." : "You have another copy of this.")
                                                     : (o.creator !== a.creator ? "You also have this from {0} (by {1})." : "You also have this from {0}."),
                                       storeName(o.store), o.creator) })),
    folder: a.folder, manifest: !(a.away || a.folder_gone || a.linked), local: isLocal(a) ? localSection(a) : null, size: fmtSize(a.size), away: !!a.away, storeName: storeName(a.store),
    files: a.files.map(f => ({ path: f.path, missing: !!f.missing, size: f.missing ? "" : fmtSize(f.size), full: a.folder + "/" + f.path,
      code: f.code ? codeWords(f.code, f.code.loose).join(" ") : "", inside: !f.missing && canLookInside(f.path) })),
    leftOut: leftOutSection(a), space: spaceSection(a), update: updateSection(a), needs: needsSection(a),
    library: librarySection(a), note: noteModel(a), tags: tagModel(a), sets: setsModel(a), previous: previousSection(a),
    path: a.abs_folder,
  };
  saveHash();   // (first: the step left behind keeps the page's place as it was, for Back to return to, issue #329)
  renderProductDetail(a, { store: a.store.toLowerCase(), storeName: storeName(a.store),
    storeUrl: a.source ? storeUrl(a.source, a.page) : storeUrl(a.store, a.url),   // (a Local product's own page, #416)
    pageName: a.source ? LOCAL_SOURCES[a.source] : "",
    copyUrl: a.public,   // (its public page: never the purchase's own link Open on the store opens)
    extra: a.variants, src: a.thumb ? fileUrl(a.thumb, a.thumb_v) : "", type: a.types[0],
    facts: [["Files", a.files.length], ["Size", fmtSize(a.size)], ["Added", shortDay(a.added) || "—"], ["Projects", (a.used_in || []).length]],
  }, { part: "downloads", m: sections }, focus);
}
// Close the details, focusing the tile they were for.
function closeDetail() {
  if (openId == null) return;
  const back = grid.querySelector(`[data-id="${openId}"]`) || lastFocus;
  keepTileInPlace(back && back.closest("#grid") ? back : null, () => {   // (its tile stays where it is on screen: #329)
    detail.classList.remove("open"); document.body.classList.remove("panel-open"); $("#scrim").hidden = true;
  });
  openId = null;
  markCurrent(null);
  glowBack(back);
  if (back) back.focus({ preventScroll: true });
  saveHash();
}
// Show a downloaded file or folder in the system's file manager.
async function reveal(path) {
  try {
    const r = await api("/api/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path }) });
    const j = await r.json();
    toast(r.ok ? tr("Opened in {0}", tr(j.opened_in)) : j.error);
  } catch (e) { toast("Couldn't reach the library server."); }
}
// Copy the open download's folder's path.
async function copyPath() {
  const text = byId.get(openId).abs_folder;
  try { await navigator.clipboard.writeText(text); }
  catch (e) {
    const sel = getSelection(); const range = document.createRange();
    range.selectNodeContents($("#absPath")); sel.removeAllRanges(); sel.addRange(range);
    document.execCommand("copy"); sel.removeAllRanges();
  }
  toast("Path copied");
}

/* ---------- Look inside: what a .unitypackage or .zip holds, read without extracting it (hoard/packages.py) */
const canLookInside = name => /\.(unitypackage|zip)$/i.test(name);
let INSIDE = null;   // what's shown: {id, kind, items | files + packages, nodes: folders drawn when opened}
// A folder of Look inside's tree not drawn yet, by its element: what it holds (its tree node and its package's number).
// Kept here, not written on the page and read back from it, so nothing from the page decides what's drawn.
let INSIDE_HELD = new WeakMap();
// Each folder just drawn (marked data-node, or a package's data-pkg-node), in the order insideFolder and insidePackage
// gave them (INSIDE.nodes): what each holds, kept with it (INSIDE_HELD).
function holdNodes(root) {
  const marked = root.querySelectorAll("[data-node]:not([data-held]), [data-pkg-node]:not([data-held])");
  marked.forEach((el, i) => { if (INSIDE.nodes[i]) INSIDE_HELD.set(el, INSIDE.nodes[i]); el.setAttribute("data-held", ""); });
  INSIDE.nodes = [];
}
// Open Look inside, or close it (open: which; else the other way).
function openInside(open) {
  const w = $("#insideWin"), show = open ?? w.hidden;
  w.hidden = !show;
  if (!show) { leaveInside(); HoardUI.inside.clear($("#insideBody")); }
}
// Let go of the file that's looked inside, and what's still being read of it.
function leaveInside() {
  if (INSIDE) INSIDE.look.stop();
  INSIDE = null;
}
// Look inside a package or .zip: read what's in it, and show it.
async function lookInside(path) {
  const body = $("#insideBody"), name = path.split("/").pop();
  leaveInside();
  HoardUI.inside.clear(body);
  HoardUI.inside.render(body, { name, say: { cls: "sum", text: tr("Reading it. A large package takes a few seconds.") } }, tr);
  openInside(true);
  const r = await apiPost("/api/look-inside", { path });
  if (!$("#insideWin").hidden && body.querySelector(".file-name") && body.querySelector(".file-name").textContent === name) {
    if (!r.ok || r.data.error) {
      HoardUI.inside.render(body, { name, say: { cls: "note", text: tr((r.data && r.data.error) || "That file couldn't be read.") } }, tr);
      return;
    }
    INSIDE = { ...r.data, name, path, nodes: [], pick: new Map(), images: true };   // pick: what's chosen to take out, and how many files each is
    INSIDE.look = HoardUI.inside.looker({ path, id: r.data.id, post: apiPost, address: file => keyed(`/inside/${encodeURIComponent(r.data.id)}/${encodeURIComponent(file)}`) });
    INSIDE.mats = (r.data.kind === "zip" ? r.data.packages.map(p => p.items) : [r.data.items]).map(items => items.filter(i => i.size != null && /\.mat$/i.test(i.path)));
    drawInside();
  }
}
// a package's assets as folders (each drawn when it's opened, so a package of thousands opens at once)
function insideTree(items) {
  const root = { dirs: new Map(), files: [], count: 0, size: 0, path: "" };
  for (const it of items) {
    const parts = it.path.split("/");
    let node = root;
    for (const part of parts.slice(0, it.size == null ? parts.length : -1)) {
      if (!node.dirs.has(part)) node.dirs.set(part, { dirs: new Map(), files: [], count: 0, size: 0, path: (node.path ? node.path + "/" : "") + part });
      node = node.dirs.get(part);
    }
    if (it.size != null) node.files.push({ ...it, name: parts[parts.length - 1] });
  }
  (function total(n) {
    for (const d of n.dirs.values()) { total(d); n.count += d.count; n.size += d.size; }
    n.count += n.files.length; n.size += n.files.reduce((t, f) => t + f.size, 0);
  })(root);
  return root;
}
// The images Hoard can make a picture of (hoard/insides.py).
const SHOWS_IMAGE = /\.(png|jpe?g|gif|webp|bmp|tga|psd)$/i;
// A file's preview in Look inside: Unity's picture of it (src), or what to ask for to have one of an image (ask: real,
// when Unity's is there but small), or its type (ext). A prefab says which it is, to read what's in it.
function previewImg(it, n) {
  const image = SHOWS_IMAGE.test(it.path) ? `p:${n}:${it.guid}` : "";
  return { ...(it.preview ? { src: keyed(`/inside/${encodeURIComponent(INSIDE.id)}/${encodeURIComponent(n)}-${encodeURIComponent(it.guid)}.png`), real: image }
    : { ext: extOf(it.path), ask: image }), prefab: /\.prefab$/i.test(it.path) && it.size != null ? { n, guid: it.guid } : null };
}
// One folder's contents, as Look inside's parts (ui/InsideBlocks.svelte): its folders (closed), then its files.
function insideFolder(node, n) {
  const dirs = [...node.dirs.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  return [{ list: { items: [...dirs.map(([name, d]) => {
    INSIDE.nodes.push({ node: d, n });   // (kept with its element once it's drawn: holdNodes)
    return { dir: name, pick: pickBox(`d:${n}:${d.path}`, d.count, name),
             n: tr(d.count === 1 ? "{0} file, {1}" : "{0} files, {1}", d.count.toLocaleString(), sizeText(d.size)) };
  }), ...node.files.sort((a, b) => a.name.localeCompare(b.name)).map(f =>
    ({ f: true, pick: pickBox(`p:${n}:${f.path}`, 1, f.name), ...previewImg(f, n), name: f.name, code: codeTag(f), size: sizeText(f.size) }))] } }];
}
// What's in a package, as a tree of folders, with how many files and their size.
function insidePackage(items, n, open) {
  const tree = insideTree(items);
  if (!tree.count) return [{ sum: tr("No files in it.") }];
  const sum = { sum: tr(tree.count === 1 ? "{0} file, {1}" : "{0} files, {1}", tree.count.toLocaleString(), sizeText(tree.size)) };
  return [sum, ...(open ? insideFolder(tree, n) : (INSIDE.nodes.push({ node: tree, n }), [{ slot: true }]))];
}
// What to ask for to have a picture of an image that's loose in a .zip ("" for any other file).
const zipImage = f => SHOWS_IMAGE.test(f.name) && !f.locked ? `z:${f.name}` : "";
// A file's type, to show where it has no picture.
const extOf = name => { const ext = name.split(".").pop(); return ext.length <= 6 ? ext : ""; };
// searching: every file whose path has these words, wherever it is (with Only code, only scripts and plugins)
function insideFound(q, onlyCode = false) {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean), found = [];
  // Note the files in a package that have every word searched for.
  const look = (items, n, where) => {
    for (const it of items) if ((it.size != null || it.code) && (!onlyCode || it.code) && words.every(w => it.path.toLowerCase().includes(w))) found.push({ ...it, n, where });
  };
  if (INSIDE.kind === "zip") INSIDE.packages.forEach((p, n) => look(p.items, n, p.name));
  else look(INSIDE.items, 0, "");
  if (INSIDE.kind === "zip")
    for (const f of INSIDE.files) if ((!onlyCode || f.code) && words.every(w => f.name.toLowerCase().includes(w))) found.push({ path: f.name, name: f.name, locked: f.locked, size: f.size, zip: true, code: f.code, editor: f.editor });
  if (!found.length) return [{ sum: tr(onlyCode && !words.length ? "No scripts or DLLs." : "Nothing in it matches.") }];
  return [{ sum: tr(found.length === 1 ? "{0} file matches." : "{0} files match.", found.length.toLocaleString()) },
    { list: { cls: "found", items: found.slice(0, 500).map(f => ({ f: true, pick: pickBox(f.zip ? `z:${f.path}` : `${f.size == null ? "d" : "p"}:${f.n}:${f.path}`, 1, f.path),
      ...(f.zip ? { ask: zipImage(f), ext: "zip" } : previewImg(f, f.n)), name: f.path, code: codeTag(f), where: f.where || "", size: f.size == null ? "" : sizeText(f.size) })) } },
    ...(found.length > 500 ? [{ more: tr("Showing the first 500. Add more words to your search to narrow it down.") }] : [])];
}
/* What code a package holds (issue #303): its scripts and plugins, which of them run in the editor, which are a tool's
   Hoard knows by their GUIDs (so the rest stands out), and where the rest goes. It's information, not a verdict. */
const CODE_KINDS = { script: "Script", plugin: "DLL" };
// What each kind is, said when you point at its mark.
const CODE_SAYS = { script: "A script: Unity compiles it when it's imported.", plugin: "A DLL or plugin: Unity loads it when it's imported." };
// A file's mark in Look inside, when it's a script or a plugin (else null).
function codeTag(it) {
  if (!it.code) return null;
  const what = [tr(CODE_SAYS[it.code]),
                it.editor && tr("It runs in the editor."), it.tool && tr("It's {0}'s.", it.tool)].filter(Boolean).join(" ");
  return { cls: `codetag${it.editor ? " ed" : ""}${it.tool ? " known" : ""}`, title: what, kind: tr(CODE_KINDS[it.code]),
           editor: it.editor ? tr("Editor") : "", tool: it.tool || "" };
}
// The code in a package (or all of a .zip's), in words: one sentence each.
function codeWords(c, loose) {
  const n = c ? c.scripts + c.plugins : 0, l = loose ? (loose.scripts || 0) + (loose.plugins || 0) : 0;
  if (!n && !l) return [tr("No scripts or DLLs.")];
  // How many scripts and plugins, in words.
  const count = x => [x.scripts && tr(x.scripts === 1 ? "1 script" : "{0} scripts", x.scripts),
                      x.plugins && tr(x.plugins === 1 ? "1 DLL or plugin" : "{0} DLLs or plugins", x.plugins)].filter(Boolean);
  const out = [];
  if (n) {
    out.push(tr("Code that Unity runs once it's imported: {0}.", listed(count(c))));
    if (c.editor) out.push(tr(c.editor === 1 ? "1 of them runs in the editor." : "{0} of them run in the editor.", c.editor));
    const tools = Object.entries(c.tools || {}), theirs = tools.reduce((t, [, k]) => t + k, 0);
    if (tools.length) out.push(tr("{0} from tools Hoard knows: {1}.", theirs, listed(tools.map(([t]) => t))));
    if (n > theirs && (c.folders || []).length) out.push(tr("The rest goes in {0}.", listed(c.folders)));
  }
  if (l) out.push(tr("Loose in the zip, outside its packages: {0}.", listed(count(loose))));
  return out;
}
// Look inside's code: what a package holds, with Only code to list just that.
function insideCode(I) {
  const all = I.kind === "zip" ? I.packages.reduce((t, p) => {
    const c = p.code || {};
    for (const k of ["scripts", "plugins", "editor"]) t[k] += c[k] || 0;
    for (const [tool, k] of Object.entries(c.tools || {})) t.tools[tool] = (t.tools[tool] || 0) + k;
    for (const f of c.folders || []) if (!t.folders.includes(f) && t.folders.length < 8) t.folders.push(f);
    return t;
  }, { scripts: 0, plugins: 0, editor: 0, tools: {}, folders: [] }) : I.code;
  if (!all) return { code: "", hasCode: false };   // cached before code summaries: read again next time
  const any = all.scripts + all.plugins + ((I.loose || {}).scripts || 0) + ((I.loose || {}).plugins || 0);
  return { code: codeWords(all, I.loose).join(" "), hasCode: !!any };
}
// Draw Look inside: the package (or each in the .zip), or the files matching what's searched for.
function drawInside(q = "") {
  const I = INSIDE, body = $("#insideBody");
  I.nodes = [];
  let tree;
  if (q.trim() || I.onlyCode) tree = insideFound(q, !!I.onlyCode);
  else if (I.kind === "zip") {
    const total = I.files.reduce((t, f) => t + f.size, 0), pictured = I.files.some(f => zipImage(f));
    tree = [{ sum: tr(I.files.length === 1 ? "This zip holds {0} file, {1}." : "This zip holds {0} files, {1}.", I.files.length.toLocaleString(), sizeText(total)) + " " +
      (I.packages.length ? tr(I.packages.length === 1 ? "One of them is a Unity package. Open it to see what's inside." : "{0} of them are Unity packages. Open one to see what's inside.", I.packages.length) : "") },
      ...(I.files.some(f => f.locked) ? [{ note: tr("This zip is locked with a password. The store page usually says what it is.") }] : []),
      ...I.packages.map((p, n) => ({ fold: { cls: "pkg", open: I.packages.length === 1, n, own: true, summary: p.name,
        blocks: p.error ? [{ note: tr(p.error) }] : insidePackage(p.items, n, false) } })),
      { fold: { summary: tr("Every file in the zip"), blocks: [{ list: { cls: "zipfiles", items: I.files.map(f =>
        ({ f: pictured, ask: zipImage(f), ext: extOf(f.name), pick: pickBox(`z:${f.name}`, 1, f.name), name: f.name, code: codeTag(f), size: sizeText(f.size) })) } },
        ...(I.more ? [{ more: tr("And {0} more.", I.more.toLocaleString()) }] : [])] } }];
  } else tree = insidePackage(I.items, 0, true);
  HoardUI.inside.render(body, { name: I.name, query: q, onlyCode: !!I.onlyCode, ...insideCode(I), ...insideBar(), look: I.look,
    controls: I.kind !== "zip" || !!I.files.length, tree }, tr);
  holdNodes(body);
  for (const d of body.querySelectorAll("details.pkg[open]")) fillPackage(d);
}
// Extract: what's chosen (a file "p:<package>:<path>", a folder and everything in it "d:...", a zip's file "z:<name>")
// taken out into a folder of its own in Hoard Edits (hoard/packages.py, extract), which opens when it's done
function pickedUnder(key) {   // in a folder that's chosen (so chosen with it)
  const [kind, n, ...rest] = key.split(":"), path = rest.join(":");
  return kind !== "z" && [...INSIDE.pick.keys()].some(k => k !== key && k.startsWith(`d:${n}:`) && path.startsWith(k.slice(`d:${n}:`.length) + "/"));
}
// A file's or folder's tick, to take it out (one in a folder ticked is ticked with it).
function pickBox(key, count, name) {
  const under = pickedUnder(key), on = under || INSIDE.pick.has(key);
  return { key, count, on, under, label: tr("Choose {0}", name) };
}
// Selection and extraction progress for Svelte; the lazy file tree stays mounted when only these change.
function insideBar() {
  return { chosen: [...INSIDE.pick.values()].reduce((total, count) => total + count, 0),
    packaged: INSIDE.kind !== "zip" || !!INSIDE.packages.length, busy: !!INSIDE.busy, metas: !!INSIDE.metas,
    images: INSIDE.mats.some(m => m.length) ? { on: INSIDE.images, said: INSIDE.images ? imagesSaid() : "" } : null };
}
// Is a file of a package chosen: itself, or a folder it's in?
const isPicked = (n, path) => INSIDE.pick.has(`p:${n}:${path}`) || pickedUnder(`p:${n}:${path}`);
// What comes along with the materials chosen: how many images, and how big; and how many of theirs aren't in it. (Which
// images each uses is read the first time a material is chosen.)
function imagesSaid() {
  const I = INSIDE, mats = I.mats.flatMap((held, n) => held.filter(m => isPicked(n, m.path)).map(m => ({ n, guid: m.guid })));
  if (!mats.length) return "";
  if (!I.uses) {
    I.uses = {};
    apiPost("/api/look-inside/uses", { path: I.path }).then(r => {
      if (r.ok) I.uses = r.data.uses;
      if (INSIDE === I) HoardUI.inside.bar($("#insideBody"), insideBar());
    });
    return "";
  }
  I.byGuid ||= (I.kind === "zip" ? I.packages.map(p => p.items) : [I.items]).map(items => new Map(items.map(i => [i.guid, i])));
  const more = new Map();
  let missing = 0;
  for (const { n, guid } of mats) {
    const uses = (I.uses[n] || {})[guid] || { images: [], missing: 0 };
    missing += uses.missing;
    for (const g of uses.images) { const it = I.byGuid[n].get(g); if (it && !isPicked(n, it.path)) more.set(`${n}:${g}`, it.size); }
  }
  const size = [...more.values()].reduce((t, s) => t + s, 0);
  return [more.size && tr(more.size === 1 ? "{0} more, {1}." : "{0} more, {1} in all.", more.size.toLocaleString(), sizeText(size)),
    missing && tr("Some of the images they use aren't in this download.")].filter(Boolean).join(" ");
}
// Note a tick: a folder's brings everything in it, no longer chosen on its own.
function pickChanged(box) {
  const key = box.dataset.pick;
  if (box.checked) INSIDE.pick.set(key, Number(box.dataset.count)); else INSIDE.pick.delete(key);   // (an empty folder: 0)
  if (key.startsWith("d:")) {   // a folder: what's in it comes with it (and is no longer chosen on its own)
    const n = key.split(":")[1], under = key.slice(`d:${n}:`.length) + "/";
    for (const k of [...INSIDE.pick.keys()]) if (/^[pd]:/.test(k) && k.split(":")[1] === n && k.slice(`d:${n}:`.length).startsWith(under)) INSIDE.pick.delete(k);
    const d = box.closest("details");
    for (const b of d.querySelectorAll("input.pick")) {
      if (b === box) continue;
      INSIDE.pick.delete(b.dataset.pick);
      b.checked = box.checked; b.disabled = box.checked;
    }
  }
  HoardUI.inside.bar($("#insideBody"), insideBar());
}
// Take what's ticked out of the package (or all of it) into a folder, then open it.
async function extractInside(what) {
  const I = INSIDE, picks = what === "all" ? ["all"] : [...I.pick.keys()];
  if (!picks.length || I.busy) return;
  // Draw Look inside's bar again.
  const redraw = () => { if (INSIDE === I) HoardUI.inside.bar($("#insideBody"), insideBar()); };
  I.busy = true;
  redraw();
  const r = await apiPost("/api/look-inside/extract", { path: I.path, picks, metas: !!I.metas, images: !!I.images, open: true });
  I.busy = false;
  redraw();   // (only while it's still this file's window: closed, or another file opened, it just says how it went)
  if (!r.ok) {   // (with what was left out, and why, when nothing could be: issue #174)
    const why = (r.data.skipped || [])[0];
    toast(tr(r.data.error || "Those files couldn't be taken out.") + (why ? ` ${why.name} (${tr(why.why)})` : ""));
    return;
  }
  toast(tr(r.data.files === 1 ? "Took 1 file out, into {1}." : "Took {0} files out, into {1}.", r.data.files.toLocaleString(), r.data.folder) +
    (r.data.skipped.length ? " " + tr(r.data.skipped.length === 1 ? "1 file was left out: {0}." : "{0} files were left out.",
      r.data.skipped.length === 1 ? `${r.data.skipped[0].name} (${tr(r.data.skipped[0].why)})` : r.data.skipped.length) : ""));
}
// Fill a folder of the package's tree, the first time it's opened.
function fillPackage(d) {
  const slot = d.querySelector("[data-pkg-node]"), held = slot && INSIDE_HELD.get(slot);
  if (held && !slot.childElementCount) { INSIDE.nodes = []; HoardUI.inside.folder($("#insideBody"), slot, insideFolder(held.node, held.n), INSIDE.look, tr); holdNodes(slot); }
}
// Look inside's window, its search, ticks and buttons.
function wireInside() {
  makeWindow($("#insideWin"));
  WINDOWS.insideWin = () => openInside(false);
  const w = $("#insideWin");
  viewListen("downloads", w, "toggle", e => {   // a folder, or a package in a zip, is drawn as it's opened
    const d = e.target;
    if (!INSIDE || !d.open) return;
    const held = INSIDE_HELD.get(d);
    if (held && d.matches("[data-node]") && d.childElementCount === 1) {
      INSIDE.nodes = [];
      HoardUI.inside.folder($("#insideBody"), d, insideFolder(held.node, held.n), INSIDE.look, tr);
      holdNodes(d);
    } else if (d.classList.contains("pkg")) fillPackage(d);
  }, true);
  viewListen("downloads", w, "change", e => {
    if (!INSIDE) return;
    if (e.target.matches("input.pick")) pickChanged(e.target);
    else if (e.target.id === "insideMetas") INSIDE.metas = e.target.checked;
    else if (e.target.id === "insideImages") { INSIDE.images = e.target.checked; HoardUI.inside.bar($("#insideBody"), insideBar()); }
  });
  viewListen("downloads", w, "click", e => {
    const x = e.target.closest("[data-x=extract]");
    if (x && INSIDE && !x.disabled) extractInside(x.dataset.what);
    if (e.target.closest("[data-only-code]") && INSIDE) {   // just the scripts and plugins, or everything again
      INSIDE.onlyCode = !INSIDE.onlyCode;
      drawInside(($("#insideQ") || {}).value || "");
      const b = $("#insideBody [data-only-code]");
      if (b) b.focus();
    }
    if (e.target.matches("summary input.pick")) e.stopPropagation();   // (choosing a folder doesn't open or close it)
  });
  let t;
  viewListen("downloads", w, "input", e => {
    if (e.target.id !== "insideQ" || !INSIDE) return;
    clearTimeout(t);
    t = setTimeout(() => {
      const q = e.target.value, at = e.target.selectionStart;
      drawInside(q);
      const box = $("#insideQ"); box.focus(); box.setSelectionRange(at, at);
    }, 150);
  });
}

/* ---------- URL state */
function saveHash() {
  const p = new URLSearchParams();
  if (state.q) p.set("q", state.q);
  if (state.store) p.set("store", state.store);
  if (state.lib !== "") p.set("lib", state.lib);
  if (state.source) p.set("from", state.source);
  if (state.group !== null) p.set("folder", state.group || "-");   // (one of Local's folders; "-": in none)
  if (state.creator) p.set("creator", state.creator);
  if (state.tags.size) p.set("tags", [...state.tags].join(","));
  if (state.types.size) p.set("types", [...state.types].join(","));
  if (state.set) p.set("set", state.set);
  if (sortShown() !== (state.view === "space" ? "size" : "name")) p.set("sort", sortShown());
  if (state.ptype) p.set("type", state.ptype);
  if (state.view !== "downloads") p.set("view", state.view);
  if (state.view === "space" && state.space) p.set("space", state.space);
  if (openId != null) p.set("open", openId);   // (a product's details: a place, for Back and Forward)
  setAddress(p);
}
// Read the search, filters and place from the address.
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  setSearch(p.get("q") || ""); state.store = p.get("store") || ""; state.creator = p.get("creator") || "";
  state.lib = /^\d+$/.test(p.get("lib") || "") ? p.get("lib") : "";
  state.source = state.store === "Local" && Object.prototype.hasOwnProperty.call(LOCAL_SOURCES, p.get("from") || "") ? p.get("from") : "";
  if (state.store === "Local") state.lib = "";   // (Local's tabs are by store, not by library folder)
  state.group = state.store === "Local" && p.get("folder") != null ? (p.get("folder") === "-" ? "" : p.get("folder").slice(0, 60)) : null;
  state.tags = new Set((p.get("tags") || "").split(",").filter(Boolean));
  state.types = new Set((p.get("types") || "").split(",").filter(Boolean));
  state.set = /^[0-9A-Za-z]{1,16}$/.test(p.get("set") || "") ? p.get("set") : "";
  if (state.set) state.store = "Sets";   // (a set's folder; and "Show in Downloads" from 4.1)
  // (an address for a part turned off in Settings, Features, as Back gives one: Everything instead, issue #422)
  if ((state.store === "Local" && !featureOn("local")) || (state.store === "Sets" && !featureOn("sets"))) { state.store = ""; state.set = ""; }
  state.ptype = PRODUCT_TYPES[p.get("type")] ? p.get("type") : "";
  state.view = VIEWS[p.get("view")] ? p.get("view") : "downloads";
  // (in Disk space, the address's sort is Disk space's own: the one you chose stays as it was)
  state.sort = sortFrom(state.view === "space" ? "" : p.get("sort"), SORTS);
  state.spaceSort = state.view === "space" && SORTS[p.get("sort")] ? p.get("sort") : "size";
  state.space = ["copies", "unused", "dupes", "archived"].includes(p.get("space")) ? p.get("space") : "";
  if (/^\d+$/.test(p.get("open") || "")) openId = +p.get("open");  // "Show it in Downloads" from the Library
}

/* ---------- events */
let qTimer;
// What's typed in the search box waits a moment (qTimer) before it's searched for, and a redraw meanwhile leaves the
// box as it is (it put the search before back: a clear, or what was being typed, was lost). A search set any other way
// (a link, Back, Escape, a filter's ×) is the search at once: what was typed and waiting is dropped.
function setSearch(q) { clearTimeout(qTimer); qTimer = null; state.q = q; }


/* ---------- moving the selected downloads to another library folder, each as a job of its own (Tasks) */
async function bulkMove(to) {
  const lib = (DATA.libraries || []).find(l => l.n === to);
  const chosen = [...sel.ids].map(T.byId).filter(a => a && !isLocal(a) && !a.linked && (a.library || 0) !== to);
  if (!lib) return;
  if (!chosen.length) { toast(tr("Those are already in {0}, or are your own packages (which stay in Local).", libText(lib))); return; }
  if (!await ask(tr(chosen.length === 1 ? "Move {0} to {1} ({2})?" : "Move {0} products to {1} ({2})?",
                    chosen.length === 1 ? chosen[0].name : chosen.length, libText(lib), lib.path) + "\n\n" +
                 tr("Hoard copies the files there, checks every one, then deletes the originals. Anything of your own in their " +
                    "folders stays put. Each move is a separate task, so you can follow them in Tasks."), "Move them")) return;
  let started = 0, refused = 0;
  for (const a of chosen) {
    const r = await apiPost("/api/move", { key: a.tag_key, folder: a.folder, to });
    if (r.ok) started++; else refused++;
  }
  setSelecting(false);
  toast([tr(started === 1 ? "Moving 1 product to {1}. Follow it in Tasks." : "Moving {0} products to {1}. Follow them in Tasks.", started, libText(lib)),
         refused && tr("{0} couldn't start (the queue may be full). Try those again once it's done.", refused)].filter(Boolean).join(" "));
  for (let n = 0; started && n < 4000; n++) {   // when they're done, show where they are now (quick ones too)
    await new Promise(ok => setTimeout(ok, n < 20 ? 300 : 1500));
    let t = {};
    try { t = await (await api("/api/tasks", { cache: "no-store" })).json(); } catch (e) { return; }
    if ((t.current && t.current.task === "move") || (t.queue || []).some(q => q.task === "move")) continue;
    await load();
    return;
  }
}
/* ---------- archiving the selected (in the Library too), and deleting their downloaded files */
async function bulkArchive() {
  const chosen = [...sel.ids].map(T.byId).filter(a => a && !isLocal(a) && !a.mark);
  if (!chosen.length) { toast("Those are archived, removed or hidden already, or are your own packages."); return; }
  setSelecting(false);
  if (!(await changeMarks([...new Set(chosen.map(a => a.tag_key))], "archived", true)).ok) return;
  toast(tr(chosen.length === 1 ? "Archived {0}. Its files stay where they are, and you'll find it in Archive." : "Archived {0} products. Their files stay where they are, and you'll find them in Archive.",
           chosen.length === 1 ? chosen[0].name : chosen.length));
}
// Delete the selected downloads' files, once you say so.
async function bulkDelete() {
  const chosen = [...sel.ids].map(T.byId).filter(a => a && !isLocal(a) && !a.linked);
  if (!chosen.length) { toast("Those are your own, in Local. Choose Remove from Local instead."); return; }
  const bytes = chosen.reduce((t, a) => t + a.size, 0);
  if (!await ask(tr(chosen.length === 1 ? "Delete the files Hoard downloaded for {0} ({1})?" : "Delete the files Hoard downloaded for {0} products ({1})?",
                    chosen.length === 1 ? chosen[0].name : chosen.length, sizeText(bytes)) + "\n\n" +
                 tr("Anything of your own in the same folders stays. This can't be undone. What's still in your library stays " +
                    "there, so you can download it again."), "Delete files", true)) return;
  setSelecting(false);
  const r = await changeDeleted(chosen);
  if (!r.ok) return;
  if (r.data.job) return afterQueuedJob(r, "delete-files", () => load().then(() => state.view === "space" && loadSpace()));
  if (state.view === "space") loadSpace();
  toast(tr(r.data.files === 1 ? "Deleted {0} file ({1})." : "Deleted {0} files ({1}).", r.data.files.toLocaleString(), sizeText(r.data.bytes)));
}
// Take the selected packages of your own out of Local, once you say so; anything else selected is left as it is.
async function bulkLocalRemove() {
  const chosen = [...sel.ids].map(T.byId).filter(a => a && isLocal(a)), n = chosen.length;
  if (!n) return;
  if (n === 1 && sel.ids.size === 1) return localAction("local-remove", chosen[0]);
  const listed = chosen.filter(a => a.linked).length, others = sel.ids.size - n;
  const what = tr(n === 1 ? "Take {0} out of Local?" : "Take {0} products out of Local?", n === 1 ? chosen[0].name : n.toLocaleString());
  const files = listed === n ? tr("Nothing in their folders is touched.")
    : !listed ? tr("Hoard's copies of them are deleted. Your originals aren't touched.")
    : tr("Hoard's copies are deleted ({0}). Those listed where they are ({1}) are only taken off the list. Your originals aren't touched.",
         (n - listed).toLocaleString(), listed.toLocaleString());
  if (!await ask([what, files, others ? tr("Anything else you selected stays.") : ""].filter(Boolean).join("\n\n"), "Remove from Local", listed < n)) return;
  setSelecting(false);
  if (chosen.some(a => a.id === openId)) closeDetail();
  const gone = new Set(chosen);
  const r = await change("/api/local/remove", { folders: chosen.map(a => a.folder), confirm: true },
    put => put(DATA, { assets: DATA.assets.filter(a => !gone.has(a)) }));
  if (!r.ok) return;
  if (r.data.job) return afterQueuedJob(r, "remove-local", () => load());
  toast(r.data.taken_out === 1 ? tr("Took {0} out of Local.", chosen[0].name) : tr("Took {0} products out of Local.", r.data.taken_out.toLocaleString()));
}
/* ---------- a tab for each library folder (hoard/libraries.py): shown once there's more than the downloads folder */
const libName = n => { const l = (DATA.libraries || []).find(l => String(l.n) === String(n)); return l ? libText(l) : tr("Another folder"); };
// The library folders, each with how many downloads it has, to show only one.
function renderDrives() {
  if (state.store === "Local") return renderSources();   // (Local's are in the downloads folder: its own tabs, #416)
  state.source = "";
  $("#drives").setAttribute("aria-label", tr("Library folder"));
  const libs = DATA.libraries || [];
  if (state.lib !== "" && !libs.some(l => String(l.n) === state.lib)) state.lib = "";   // a folder taken out
  const counts = {};
  for (const a of DATA.assets) if (inView(a)) counts[a.library || 0] = (counts[a.library || 0] || 0) + 1;
  const libTabs = libs.length < 2 ? null : { libs: libs.map(l => ({ n: l.n, away: !l.available, title: l.available ? l.path : tr("{0} (its drive isn't connected)", l.path),
    label: libText(l), n_: (counts[l.n] || 0).toLocaleString() })) };
  HoardUI.lists.show($("#drives"), "drives", libTabs, tr);   // (ui/DriveTabs.svelte: drawn again only when they change)
  $("#drives").hidden = !libTabs;
}


// Local's tabs (issue #416): by the store each product's page is on (Edit..., or brought in from another tool), and one
// for those with none. Shown once one has a page.
/* ---------- issue #479: Local's folders, as Projects' are: a way of keeping your own things together. A folder is only a
   name a Local product keeps (its record's group): its files, and where they are, never change, and taking a folder
   away leaves what's in it in Local, in no folder. Search finds a product by its folder's name too. */
// Every one of Local's folders, by name.
const localFolderNames = () => [...new Set(DATA.assets.filter(a => a.store === "Local" && a.group).map(a => a.group))].sort(coll.compare);
// The folders at the top of Local's filters (ui/LocalFolders.svelte), while Local is shown and has any.
function drawLocalFolders() {
  const box = $("#localFolders");
  if (!box) return;
  const here = state.store === "Local" ? DATA.assets.filter(a => a.store === "Local" && inView(a)) : [];
  const counts = new Map();
  let loose = 0;
  for (const a of here) if (a.group) counts.set(a.group, (counts.get(a.group) || 0) + 1); else loose++;
  box.hidden = !counts.size;
  HoardUI.localfolders.draw(box, counts.size ? { folders: [...counts].sort((x, y) => coll.compare(x[0], y[0])).map(([name, count]) => ({ name, count })),
                                                 all: here.length, loose, current: state.group } : null, tr);
}
// Local's folders as tiles at the start of its grid, as Projects' are (ui/LocalFolderTile.svelte): while all of Local is
// shown in Downloads, with no search or filter narrowing it (then each product shows where it is), not in Select mode,
// and with nothing chosen that's in a folder (what's chosen is always shown); what's in a folder is in its tile, the rest
// in the grid. Each folder {name, count, papers, problems, updates}: its first three products' pictures (an 18+ one's
// blurred as on its own tile: looks.css), and how many in it have something wrong, or an update. Else [].
function localFolderTiles(list) {
  if (state.store !== "Local" || state.group !== null || state.view !== "downloads" || sel.on || state.q || state.source ||
      state.lib !== "" || state.creator || state.ptype || state.tags.size || state.types.size) return [];
  if (sel.kind === "items" && [...sel.ids].some(id => (byId.get(+id) || {}).group)) return [];
  const inside = new Map();
  for (const a of list) if (a.group) (inside.get(a.group) || inside.set(a.group, []).get(a.group)).push(a);
  return [...inside].sort((x, y) => coll.compare(x[0], y[0])).map(([name, them]) => ({ name, count: them.length,
    papers: them.slice(0, 3).map(a => ({ initials: initials(a.name), h: hue(a.creator), src: a.thumb ? fileUrl(a.thumb, a.thumb_v) : "", adult: !!a.adult })),
    problems: them.filter(a => hasProblem(a) && !onlyChanged(a.problems)).length, updates: them.filter(hasUpdate).length }));
}
// What of a list is drawn as itself while folders' tiles are drawn: what's in none (what's in one is in its tile).
const looseOf = (list, folders) => folders.length ? list.filter(a => !a.group) : list;
// Put these Local products in a folder (by name; "" takes them out of theirs), then show the list again.
async function moveToLocalFolder(group, list) {
  const moved = (list || []).filter(a => a && isLocal(a)), folders = moved.map(a => a.folder);
  if (!folders.length) return;
  for (const a of moved) sel.ids.delete(T.id(a));   // (done with: moved out of sight, into a folder's tile or out of one)
  const r = await change("/api/local/group", { folders, group }, put => { for (const a of moved) put(a, { group }); });
  if (!r.ok) return;
  toast(group ? tr(folders.length === 1 ? "Moved to {0}." : "Moved {1} to {0}.", group, folders.length)
              : tr(folders.length === 1 ? "Taken out of its folder." : "Taken {0} out of their folders.", folders.length));
}
// A new folder, named now, with these Local products in it.
async function newLocalFolder(list) {
  const name = await askName("Name the new folder", "", { max: 60 });
  if (name) await moveToLocalFolder(name, list);
}
// Rename one of Local's folders (or put what's in it into another of that name), or take it away (to: "").
async function localFolderChange(from, to) {
  const open = state.group === from;
  if (open) state.group = to || null;
  const r = await change("/api/local/group-rename", { from, to }, put => { for (const a of DATA.assets) if (a.group === from) put(a, { group: to }); });
  if (!r.ok) { if (open) { state.group = from; render(); } return; }
  toast(to ? tr("Renamed the folder {0}.", to) : tr("Removed the folder {0}. What was in it stays in Local.", from));
}
// Rename one of Local's folders, asked for its new name.
async function renameLocalFolder(name) {
  const to = await askName("Rename the folder", name, { max: 60 });
  if (to && to !== name) await localFolderChange(name, to);
}
// A right-click on one of Local's folders, in its filters or a tile: rename it, or take it away (what's in it stays in
// Local).
function localFolderMenu(e, at = { x: e.clientX, y: e.clientY }) {
  const f = e.target.closest("[data-lgroup]");
  if (!f) return;
  e.preventDefault();
  e.stopPropagation();   // (a folder's tile isn't a product: not the grid's own menu)
  const name = f.dataset.lgroup;
  // (free: the folder's own, whatever's chosen or not)
  openSelMenu([{ name: "", items: [{ label: "Rename folder...", free: true, run: () => renameLocalFolder(name) },
                                   { label: "Take what's in it out", free: true, run: () => localFolderChange(name, "") }] }], null, at);
}
viewListen("downloads", $("#filters"), "contextmenu", localFolderMenu);
viewListen("downloads", grid, "contextmenu", e => { if (e.target.closest(".lf-tile")) localFolderMenu(e); }, true);
viewListen("downloads", grid, "keydown", e => {   // the menu key, or Shift+F10, on a folder's tile (as on a product's)
  const f = e.target.closest(".lf-tile");
  if (!f || !(e.key === "ContextMenu" || (e.key === "F10" && e.shiftKey))) return;
  const r = f.getBoundingClientRect();
  localFolderMenu(e, { x: r.left + 12, y: r.top + 12 });
});
// A folder's tile chosen: only what's in it, as its place in the filters does.
viewListen("downloads", grid, "click", e => {
  const f = e.target.closest(".lf-tile[data-lgroup]");
  if (!f) return;
  state.group = f.dataset.lgroup;
  render();
  grid.querySelector(".slot")?.focus({ preventScroll: true });
});
const LOCAL_SOURCES = { booth: "Booth", gumroad: "Gumroad", jinxxy: "Jinxxy", payhip: "Payhip", itch: "itch.io", none: "No store page" };
// The tabs above Local's list, one for each store its products' pages are on, with how many.
function renderSources() {
  const counts = {};
  for (const a of DATA.assets) if (a.store === "Local" && inView(a)) counts[a.source || "none"] = (counts[a.source || "none"] || 0) + 1;
  if (state.source && !counts[state.source]) state.source = "";
  const here = Object.keys(LOCAL_SOURCES).filter(k => counts[k]);
  const tabs = !here.some(k => k !== "none") ? null : { sources: here.map(k => ({ key: k, label: tr(LOCAL_SOURCES[k]), n: counts[k].toLocaleString() })) };
  $("#drives").setAttribute("aria-label", tr("Where it's from"));
  HoardUI.lists.show($("#drives"), "drives", tabs, tr);
  $("#drives").hidden = !tabs;
}
// Download what's new from some stores (choosing what, in the downloads dialog).
const downloadNew = stores => pickNew(stores, keys => keys ? startDownload(storesOf(keys), null, null, keys) : startDownload(stores));



// Set the tiles' size.


   // kept with the other layout choices
const TILE_KEY = "dl_tile_size";   // this page's own tile size (see applyUi)


// Add a value to a set, or take it out when it's there.
function toggle(set, v) { set.has(v) ? set.delete(v) : set.add(v); }




/* ---------- Local (issue #80): your own packages, copied into Hoard or listed where they are */
function localSection(a) {
  return { gone: !!a.sync_gone, note: a.note || "", linked: !!a.linked, page: !!a.page, ownPicture: !!a.own_picture };
}
// Issue #382: a .unitypackage of one of your own packages, made without Unity, in Unity packages in the folder for
// editable copies (shown in its folder); what it holds, which files got a new ID and which were left out, said after.
async function localPackage(a) {
  toast(tr("Making a Unity package of {0}...", a.name));
  const r = await apiPost("/api/local/unitypackage", { folder: a.folder });
  if (!r.ok) { toast(r.data.error || tr("The package couldn't be made.")); return; }
  const d = r.data;
  await askForm({ icon: "package", title: tr("Made a Unity package of {0}", a.name), ok: tr("OK"), cancel: "", keep: [d.path],
    blocks: [{ type: "text", text: tr(d.assets === 1 ? "1 file is in it, in its own folder under Assets." : "{0} files are in it, in their own folder under Assets.", d.assets) },
             { type: "pre", text: d.path },
             ...(d.new_ids ? [{ type: "text", tone: "hint", text: tr(d.new_ids === 1
               ? "1 file had no .meta file next to it, so it got a new ID. Anything that referred to it by its old ID won't find it."
               : "{0} files had no .meta file next to them, so they got new IDs. Anything that referred to them by their old IDs won't find them.", d.new_ids) }] : []),
             ...(d.left_out.length ? [{ type: "text", tone: "warn", text: tr("Left out:") },
                                     { type: "list", items: d.left_out.map(x => ({ name: x.path, sub: tr(x.why) })) }] : [])] });
}
// Do what a button on one of your own packages says: its picture, details, or taking it out of Local.
async function localAction(act, a) {
  if (!a) return;
  if (act === "local-package") return localPackage(a);
  if (act === "local-edit") return localEdit(a);
  if (act === "local-fill") return localFill(a);
  if (act === "local-picture" || act === "local-unpicture") {   // (kept in Hoard's own folder for it: see local.py)
    const image = act === "local-picture" ? await choosePicture() : null;
    if (act === "local-picture" && !image) return;
    const r = await apiPost("/api/local/picture", { folder: a.folder, image });
    if (!r.ok) { toast(r.data.error || "That picture couldn't be kept."); return; }
    await load();
    const again = DATA.assets.find(x => x.folder === a.folder);
    if (again && openId === a.id) showDetail(again, false);
    toast(image ? "Its tile shows that picture now." : "Took the picture off.");
    return;
  }
  if (act === "local-remove" && !await ask(a.linked
      ? tr("Take {0} out of Local? Nothing in its folder is touched.", a.name)
      : tr("Take {0} out of Local, and delete Hoard's copy of it? Your original isn't touched.", a.name), "Take it out")) return;
  if (act === "local-remove") closeDetail();
  const r = act === "local-rescan" ? await apiPost("/api/local/rescan", { folder: a.folder, confirm: false })
    : await change("/api/local/remove", { folder: a.folder, confirm: true }, put => put(DATA, { assets: DATA.assets.filter(x => x !== a) }));
  if (!r.ok) { if (act === "local-rescan") toast(r.data.error || "That didn't work."); return; }
  if (r.data.job) return afterQueuedJob(r, act === "local-rescan" ? "rescan-local" : "remove-local", () => load());
  if (act === "local-rescan") await load();
  if (act === "local-rescan") { const again = DATA.assets.find(x => x.folder === a.folder); if (again) showDetail(again, false); }
  toast(act === "local-rescan" ? tr(r.data.files === 1 ? "Rescanned: 1 file." : "Rescanned: {0} files.", r.data.files)
        : tr("Took {0} out of Local.", a.name));
}
// Change a Local product (issue #416): its name, who made it, its note, and its page on a store. Renamed, its tags,
// note and places in your sets go with it (hoard/local.py's edit).
async function localEdit(a) {
  const res = await askForm({ icon: "pencil", title: tr("Edit {0}", a.name), ok: tr("Save"),
    blocks: [{ type: "field", id: "editName", label: tr("Name"), value: a.name, max: 300 },
             { type: "field", id: "editCreator", label: tr("Creator"), value: a.creator, max: 200 },
             { type: "field", id: "editNote", label: tr("Note"), value: a.note || "", rows: 3 },
             { type: "field", id: "editLink", label: tr("Its page on a store"), value: a.page || "", max: 2000,
               placeholder: "https://booth.pm/en/items/..." },
             { type: "text", tone: "hint", text: tr("A product's page on Booth, Gumroad, Jinxxy, Payhip or itch.io. Local puts the product in that store's tab, and its details can open the page.") }] });
  if (!res.ok) return;
  const f = res.fields;
  const r = await change("/api/local/edit", { folder: a.folder, name: f.editName, creator: f.editCreator, note: f.editNote, link: f.editLink },
    put => put(a, { name: f.editName.trim() || a.name, creator: f.editCreator.trim() || a.creator, note: f.editNote.trim() || null }));
  if (!r.ok) return;
  if ((r.data.link || "") !== (a.page || "")) await load();   // (its page on a store: which tab of Local it's in)
  const again = DATA.assets.find(x => x.folder === a.folder);
  if (again && openId === a.id) showDetail(again, false);
  toast(tr("Changed {0}.", r.data.name));
  if (r.data.link && r.data.link !== a.page && again
      && await ask(tr("Fill in its name, creator, tags and picture from its page?"), "Fill it in", false, "Not now")) localFill(again);
}
// Fill in a Local product from its page on a store (issue #416): its name, creator, its store's tags (as suggestions),
// whether it's for adults, and its picture. Hoard reads the page as anyone can see it.
async function localFill(a) {
  toast(tr("Reading its page..."));
  const r = await apiPost("/api/local/from-page", { folder: a.folder });
  if (!r.ok) { toast(tr(r.data.error || "That didn't work.")); return; }
  if (r.data.browser) {   // (a page its store shows only to a browser, as Payhip's: read in Hoard's, as a task)
    toast(tr(r.data.queued ? "Its page will be read in Hoard's browser once what's running is done. You can follow it in Tasks."
                           : "Reading its page in Hoard's browser. You can follow it in Tasks."));
    return;
  }
  await load();
  const again = DATA.assets.find(x => x.folder === a.folder);
  if (again && openId === a.id) showDetail(again, false);
  toast([tr("Filled in {0} from its page.", r.data.name), r.data.tags ? tr(r.data.tags === 1 ? "1 tag suggested." : "{0} tags suggested.", r.data.tags) : "",
         r.data.adult ? tr(featureOn("adult") ? "Its store marks it as for adults (18+)."
                                              : "Its store marks it as for adults (18+), so it's hidden while Products for adults is turned off.") : ""]
         .filter(Boolean).join(" "));
}
// Open Add to Local, or close it (open: which; else the other way).
function openLocal(open) {
  const panel = $("#localPanel");
  const show = open ?? panel.hidden;
  if (show) {
    const copy = !SETTINGS || SETTINGS.local_copy !== false;
    $(copy ? "#localCopy" : "#localLink").checked = true;
    $("#localMsg").textContent = "";
    syncBrowse();
  }
  panel.hidden = !show;
  $("#localAdd").setAttribute("aria-expanded", String(show));
  if (show) $("#localPath").focus();
}
// issue #109: each folder some levels down as its own package: what that would add, before adding it
let previewFor = "";
// Show what adding a folder to Local would add: one product, or one for each folder in it; and, for one whose
// asset-manifest.json checks out, what it names it, in the fields you'd leave empty to use it.
async function previewLocal() {
  const depth = Number($("#localDepth").value), path = $("#localPath").value.trim(), list = $("#localPreview");
  $("#localNameRow").hidden = depth > 0;
  $("#localSplitHint").hidden = !depth;
  const key = `${depth}|${path}|${$("#localCopy").checked}`;
  if (path && key === previewFor) return;   // (leaving the field says change again: what it shows stays)
  $("#localName").placeholder = "The folder's name";   // (translated as they're set, as the page's own are)
  $("#localCreator").placeholder = depth >= 2 ? "The folder above each, or type one for all" : "You";
  $("#localNote").placeholder = "A commission, a project, a friend";
  list.hidden = true;
  if (!path) { previewFor = ""; return; }
  previewFor = key;
  const waiting = depth && setTimeout(() => {   // (thousands of folders, or a slow drive)
    if (previewFor !== key) return;
    HoardUI.lists.show(list, "split", { head: tr("Looking in that folder..."), rows: [] }, tr);
    list.hidden = false;
  }, 400);
  const r = await apiPost("/api/local/preview", { path, depth, copy: $("#localCopy").checked });
  clearTimeout(waiting);
  if (previewFor !== key) return;   // changed meanwhile
  if (!depth) {   // added whole: said only when its manifest names it (a path still being typed says nothing)
    const one = r.ok && r.data.packages[0];
    if (!one || !one.ready) return;
    $("#localName").placeholder = one.name;
    $("#localCreator").placeholder = one.creator;
    if (one.note) $("#localNote").placeholder = one.note;
    HoardUI.lists.show(list, "split", { head: "", rows: [{ name: one.name, creator: tr("by {0}", one.creator), ready: true }],
      note: tr("Its asset-manifest.json says what it is. Leave a field empty to use what it says.") }, tr);
    list.hidden = false;
    return;
  }
  list.hidden = false;
  if (!r.ok) { HoardUI.lists.show(list, "split", { head: r.data.error || "That folder can't be split.", rows: [] }, tr); return; }
  const n = r.data.count;
  HoardUI.lists.show(list, "split", { head: r.data.loose ? tr(r.data.loose === 1 ? "{0} packages; 1 file in the folders above is left out:" : "{0} packages; {1} files in the folders above are left out:", n, r.data.loose)
                                                        : tr(n === 1 ? "1 package:" : "{0} packages:", n),
    rows: r.data.packages.map(p => ({ name: p.name, creator: p.creator ? tr("by {0}", p.creator) : "", added: !!p.added, ready: !!p.ready })),
    more: n > r.data.packages.length ? tr("and {0} more", (n - r.data.packages.length).toLocaleString()) : "",
    warn: n > MANY_FOLDERS ? tr(MANY_SAID, n.toLocaleString()) : "" }, tr);
}
// Add a folder (or each of its folders) to Local.
async function addLocal() {
  const depth = Number($("#localDepth").value);
  const body = { path: $("#localPath").value, name: depth ? "" : $("#localName").value, creator: $("#localCreator").value,
                 note: $("#localNote").value, copy: $("#localCopy").checked, depth };
  $("#localGo").disabled = true;
  const r = await apiPost("/api/local/add", body);
  $("#localGo").disabled = false;
  if (!r.ok) { $("#localMsg").textContent = r.data.error || "That didn't work."; return; }
  if (SETTINGS) SETTINGS.local_copy = body.copy;
  for (const id of ["#localPath", "#localName", "#localNote"]) $(id).value = "";
  $("#localDepth").value = "0"; previewLocal();
  openLocal(false);
  if (queuedToast(r)) return;
  toast(depth ? "Adding each folder to Local. Follow it in Tasks." : body.copy ? "Copying it into Hoard. Follow it in Tasks." : "Adding it to Local.");
  // when it's done, show it (a quick one can finish before the tasks poll sees it)
  for (let n = 0; n < 2000; n++) {
    await new Promise(ok => setTimeout(ok, n < 20 ? 300 : 1500));
    let st = {};
    try { st = await (await api("/api/status", { cache: "no-store" })).json(); } catch (e) { return; }
    const adds = [st.job, st.side_job].filter(j => j && j.task === "add-local");   // (in either lane: issue #403)
    if (adds.some(j => j.running)) continue;
    await load();
    const failed = adds.find(j => j.error);
    if (failed) toast(failed.error);
    return;
  }
}
// Add to Local's window, its fields and buttons.
function wireLocal() {
  makeWindow($("#localPanel"));
  WINDOWS.localPanel = () => openLocal(false);
  viewListen("downloads", $("#localAdd"), "click", () => openLocal());
  viewListen("downloads", $("#localBrowseFolder"), "click", async () => { if (await browseInto($("#localPath"), "folder")) previewLocal(); });
  viewListen("downloads", $("#localBrowseFile"), "click", async () => {
    if (await browseInto($("#localPath"), "file")) $("#localCopy").checked = true;   // a single file can only be copied in
  });
  viewListen("downloads", $("#localGo"), "click", addLocal);
  viewListen("downloads", $("#localDepth"), "change", previewLocal);
  viewListen("downloads", $("#localPath"), "change", previewLocal);
  for (const r of document.querySelectorAll("input[name=localKeep]")) viewListen("downloads", r, "change", previewLocal);
  viewListen("downloads", $("#localPath"), "keydown", e => { if (e.key === "Enter") addLocal(); });
}


// issue #82: a copy of a download for you to change, in a folder of its own that Hoard never checks or replaces
async function editableCopy(a, button) {
  if (!a) return;
  if (!await ask(tr("Copy {0} into a folder of its own for you to change?", a.name) + "\n\n" +
               tr("Hoard never checks, updates or replaces that copy. Only files that still match what Hoard downloaded " +
                  "are copied. Anything you add to the copy later hasn't been checked by Hoard, so be as careful with it as " +
                  "with any download.") + "\n\n" + tr("The copy is listed in Local, where it is, and opened there."), "Make the copy")) return;
  button.disabled = true;
  const r = await apiPost("/api/edit-copy", { key: a.tag_key, folder: a.folder, open: false });
  button.disabled = false;
  if (!r.ok) { toast(r.data.error || "That didn't work."); return; }
  const left = r.data.skipped.length;
  const said = [tr(r.data.files === 1 ? "Copied 1 file to {1}." : "Copied {0} files to {1}.", r.data.files, r.data.folder),
         left && tr(left === 1 ? "Left out 1 file that has changed or gone missing since Hoard downloaded it (the read-me there lists it)."
                               : "Left out {0} files that have changed or gone missing since Hoard downloaded them (the read-me there lists them).", left)].filter(Boolean).join(" ");
  if (!r.data.local) { toast(said); return; }
  // issue #328: the copy is in Local once its task is done: its tile is opened there, with what was copied said
  await afterQueuedJob(r, "add-local", async () => {
    await load();
    const copy = DATA.assets.find(x => isLocal(x) && x.abs_folder === r.data.folder);
    if (!copy) return;
    closeDetail();
    Object.assign(state, { view: "downloads", store: "Local", lib: "", q: "", creator: "", ptype: "", set: "" });
    state.tags.clear(); state.types.clear();
    render();
    showDetail(copy);
  });
  toast(said);
}
// Library folders (Settings): a product kept in one of them can be moved to another
const libLabel = l => `${libText(l)} (${l.path})`;
// A download's details: the library folder it's in, and moving it to another.
function librarySection(a) {
  const libs = DATA.libraries || [];
  if (isLocal(a) || a.linked || libs.length < 2) return null;
  const here = libs.find(l => l.n === a.library), others = libs.filter(l => l.n !== a.library && l.available);
  return { here: here ? tr("Kept in {0}.", libLabel(here)) : tr("Kept in another folder."),
    others: others.map(l => ({ value: String(l.n), label: l.free != null ? tr("{0}, {1} free", libLabel(l), sizeText(l.free)) : libLabel(l) })) };
}
// Move a download to another library folder, once you say so (copied, checked, then deleted here).
async function moveProduct(a, button) {
  const to = +$("#moveTo").value, lib = (DATA.libraries || []).find(l => l.n === to);
  if (!a || !lib) return;
  if (!await ask(tr("Move {0} to {1}?", a.name, lib.path) + "\n\n" + tr("Hoard copies its files there, checks every one, then deletes them " +
                 "here. Anything of your own in its folder stays where it is."), "Move it")) return;
  button.disabled = true;
  const r = await apiPost("/api/move", { key: a.tag_key, folder: a.folder, to });
  button.disabled = false;
  if (!r.ok) { toast(r.data.error || "That didn't work."); return; }
  closeDetail();
  if (queuedToast(r)) return;
  toast(tr("Moving {0}. Follow it in Tasks.", a.name));
  for (let n = 0; n < 4000; n++) {   // when it's done, show where it is now
    await new Promise(ok => setTimeout(ok, n < 20 ? 300 : 1500));
    let j = {};
    try { j = (await (await api("/api/status", { cache: "no-store" })).json()).job || {}; } catch (e) { return; }
    if (j.running && j.task === "move") continue;
    await load();
    if (j.error) toast(j.error);
    return;
  }
}
// Issue #445: the files of a download you deleted by themselves, or left out when choosing what to download: Sync and
// updates leave them out, and each can be downloaded again from here.
function leftOutSection(a) {
  const names = isLocal(a) ? [] : a.left_out || [];
  return names.length ? { names, canDownload: canDownload(a) } : null;
}
// Issue #445: one of a download's files deleted by itself, after you confirm: the product stays downloaded with the
// rest, and the file is left out of its downloads from now on (under Left out, to download again).
async function deleteOneFile(a, path) {
  if (!a || isLocal(a) || !path) return;
  if (!await ask(tr("Delete {0}?", path) + "\n\n" +
               [tr("Only this file and its previous versions are deleted. The rest of {0} stays downloaded.", a.name), tr("This can't be undone."),
                tr("It's left out of this product's downloads from now on. To download it again, use Left out, below its files.")].join(" "),
               "Delete file", true)) return;
  const r = await change("/api/delete-files", { files: { [a.tag_key]: [path] }, folders: [a.folder], confirm: true }, put => {
    const files = a.files.filter(x => x.path !== path), gone = a.files.find(x => x.path === path);
    put(a, { files, size: Math.max(0, a.size - ((gone && gone.size) || 0)) });
  });
  if (!r.ok) return;
  await load();   // (what's left out of it, and whether anything's left at all)
  const again = DATA.assets.find(x => x.tag_key === a.tag_key && x.folder === a.folder);
  if (again) showDetail(again, false); else closeDetail();
  toast(tr("Deleted {0} ({1}).", path, sizeText(r.data.bytes)));
}
// Download a file you left out again (Left out, issue #445): just it, and it isn't left out from then on.
function getLeftOut(a, name) {
  if (!a || !name || !canDownload(a)) return;
  DL_FILES = { [a.tag_key]: { shown: [name], chosen: [name] } };
  updateItems([a]);
}
// issue #81: a download can be deleted from disk, after you confirm
async function deleteFiles(a) {   // issue #81; and since 3.0, for anything downloaded, whether or not it's removed
  if (!a || isLocal(a)) return;   // (your own packages: Take out of Local)
  if (!await ask(tr("Delete the files Hoard downloaded for {0}?", a.name) + "\n\n" +
               [tr("Anything of your own in the same folder stays."), tr("This can't be undone."),
                a.mark !== "removed" && tr("It stays in your library, so you can download it again.")].filter(Boolean).join(" "),
               "Delete files", true)) return;
  closeDetail();
  const r = await changeDeleted([a]);
  if (!r.ok) return;
  if (r.data.job) return afterQueuedJob(r, "delete-files", () => load());
  toast([tr(r.data.files === 1 ? "Deleted {0} file ({1})." : "Deleted {0} files ({1}).", r.data.files, sizeText(r.data.bytes)),
         r.data.kept.length && tr("Its folder still has other files, so it was kept.")].filter(Boolean).join(" "));
}







/* ---------- how the tag code below finds its way around this page */
const T = {
  slotKey: "id",
  id: a => String(a.id),
  art: a => art(a),   // its picture (from its folder) or its initials
  letters: a => placeholder(a),   // its initials alone, for when its picture doesn't load (Mix and match)
  // the same, as the page's node (products.js), for a tile drawn in Svelte (Projects' tiles: ui/ProjectTiles.svelte)
  picture: a => productPicture(a, a.thumb ? fileUrl(a.thumb, a.thumb_v) : "", a.types[0] || ""),
  byId: id => byId.get(+id),
  open: () => (openId != null ? byId.get(openId) : null),
  shown: () => { const list = DATA.assets.filter(a => matches(a)); return looseOf(list, localFolderTiles(list)); },   // (not what's in a folder's tile)
  facets: () => renderFacets(DATA.assets.filter(a => matches(a))),   // the filters drawn again, and nothing else
  reload: () => load(),
  closeDetail: () => closeDetail(),
  closeOtherPanels: () => {},   // windows stay open side by side
  render: () => render(),
  goTo: () => {   // Back or Forward (shared.js): the tab, view, filters and details the address names
    const want = new URLSearchParams(location.hash.slice(1)).get("open"), was = openId;
    readHash();
    if (!want) { openId = was; closeDetail(); }
    render();
    if (want && byId.has(+want) && (+want !== was || !detail.classList.contains("open"))) showDetail(byId.get(+want), false);
  },
  pickHere: () => {   // Projects' Add assets: what's downloaded, to choose from (pickStart)
    if (state.store === "Sets") { state.store = ""; state.set = ""; }
    state.view = "downloads";
    closeDetail();
  },
  all: () => DATA.assets,
  download: keys => startDownload(storesOf(keys), null, null, keys),   // (the Sets tab)
  membersOf: id => {   // a stack's copies, all chosen together
    const a = byId.get(+id);
    return a && (stackSize.get(a.id) || 0) > 1 ? (stackMembers.get(a.stack_key) || [a]).map(o => String(o.id)) : null;
  },
  actions: () => {   // what the selection bar and right-click offer here
    const groups = [TAG_ACTIONS, SET_ACTIONS(), PROJECT_ACTIONS()];
    const libs = (DATA.libraries || []).filter(l => l.available);
    if ((DATA.libraries || []).length > 1 && libs.length)
      groups.push({ name: "Move", items: libs.map(l => ({ label: tr("Move to {0}", libText(l)), raw: true, run: () => bulkMove(l.n) })) });
    const own = [...sel.ids].map(T.byId).filter(a => a && isLocal(a));   // (Local's folders, issue #479)
    if (own.length) groups.push({ name: "Folder", items: [
      ...localFolderNames().filter(f => !own.every(a => a.group === f)).map(f => ({ label: tr("Move to {0}", f), raw: true, run: () => moveToLocalFolder(f, own) })),
      { label: "New folder...", run: () => newLocalFolder(own) },
      ...(own.some(a => a.group) ? [{ label: "Take out of its folder", run: () => moveToLocalFolder("", own) }] : [])] });
    groups.push({ name: "More", items: [{ label: "Archive", hint: "Still yours, out of the way: in Archive.", run: bulkArchive }, ...ADULT_ACTIONS(),
      ...(own.length ? [{ label: "Remove from Local", hint: "Off the list, with Hoard's copies. Your originals stay.", run: bulkLocalRemove, danger: true }] : []),
      ...(own.length && own.length === sel.ids.size ? [] : [{ label: "Delete downloaded files", hint: DELETE_HINT, run: bulkDelete, danger: true }])] });
    return { main: [], groups };
  },
};
// Do what a button in the tag manager says: keep a suggestion, hide it, rename a tag or delete one.

// The tag manager's buttons and fields.


/* ---------- settings and downloading, the same in both views. T (above) connects this to the page. */
/* ---------- issue #113: what the routine check found. It downloads nothing itself: you choose, from the same list
   Download new shows, or put it off (Not now) until the next check finds something. */


/* ---------- local support reports: everything stays on this computer until the user chooses to share the ZIP. */


/* ---------- Browse: the system's own folder (or file) picker, in Hoard's window (not in a web browser, where
   there's no way to ask for one; the path is typed there) */
/* ---------- updates: checked with GitHub when you ask (or daily, if you turned that on); installed by Hoard itself
   only in the app Hoard-Setup installed on Windows */

// Whether a new version of Hoard is out, in words.

// Start a download (of some stores, only some kinds, or some products), with the files chosen.

// Follow the download running, showing its progress, until it's done.

// Show a download's progress: what it's doing, each file's transfer, and what it found when it's done.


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
const storeLabel = s => STORE_NAMES[s] || storeName(s);   // a store's id ("booth") or its folder ("Itch"), as people know it
/* ---------- What's new: Hoard's changelog, in the app. Betas are left out unless you tick them (ticked to begin
   with when you get beta updates). The changelog's HTML is made from CHANGELOG.md with everything escaped first. */

/* ---------- closing Hoard while it's working: stop it first, carry on in the background, or close at once */
/* ---------- the download panels beside the details (issue #85): the page's styles place them by these */


/* ---------- offline notice: everything here works offline except the store links and refreshing */
const showConnection = () => { $("#offline").hidden = navigator.onLine; };







   // the tour, carried on from the Library,
// or choosing products for a project there (Projects' Add assets)
  return {
    get grid() { return grid; },
    get detail() { return detail; },
    get state() { return state; },
    get DATA() { return DATA; }, set DATA(value) { DATA = value; },
    get byId() { return byId; }, set byId(value) { byId = value; },
    get openId() { return openId; }, set openId(value) { openId = value; },
    get lastFocus() { return lastFocus; }, set lastFocus(value) { lastFocus = value; },
    get storeName() { return storeName; },
    get isLocal() { return isLocal; },
    get fileUrl() { return fileUrl; },
    get fmtSize() { return fmtSize; },
    get placeholder() { return placeholder; },
    get art() { return art; },
    get refreshView() { return refreshView; },
    get noted() { return noted; },
    get matches() { return matches; },
    get storeRank() { return storeRank; },
    get SORTS() { return SORTS; },
    get countBy() { return countBy; },
    get filtersActive() { return filtersActive; },
    get render() { return render; },
    get VIEWS() { return VIEWS; },
    get viewOf() { return viewOf; },
    get hasUpdate() { return hasUpdate; },
    get inView() { return inView; },
    get renderViews() { return renderViews; },
    get STORE_IDS() { return STORE_IDS; },
    get storeId() { return storeId; },
    get canDownload() { return canDownload; },
    get whenChecked() { return whenChecked; },
    get updatesBar() { return updatesBar; },
    get previousSection() { return previousSection; },
    get restorePrevious() { return restorePrevious; },
    get needsSection() { return needsSection; },
    get updateSection() { return updateSection; },
    get updateItems() { return updateItems; },
    get checkUpdates() { return checkUpdates; },
    get SPACE() { return SPACE; }, set SPACE(value) { SPACE = value; },
    get glanceFigures() { return glanceFigures; },
    get renderGlance() { return renderGlance; },
    get takesSpace() { return takesSpace; },
    get copiesOf() { return copiesOf; },
    get inSpace() { return inSpace; },
    get dupeKeep() { return dupeKeep; },
    get dupeGroups() { return dupeGroups; },
    get dupeIds() { return dupeIds; },
    get dupeRemovals() { return dupeRemovals; },
    get dupesPanel() { return dupesPanel; },
    get dupeGoText() { return dupeGoText; },
    get removeDupes() { return removeDupes; },
    get loadSpace() { return loadSpace; },
    get mapSpace() { return mapSpace; },
    get spaceBar() { return spaceBar; },
    get spaceSection() { return spaceSection; },
    get showView() { return showView; },
    get hiddenLocked() { return hiddenLocked; },
    get pinResolve() { return pinResolve; }, set pinResolve(value) { pinResolve = value; },
    get unlockDialog() { return unlockDialog; },
    get pinDone() { return pinDone; },
    get pinSubmit() { return pinSubmit; },
    get stackSize() { return stackSize; }, set stackSize(value) { stackSize = value; },
    get stacked() { return stacked; },
    get stackMembers() { return stackMembers; }, set stackMembers(value) { stackMembers = value; },
    get otherCopies() { return otherCopies; },
    get slotHTML() { return slotHTML; },
    get renderGrid() { return renderGrid; },
    get renderFacets() { return renderFacets; },
    get renderIntegrity() { return renderIntegrity; },
    get CHECK() { return CHECK; },
    get openCheck() { return openCheck; },
    get drawCheck() { return drawCheck; },
    get resolveCheck() { return resolveCheck; },
    get checkDownloads() { return checkDownloads; },
    get renderStatus() { return renderStatus; },
    get syncControls() { return syncControls; },
    get showDetail() { return showDetail; },
    get closeDetail() { return closeDetail; },
    get reveal() { return reveal; },
    get copyPath() { return copyPath; },
    get canLookInside() { return canLookInside; },
    get INSIDE() { return INSIDE; }, set INSIDE(value) { INSIDE = value; },
    get openInside() { return openInside; },
    get lookInside() { return lookInside; },
    get insideTree() { return insideTree; },
    get previewImg() { return previewImg; },
    get insideFolder() { return insideFolder; },
    get insidePackage() { return insidePackage; },
    get insideFound() { return insideFound; },
    get CODE_KINDS() { return CODE_KINDS; },
    get CODE_SAYS() { return CODE_SAYS; },
    get codeTag() { return codeTag; },
    get codeWords() { return codeWords; },
    get insideCode() { return insideCode; },
    get drawInside() { return drawInside; },
    get pickedUnder() { return pickedUnder; },
    get pickBox() { return pickBox; },
    get insideBar() { return insideBar; },
    get pickChanged() { return pickChanged; },
    get extractInside() { return extractInside; },
    get fillPackage() { return fillPackage; },
    get wireInside() { return wireInside; },
    get saveHash() { return saveHash; },
    get readHash() { return readHash; },
    get qTimer() { return qTimer; }, set qTimer(value) { qTimer = value; },
    get bulkMove() { return bulkMove; },
    get bulkArchive() { return bulkArchive; },
    get bulkDelete() { return bulkDelete; },
    get libName() { return libName; },
    get renderDrives() { return renderDrives; },
    get downloadNew() { return downloadNew; },
    get TILE_KEY() { return TILE_KEY; },
    get toggle() { return toggle; },
    get localSection() { return localSection; },
    get localAction() { return localAction; },
    get openLocal() { return openLocal; },
    get previewFor() { return previewFor; }, set previewFor(value) { previewFor = value; },
    get previewLocal() { return previewLocal; },
    get addLocal() { return addLocal; },
    get wireLocal() { return wireLocal; },
    get editableCopy() { return editableCopy; },
    get libLabel() { return libLabel; },
    get librarySection() { return librarySection; },
    get moveProduct() { return moveProduct; },
    get deleteFiles() { return deleteFiles; },
    get T() { return T; },
    get moveToLocalFolder() { return moveToLocalFolder; },   // (a drop on one of Local's folders: shared.js's dropTarget)
    get storeLabel() { return storeLabel; },
    get showConnection() { return showConnection; },
    // Install this view's handlers once; viewListen routes events without duplicating shell handlers.
    wire() {
viewListen("downloads", $("#viewBar"), "click", e => {
  const b = e.target.closest("[data-upd]"); if (!b) return;
  if (b.dataset.upd === "check") { checkUpdates(null); return; }
  const list = DATA.assets.filter(inView).filter(a => canDownload(a));   // issue #107: to untick, first
  pickDownloads("Update", "Update", list.map(a => ({ key: a.tag_key, store: storeId(a), name: a.name, creator: a.creator,
                                                     files: (a.update || []).length, names: (a.update || []).map(f => f.file) })),
                keys => updateItems(keys ? list.filter(a => keys.includes(a.tag_key)) : list));
});
viewListen("downloads", $("#viewBar"), "change", e => {   // Duplicates: which copy each keeps
  const r = e.target.closest("input[data-stack]"); if (!r) return;
  if (r.value === "") dupeKeep.delete(r.dataset.stack); else dupeKeep.set(r.dataset.stack, +r.value);
  const going = dupeRemovals(), go = $("[data-dupe='go']");   // (just the button: the list keeps its place)
  go.textContent = dupeGoText(going, going.reduce((t, a) => t + a.size, 0));
  go.disabled = !going.length;
});
viewListen("downloads", $("#viewBar"), "click", e => {
  const d = e.target.closest("[data-dupe]");
  if (d && d.dataset.dupe === "apply") {   // the chosen store's copy, in every one that has one
    const st = $("#dupeStore").value;
    for (const g of dupeGroups()) { const a = g.find(x => x.store === st); if (a) dupeKeep.set(g[0].stack_key, a.id); }
    render();
  } else if (d && d.dataset.dupe === "none") { dupeKeep.clear(); render(); }
  else if (d && d.dataset.dupe === "go") removeDupes();
  const b = e.target.closest("[data-space]"); if (!b) return;
  state.space = state.space === b.dataset.space ? "" : b.dataset.space; sel.ids.clear(); render();
});
viewListen("downloads", $("#viewBar"), "click", e => { if (e.target.closest('[data-privacy="adult"]')) hideAllAdult(); });   // (issue #450)
viewListen("downloads", $("#viewBar"), "click", async e => {
  if (!e.target.closest('[data-privacy="lock"]')) return;
  const open = openId != null && byId.get(openId);
  if (open && open.mark === "hidden") closeDetail();   // straight away, before the server answers
  state.view = "downloads"; sel.ids.clear(); hideHidden();
  await apiPost("/api/lock"); await load(); toast("Hidden products locked.");
});
viewListen("downloads", $("#pinOk"), "click", pinSubmit);
viewListen("downloads", $("#pinCancel"), "click", () => pinDone(false));
viewListen("downloads", $("#pinDialog"), "cancel", e => { e.preventDefault(); pinDone(false); });
viewListen("downloads", $("#pinDialog"), "keydown", e => { if (e.key === "Enter") { e.preventDefault(); pinSubmit(); } });
viewListen("downloads", $("#pinForgot"), "click", () => {
  $("#pinNote").textContent = "You can reset it in the Library: choose Hidden, then Forgot your PIN?";
});
viewListen("downloads", $("#views"), "click", e => { const b = e.target.closest("[data-view]"); if (b) showView(b.dataset.view); });
viewListen("downloads", document, "click", e => {
  if (e.target.closest("[data-check-open]")) { openCheck(); return; }
  if (e.target.closest("[data-check-close]")) { $("#checkDialog").close(); return; }
  const one = e.target.closest("[data-check]"), all = e.target.closest("[data-check-all]");
  if (one) resolveCheck(one.dataset.check, [CHECK.list[+one.dataset.i]]);
  else if (all) resolveCheck(all.dataset.checkAll, all.dataset.checkAll === "keep" ? CHECK.list.filter(x => x.kind === "changed") : CHECK.list);
});
viewListen("downloads", document, "click", e => { if (e.target.closest("#checkNow, [data-checknow]")) checkDownloads(); });
viewListen("downloads", $("#q"), "input", e => { clearTimeout(qTimer); qTimer = setTimeout(() => { qTimer = null; state.q = e.target.value; render(); }, 90); });
viewListen("downloads", $("#storeSeg"), "click", e => {
  const d = e.target.closest("[data-lib]");   // a library folder's tab: chosen again, it goes back to every folder
  if (d) { state.lib = state.lib === d.dataset.lib ? "" : d.dataset.lib; render(); return; }
  const from = e.target.closest("[data-source]");   // one of Local's tabs (issue #416): the same, for every store
  if (from) { state.source = state.source === from.dataset.source ? "" : from.dataset.source; render(); return; }
  const b = e.target.closest("[data-store]");
  // (Sets: every set. Local has its own tabs, by store, in place of the library folders': neither carries over, #416)
  if (b) { state.store = b.dataset.store; state.set = ""; state.source = ""; if (!b.dataset.store || b.dataset.store === "Local") state.lib = ""; render(); }
});
viewListen("downloads", $("#sort"), "change", e => {   // (one chosen in Disk space is Disk space's alone)
  if (state.view === "space") state.spaceSort = e.target.value;
  else { state.sort = e.target.value; uiSave({ sort: state.sort }); }
  render();
});
viewListen("downloads", $("#creatorFind"), "input", e => { state.creatorFind = e.target.value; render(); });
viewListen("downloads", $("#moreTags"), "click", () => { state.allTags = !state.allTags; render(); });
viewListen("downloads", $("#downloadNew"), "click", () => downloadNew(Object.keys(STORE_NAMES)));
viewListen("downloads", $("#rescan"), "click", async () => {
  const n = await load(true);
  toast(DATA.error ? DATA.error : tr(n === 1 ? "Rescanned 1 asset" : "Rescanned {0} assets", n));   // not "Rescanned 0" when it couldn't be
});
viewListen("downloads", $("#filtersToggle"), "click", e => {
  const open = $("#filters").classList.toggle("open"); e.currentTarget.setAttribute("aria-expanded", String(open));
});
viewListen("downloads", zoom, "input", () => { setZoom(zoom.value); try { localStorage.setItem("hoard-dl-tile-size", zoom.value); } catch (e) {} });
viewListen("downloads", zoom, "change", () => uiSave({ dl_tile_size: Number(zoom.value) }));
try { const z = localStorage.getItem("hoard-dl-tile-size"); if (z) setZoom(z); } catch (e) {}
viewListen("downloads", $("#filters"), "click", e => {
  const t = e.target.closest("[data-tag]"), ty = e.target.closest("[data-type]"), c = e.target.closest("[data-creator]");
  const lg = e.target.closest("[data-lg]");   // one of Local's folders (issue #479), all of Local, or what's in none
  if (lg) state.group = lg.dataset.lg === "-1" ? null : lg.dataset.lg === "-2" ? "" : lg.dataset.lgroup;
  else if (t) toggle(state.tags, t.dataset.tag);
  else if (ty) toggle(state.types, ty.dataset.type);
  else if (c) state.creator = state.creator === c.dataset.creator ? "" : c.dataset.creator;
  else return;
  render();
});
viewListen("downloads", document, "click", e => {
  const b = e.target.closest("[data-clear]"); if (!b) return;
  const k = b.dataset.clear, v = b.dataset.v;
  if (k === "all") { setSearch(""); state.store = ""; state.lib = ""; state.source = ""; state.group = null; state.creator = ""; state.tags.clear(); state.types.clear(); state.set = ""; state.ptype = ""; }
  else if (k === "q") setSearch(""); else if (k === "lib") state.lib = ""; else if (k === "source") state.source = "";
  else if (k === "group") state.group = null; else if (k === "store") state.store = ""; else if (k === "creator") state.creator = "";
  else if (k === "tag") state.tags.delete(v); else if (k === "type") state.types.delete(v);
  else if (k === "ptype") state.ptype = "";
  render();
});
viewListen("downloads", grid, "click", e => {
  const s = e.target.closest(".slot"); if (!s) return;
  if (selectClick(e, s)) return;
  lastFocus = s; showDetail(byId.get(+s.dataset.id));
});
viewListen("downloads", grid, "error", e => {  // thumbnail missing or unreadable: fall back to the placeholder
  if (e.target.tagName !== "IMG" || e.target.hasAttribute("data-pic")) return;   // (a product's own asks again: #406)
  const slot = e.target.closest(".slot");
  if (!slot) return;   // (a picture in a folder's tile: its own initials take its place, ui/FolderArt.svelte)
  const a = byId.get(+slot.dataset.id);
  e.target.replaceWith(productPicture(a, "", a.types[0] || ""));   // (its initials and type)
}, true);
viewListen("downloads", window, "hashchange", () => {   // the Local tab, from the bar or the Library; a download, from Projects
  const was = openId;
  readHash(); render();
  if (openId != null && openId !== was && byId.has(openId)) showDetail(byId.get(openId), true);
});
viewListen("downloads", detail, "click", e => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const act = b.dataset.act;
  if (tagDetailAction(act, b, byId.get(openId))) return;
  if (act === "close") closeDetail();
  else if (act === "open") reveal(b.dataset.path);
  else if (act === "inside") lookInside(b.dataset.path);
  else if (act === "restore") restorePrevious(byId.get(openId), b);
  else if (act === "unset") takeFromSet(b.dataset.set, [byId.get(openId).tag_key]);
  else if (act === "toset") addToSet([byId.get(openId)], $("#setPick").value);
  else if (act === "showset") showSet(b.dataset.set);
  else if (act === "copy") copyPath();
  else if (act === "goto") showDetail(byId.get(+b.dataset.id));
  else if (act === "update-one" || act === "more") {   // which of its files, asked first (issue #225)
    const a = byId.get(openId), more = act === "more";
    askFiles({ key: a.tag_key, store: storeId(a), name: a.name, creator: a.creator, more,
               names: more ? null : (a.update || []).map(f => f.file) },
             files => { DL_FILES = files; updateItems([a]); });
  }
  else if (act === "check-one") checkUpdates([byId.get(openId)]);
  else if (act === "delete-files") deleteFiles(byId.get(openId));
  else if (act === "delete-file") deleteOneFile(byId.get(openId), b.dataset.path);   // (issue #445)
  else if (act === "get-file") getLeftOut(byId.get(openId), b.dataset.file);
  else if (act === "edit-copy") editableCopy(byId.get(openId), b);
  else if (act === "manifest") {   // its asset-manifest.json, made or changed in the maker (ui/ManifestMaker.svelte)
    const a = byId.get(openId);
    openManifest({ folder: a.folder }, { name: a.name, creator: a.creator, page: a.public || a.page || "", category: a.type || "" });
  }
  else if (act === "move") moveProduct(byId.get(openId), b);
  else if (act === "projects") openProjects(true);
  else if (act.startsWith("local-")) localAction(act, byId.get(openId));
  else if (act === "tag") { toggle(state.tags, b.dataset.tag); b.setAttribute("aria-pressed", String(state.tags.has(b.dataset.tag))); render(); }
});
viewListen("downloads", $("#scrim"), "click", closeDetail);
// Files brought in from outside the window (issue #417): a set's or wishlist's JSON file comes in as one, as it does
// in the Library; saved store pages are imported there, so they're left alone here, and it says so. Files without
// any are your own (an asset's .zip, a .unitypackage): offered to Local (issue #456); a folder is linked into Local
// where it is (shared.js's dropFoldersToLocal), then any files dropped beside it are offered as before.
let dropDepth = 0;
// Whether a drag is of files from outside the window (never a product or project dragged in Hoard).
const fromOutside = e => !DRAG.what && e.dataTransfer.types.includes("Files");
viewListen("downloads", document, "dragenter", e => { if (fromOutside(e)) { dropDepth++; $("#drop").hidden = false; } });
viewListen("downloads", document, "dragleave", () => { if (--dropDepth <= 0) { dropDepth = 0; $("#drop").hidden = true; } });
viewListen("downloads", document, "dragover", e => { if (fromOutside(e)) e.preventDefault(); });
viewListen("downloads", document, "drop", e => {
  if (e.defaultPrevented) { dropDepth = 0; $("#drop").hidden = true; return; }   // (taken where it was dropped: a project's picture)
  if (DRAG.what || !e.dataTransfer.files.length) return;
  e.preventDefault(); dropDepth = 0; $("#drop").hidden = true;
  // (what was dropped can only be read while the drop is happening: which are folders, now)
  const entries = [...e.dataTransfer.items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  const dirs = new Set(entries.filter(x => x.isDirectory).map(x => x.name));
  const files = [...e.dataTransfer.files].filter(f => !dirs.has(f.name)), pages = files.some(f => /\.(mhtml|mht|html|htm)$/i.test(f.name));
  if (pages) { importSetFiles(files, tr("Saved store pages are imported in the Library: drop them there.")); return; }
  (dirs.size ? dropFoldersToLocal([...dirs]) : Promise.resolve())
    .then(() => files.length ? importSetFiles(files, "") : [])
    .then(rest => { if (rest.length) dropToLocal(rest); });
});
viewListen("downloads", document, "keydown", e => {
  const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName);
  if (e.key === "/" && !typing) { e.preventDefault(); $("#q").focus(); $("#q").select(); }
  else if (e.key === "Escape") {
    if (document.querySelector("dialog[open]")) return;   // a dialog closes itself
    if (closeTopWindow()) return;
    else if (selecting()) clearSelection();
    else if (openId != null) closeDetail();
    else if (document.activeElement === $("#q")) { setSearch(""); render(); }
  }
});
viewListen("downloads", $("#stackCopies"), "click", e => {
  const on = e.currentTarget.getAttribute("aria-pressed") !== "true";
  e.currentTarget.setAttribute("aria-pressed", String(on));
  uiSave({ stack: on }); render();
});
viewListen("downloads", window, "online", showConnection);
viewListen("downloads", window, "offline", showConnection);
    },
  };
}
