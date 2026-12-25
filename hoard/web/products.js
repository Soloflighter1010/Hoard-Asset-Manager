// Shared product components. Names, notes and paths enter the DOM as text; each page's part of the details is drawn
// in Svelte (HoardUI.detail). Both views supply data, never a second tile/detail template.

// Create an element with text or node children. Attribute names are literals supplied by Hoard, never user data.
function productElement(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) if (value != null && value !== false) node.setAttribute(name, String(value));
  node.append(...children.filter(child => child != null && child !== false));
  return node;
}
// What's wrong with a product (issue #334: the server's "problems"), in a few words each: for its tile's error mark,
// what it says on hover, and its spoken label.
function problemWords(list) {
  return (list || []).map(p => p.kind === "folder" ? tr("Its folder isn't there any more")
    : p.kind === "away" ? tr("Its drive isn't connected")
    : p.kind === "missing" ? tr(p.n === 1 ? "1 file is missing on disk" : "{0} files are missing on disk", p.n)
    : p.kind === "changed" ? tr(p.n === 1 ? "1 file was changed after it was downloaded" : "{0} files were changed after they were downloaded", p.n)
    : p.kind === "failed" ? tr("Its last download didn't finish") : "").filter(Boolean);
}
// ...and in its details, with what to do about it.
function problemAdvice(p) {
  return p.kind === "folder" ? tr("Its folder isn't there any more. If you moved it, take it out of Local and add it again from where it is now.")
    : p.kind === "away" ? tr("Its folder is on a drive or network share that isn't connected right now, so Hoard isn't reading it. Connect it and it shows up as before.")
    : p.kind === "missing" ? tr(p.n === 1 ? "1 file is missing on disk. Download the product again, or deal with it in Check downloads."
                                          : "{0} files are missing on disk. Download the product again, or deal with them in Check downloads.", p.n)
    : p.kind === "changed" ? tr(p.n === 1 ? "1 file was changed after it was downloaded, by you or by another program. In Check downloads, choose Keep it as it is, or Download again for the original."
                                          : "{0} files were changed after they were downloaded, by you or by another program. In Check downloads, choose Keep it as it is, or Download again for the originals.", p.n)
    : tr("Its last download didn't finish ({0}). Download it again.", p.why || tr("no reason given"));
}
// Whether everything wrong with a product is a changed file (its mark is the change mark, not the error's).
const onlyChanged = list => !!(list && list.length) && list.every(p => p.kind === "changed");
// Who says a product is for adults, in words: you, its store, or its tags and name.
const ADULT_SAYS = { you: "For adults: you marked it.", store: "For adults: its store says so.", tags: "For adults: its tags or name say so." };
// A product's safe local picture, falling back to its initials without interpreting its name as markup.
// Pictures that have loaded, by address, kept to be put back when the grid is drawn again (issue #406): a new <img>
// for each redraw went blank until it was decoded again, so every refresh flickered. At most PICS_KEPT of them.
const PICS = new Map(), PICS_KEPT = 300;   // (a store's picture can be large: about two batches of tiles)
// The waits before a picture that didn't load is asked for again (Hoard fetches each from its store the first time,
// and a store can be slow or say no for a moment): its placeholder shows meanwhile, and the picture once it comes.
const PIC_RETRIES = [1500, 6000];
// A picture that has loaded, kept by its address (the newest last; the oldest let go past PICS_KEPT).
function keepPicture(src, img) {
  PICS.delete(src); PICS.set(src, img);
  if (PICS.size > PICS_KEPT) PICS.delete(PICS.keys().next().value);
}
// A product's picture: the one already drawn when it has loaded before (kept, so nothing flickers), else a new one
// that asks again if it doesn't load (retryPicture); its placeholder (its initials, in its creator's colour) without one.
function productPicture(a, src, type = "", lazy = true) {
  if (src) {
    const kept = PICS.get(src);
    if (kept && !kept.isConnected && kept.complete && kept.naturalWidth && !PAUSE) { keepPicture(src, kept); return kept; }
    const img = productElement("img", { src, alt: "", class: "loading", "data-pic": "", decoding: kept ? "sync" : "async", loading: lazy && !kept ? "lazy" : null });
    img.style.setProperty("--h", hue(a.creator));
    img.addEventListener("load", () => { img.classList.remove("loading"); keepPicture(src, img); }, { once: true });
    img.addEventListener("error", () => retryPicture(a, src, type, img, 0), { once: true });
    return img;
  }
  const node = productElement("span", { class: "ph" }, productElement("b", {}, initials(a.name)));
  node.style.setProperty("--h", hue(a.creator));
  if (type) node.append(productElement("small", {}, "." + type));
  return node;
}
// A picture that didn't load: its placeholder in its place, and the picture asked for again a little later, put in
// when it comes (while the placeholder is still showing). After the last try, the placeholder stays.
function retryPicture(a, src, type, img, n) {
  const ph = img.classList.contains("ph") ? img : productPicture(a, "", type);
  if (ph !== img && img.isConnected) img.replaceWith(ph);
  if (n >= PIC_RETRIES.length) return;
  setTimeout(() => {
    if (!ph.isConnected) return;   // (drawn again since: the new tile asks for it itself)
    const again = productElement("img", { src: src + (src.includes("?") ? "&" : "?") + "again=" + (n + 1), alt: "", "data-pic": "", decoding: "async" });
    again.addEventListener("load", () => { keepPicture(src, again); if (ph.isConnected) ph.replaceWith(again); }, { once: true });
    again.addEventListener("error", () => retryPicture(a, src, type, ph, n + 1), { once: true });
  }, PIC_RETRIES[n]);
}
// Whether this is Hoard itself, from one of its own pages: Booth's item 8963398, or Gumroad's hoardvrc (knkwuq is
// Gumroad's own name for it). A little surprise for whoever keeps it in their hoard: ui/InOwnHoard.svelte.
const HOARDS_OWN = /^https:\/\/(?:(?:www\.)?booth\.pm\/(?:[a-z]{2}(?:-[a-z]+)?\/)?items\/8963398|soloflighter\.booth\.pm\/items\/8963398|(?:(?:www|soloflighter)\.)?gumroad\.com\/l\/(?:hoardvrc|knkwuq))\/?(?:[?#]|$)/;
// (links: a product's, on its store)
const itsHoard = (...links) => links.some(u => typeof u === "string" && HOARDS_OWN.test(u));
// One tile for both views (ui/ProductTile.svelte, HoardUI.tiles). The view model owns the differences in badges, file
// sizes and available actions; this makes the tile's values from it, with its picture (productPicture's node, kept).
function productTile(a, model) {
  // (for adults, issues #311 and #338: said in its label, marked 18+, and its picture blurred unless you chose to see them)
  const wrong = problemWords(a.problems);   // (issue #334: an error mark, and said in its label)
  const other = (model.others || []).find(key => STRIPE_STORES.includes(key) && key !== model.store);
  return HoardUI.tiles.tile({
    cls: `slot ${model.store}${model.count > 1 ? " stacked" : ""}${model.wrapped ? " wrapped" : ""}${a.adult ? " adult" : ""}${wrong.length ? " has-problem" : ""}`,
    label: [...model.description, a.adult && tr("for adults (18+)"), ...wrong].filter(Boolean).join(", "), current: !!model.current,
    key: model.key, id: model.id, picture: productPicture(a, model.src, model.type),
    // its store's colour on the spine (and a copy's from another store, halved), with their names for a pointer resting on it
    notch: { cls: `notch ${model.store}${other ? " dup" : ""}`, s: COLOUR_NAMES[model.store] ? tr(COLOUR_NAMES[model.store]) : undefined, other,
             all: [...new Set([model.store, ...(model.others || [])])].filter(key => COLOUR_NAMES[key]).map(key => tr(COLOUR_NAMES[key])).join(" · ") },
    adult: a.adult ? tr("For adults (18+)") : "", note: a.your_note ? tr("Has a note") : "", downloaded: model.downloaded ? tr("Downloaded") : "",
    problem: wrong.length ? { title: wrong.join(". ") + ".", changed: onlyChanged(a.problems) } : null,
    // its marks (New, Update, ×2...) in one column, the same in both views (issue #418: Downloads' were in the corner the
    // selection box takes)
    badges: model.badges.filter(Boolean),
    name: a.name, nameCls: model.key === "key" ? "nm-t" : "nm", size: model.size || "", creator: a.creator,
    store: model.store, storeName: model.storeName, status: model.status, statusKind: model.statusKind || "", added: model.added,
    itself: itsHoard(a.page, a.url),
    tags: (model.tags || []).slice(0, 12),   // (in an open set, with Show product tags: issue #469)
  });
}
// Make a change that lays the grid out again (the details opening or closing changes how many tiles fit a row), then
// scroll so this tile is where it was on screen. Before, a product's tile could end up rows away from where it was
// clicked, out of sight (issue #329).
function keepTileInPlace(tile, change) {
  const before = tile && tile.isConnected ? tile.getBoundingClientRect().top : null;
  const root = document.documentElement, anchoring = root.style.overflowAnchor;
  root.style.overflowAnchor = "none";   // (the browser's own guess at keeping the page still would be added to this)
  try {
    change();
    if (before == null || !tile.isConnected) return;
    const moved = tile.getBoundingClientRect().top - before;
    if (Math.abs(moved) > 1) window.scrollTo({ top: window.scrollY + moved, behavior: "instant" });
  } finally { requestAnimationFrame(() => { root.style.overflowAnchor = anchoring; }); }
}
// A product's details: the frame both pages share (ui/ProductFrame.svelte), from the page's model of the product and
// what Hoard knows of it, and under it the page's own part (sections: {part, m}; HoardUI.detail).
function renderProductDetail(a, model, sections, focus = true) {
  const detail = $("#detail");
  // Hoard ready: what its creator's asset-manifest.json says (or, for one of yours, the one that came with it, even
  // Hoard's); and what it needs, each looked for in your downloads (downloads.py's _what_it_needs). A manifest Hoard
  // wrote beside a download is only Hoard's record of it: nothing is said of that one.
  const own = a.manifest && a.manifest.version && (!a.manifest.generator || model.store === "local") ? a.manifest : null;
  const needs = own ? (own.needs || (own.dependencies || []).map(name => ({ name, have: null }))) : [];
  const f = { store: model.store, storeName: model.storeName, storeUrl: model.storeUrl || "", pageName: model.pageName || model.storeName,
    // Copy store link: its public page, as Hoard checked it, never the link Open on the store opens (a Gumroad purchase's
    // is its download page, which opens its files for whoever has it); none when there's no public page to copy
    copyUrl: model.copyUrl || "", name: a.name, creator: a.creator, creatorUrl: model.creatorUrl || "", extra: model.extra || "",
    picture: null, facts: model.facts, itself: itsHoard(a.page, a.url, model.storeUrl, model.copyUrl),
    // For adults (issues #311, #338): its 18+ mark and who says so; and your own word for it, which wins, and is how a
    // product of your own in Local gets the mark.
    adult: a.adult ? tr(ADULT_SAYS[a.adult_from] || ADULT_SAYS.tags) : "", blurred: !!a.adult && blursAdult(), key: a.tag_key || "",
    ready: own && { said: own.generator ? tr("Described by {0} from its store page: version {1}.", own.generator, own.version)
                                        : tr("Described by its creator: version {0}.", own.version),
                    needs: needs.map(n => ({ name: n.name, have: n.have === null || n.have === undefined ? null : n.have.length > 0 &&
                      { id: n.have[0].id, stores: n.have.map(h => h.store === "Itch" ? "itch.io" : h.store).join(", ") } })) },
    // what's wrong with it, and what to do (issue #334), each with its own mark (#400)
    problems: (a.problems || []).map(p => ({ changed: p.kind === "changed", advice: problemAdvice(p) })), changedOnly: onlyChanged(a.problems) };
  const which = `${sections.part} ${a.key ?? a.id}`, same = detail.dataset.product === which && detail.classList.contains("open");
  detail.dataset.product = which;
  keepTileInPlace(document.querySelector('#grid .slot[aria-current="true"]'), () => {
    HoardUI.detail.release(detail);   // (what was there first, so its picture can be used again)
    f.picture = productPicture(a, model.src, model.type, false);
    HoardUI.detail.show(detail, sections.part, f, sections.m, tr);
    detail.classList.add("open"); document.body.classList.add("panel-open");
    if (!same) detail.scrollTop = 0;   // (another product: from its picture and name, not where the last one was left)
    $("#scrim").hidden = !matchMedia("(max-width: 860px)").matches;
    if (focus) detail.querySelector(".x").focus({ preventScroll: true });
  });
  showSpots();   // (what's new in a product's details, after an update: issue #244)
}
// Whether adult products' pictures are blurred (Settings, Appearance: on unless you turn it off).
const blursAdult = () => document.documentElement.dataset.adult !== "show";
// Mark as 18+, or It isn't for adults, in a product's details: your word, kept with your other choices (marks.json).
document.addEventListener("click", async e => {
  const b = e.target.closest ? e.target.closest("[data-adult-mark]") : null;
  if (b) {
    b.disabled = true;
    const kind = b.dataset.adultMark;   // (shown at once, the details drawn again: shared.js's adultMarked, issue #443)
    if (!(await adultMarked([b.dataset.key], kind))) { b.disabled = false; return; }
    toast(kind === "adult" ? "Marked as 18+." : "Marked as not for adults.");
    return;
  }
  const art = e.target.closest ? e.target.closest("#detail .d-art.adult") : null;   // a blurred picture, shown or blurred again
  if (art && blursAdult()) art.classList.toggle("seen");
});
// Copy store link, in a product's details on either page (issue #345).
document.addEventListener("click", async e => {
  const b = e.target.closest ? e.target.closest("[data-store-link]") : null;
  if (!b) return;
  try { await navigator.clipboard.writeText(b.dataset.storeLink); toast("Copied the store link."); }
  catch (x) { toast("That couldn't be copied here. Open it on the store and copy the address there."); }
});
