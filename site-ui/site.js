// Hoard's website, on every page (built into site/site.js; the docs load it a folder down). Everything works without
// it; it only helps:
// - the main button names your system and goes to its download,
// - each download button gets its file's own address from the latest release (latest.json, written when the site is
//   deployed; else it opens the releases page), and the page says which release (Latest.svelte),
// - Get Hoard for Blender gets its newest .zip (blender/index.json, beside it on this site), and can be dragged into Blender,
// - Copy copies the address beside it, for VCC or Blender,
// - the store tabs on the front page tint the glow and say what Hoard does on each store, as the app's tabs do,
// - the front page's videos play in its player (which one, and in which language), instead of opening on their own,
// - the docs' search box finds any section of the docs (DocSearch.svelte: docs/search.json, or docs/ja/search.json
//   in Japanese, and so on),
// - a screenshot, clicked (or chosen with the keyboard), opens bigger, with the others a key away (Lightbox.svelte),
// - and there are a few things to find, as in the app (Confetti.svelte, and the notes Toast.svelte shows).
import { mount } from "svelte";
import "./mascots.js";
import Toast from "./Toast.svelte";
import { toast } from "./toast.svelte.js";
import Latest from "./Latest.svelte";
import DocSearch from "./DocSearch.svelte";
import Lightbox from "./Lightbox.svelte";
import { confetti } from "./confetti.js";
import { feel } from "./mind.svelte.js";
import { UP, tr } from "./say.js";

document.documentElement.classList.add("js");
const REPO = "Soloflighter1010/Hoard-Asset-Manager";
const HERE = document.currentScript ? document.currentScript.src : location.href;   // (the docs are a folder down)
mount(Toast, { target: document.body });

const ua = navigator.userAgent || "", platform = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
// an iPad says it's a Mac (since iPadOS 13): a Mac has no touch screen
const ios = /iPhone|iPad|iPod/i.test(ua) || (/Mac/i.test(platform + ua) && navigator.maxTouchPoints > 1);
const os = /Win/i.test(platform) || /Windows/i.test(ua) ? "windows"
  : /Mac/i.test(platform) || /Mac OS X/i.test(ua) ? (ios ? null : "mac")
  : /Linux/i.test(platform) && !/Android/i.test(ua) ? "linux" : null;
const names = { windows: "Windows", mac: "macOS", linux: "Linux" };

const card = os && document.querySelector(`[data-os="${os}"]`);
const getIt = document.getElementById("getIt");
if (card && getIt) {
  card.classList.add("here");
  getIt.textContent = tr("Download for {0}", names[os]);
  getIt.href = card.querySelector("a.button.primary").href;
  document.getElementById("getItNote").textContent = tr("Also for {0} and {1}.", ...Object.keys(names).filter(k => k !== os).map(k => names[k]));
}

// The latest release's version and files, by name: latest.json, beside this script, written from GitHub's list of
// releases each time the site is deployed (each release deploys it), so a visit never asks GitHub itself.
if (document.querySelector("a[data-file]")) fetch(new URL("latest.json", HERE))
  .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
  .then(release => {
    const assets = Array.isArray(release.assets) ? release.assets : [];
    for (const a of document.querySelectorAll("a[data-file]")) {
      const want = a.dataset.file;
      // (each button names the end of its file's name: "-windows-setup.exe", "-linux-amd64.deb", ...; issue #464)
      const hit = assets.find(x => typeof x.name === "string" && x.name.startsWith("Hoard-") && x.name.endsWith(want));
      if (hit && /^https:\/\/github\.com\//.test(hit.browser_download_url)) a.href = hit.browser_download_url;
    }
    if (card && getIt) getIt.href = card.querySelector("a.button.primary").href;
    const tag = String(release.tag_name || "").replace(/[^\w.-]/g, ""), latest = document.getElementById("latest");
    if (tag && latest) { latest.replaceChildren(); mount(Latest, { target: latest, props: { repo: REPO, tag } }); }
  })
  .catch(() => { /* the buttons open the releases page instead */ });

// Hoard for Blender's newest .zip, on this site beside the listing Blender reads for its updates (both written when the site
// is deployed; without them, the button opens its releases). A click downloads it. Dragged into Blender 4.2 or newer, the
// button installs it: Blender reads the rest of the address, which says where its updates come from.
const blender = document.getElementById("getBlender");
if (blender) fetch(new URL("blender/index.json", HERE))
  .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
  .then(({ data: [newest] }) => {
    const listing = new URL("blender/index.json", HERE), zip = new URL(newest.archive_url, listing);
    if (!/^hoard-for-blender-[\d.]+\.zip$/.test(zip.href.replace(new URL(".", listing).href, ""))) return;
    zip.search = new URLSearchParams({ repository: listing.href, blender_version_min: newest.blender_version_min });
    blender.href = zip.href;
    blender.addEventListener("click", () => toast("Downloading, for Blender 4.0 or 4.1. In 4.2 or newer, add the repository below instead, to get its updates."));
  })
  .catch(() => { /* the button opens its releases instead */ });

// An address to add in another program (VCC, Blender): its button copies it, and says where to paste it.
for (const copy of document.querySelectorAll("button[data-copies]")) {
  const field = document.getElementById(copy.dataset.copies);
  if (!field) continue;
  copy.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(field.value); }
    catch (e) { field.select(); document.execCommand && document.execCommand("copy"); }
    copy.textContent = tr("Copied");
    toast(copy.dataset.then);
    setTimeout(() => { copy.textContent = tr("Copy"); }, 1800);
  });
  field.addEventListener("focus", () => field.select());
}

// The store tabs: choosing one raises it, tints the glow with that store's colour, and says what Hoard does there.
// Everything shows every store's colour, drifting, as the app's library does.
const glow = document.querySelector(".glow-in"), tabs = document.querySelectorAll(".seg [data-store]");
// Show one store's notes (and its colour in the glow).
function showStore(store) {
  for (const b of tabs) b.setAttribute("aria-checked", String(b.dataset.store === store));
  for (const p of document.querySelectorAll(".store-notes [data-for]")) p.classList.toggle("here", p.dataset.for === store);
  if (glow) {
    // (the glow is twice the window's width, drifting: its colour at each quarter, so it's there wherever it stops)
    const at = x => `radial-gradient(ellipse 70% 95% at ${x}% 115%, color-mix(in srgb, var(--${store}) var(--glow), transparent) 0%, transparent 75%)`;
    glow.style.backgroundImage = store ? [12.5, 37.5, 62.5, 87.5].map(at).join(", ") : "";
    glow.style.animationPlayState = store ? "paused" : "";
  }
}
if (tabs.length) {
  showStore("");
  for (const b of tabs) {
    b.addEventListener("click", () => showStore(b.dataset.store));
    b.addEventListener("keydown", e => {   // arrow keys move along the tabs, as in a radio group
      const i = [...tabs].indexOf(b), step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!step) return;
      e.preventDefault();
      const next = tabs[(i + step + tabs.length) % tabs.length];
      next.focus(); showStore(next.dataset.store);
    });
  }
}

// The front page's videos: choosing one, or a language, plays it in the page's player instead of opening it (each
// pick is a link to its video, so without this it opens on its own). A site deployed without the videos (the media
// release couldn't be read) leaves the player out.
const player = document.getElementById("player");
if (player) {
  const watch = player.closest("section"), picks = watch.querySelectorAll("[data-video], [data-lang]");
  const titles = { "promo-short": "Hoard in 40 seconds", "promo-long": "The whole tour" };
  let video = "promo-short", lang = "en";
  const file = (v, l) => `${UP}videos/hoard-${v}-${l}-landscape`;   // a video's file, without its extension
  // Put the chosen video in the player, mark the picks, and point each pick at the video it would show.
  const show = () => {
    const playing = !player.paused;
    player.poster = `${file(video, lang)}.jpg`;
    player.src = `${file(video, lang)}.mp4`;
    player.setAttribute("aria-label", titles[video]);
    for (const a of picks) {
      const on = a.dataset.video ? a.dataset.video === video : a.dataset.lang === lang;
      if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
      a.href = `${file(a.dataset.video || video, a.dataset.lang || lang)}.mp4`;
    }
    if (playing) player.play().catch(() => {});
  };
  for (const a of picks) a.addEventListener("click", e => {
    e.preventDefault();
    if (a.dataset.video) video = a.dataset.video; else lang = a.dataset.lang;
    show();
  });
  const probe = new Image();   // (its thumbnail is there when the videos are)
  probe.onerror = () => { watch.hidden = true; };
  probe.src = player.poster;
}

// An old link to a part of a docs page that has a page of its own now goes on to it (scripts/docs_map.py).
const moved = () => {
  let at = null;
  try { at = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { /* not an address of ours */ }
  if (at && at.dataset.to) location.replace(at.dataset.to);
};
if (document.querySelector(".doc-cards")) { moved(); addEventListener("hashchange", moved); }

// The docs' sidebar is its own scroller: it starts with the page you're on in view.
const side = document.querySelector(".docs-side"), here = side && side.querySelector('nav [aria-current="page"]');
if (here && here.offsetTop > side.clientHeight - 80) side.scrollTop = here.offsetTop - side.clientHeight / 2;

// The docs' search box, with its results drawn in place of the page's empty list.
const search = document.getElementById("docSearch"), results = document.getElementById("docResults");
if (search && results) {
  mount(DocSearch, { target: results.parentNode, anchor: results, props: { box: search } });
  results.remove();
}

// ---------- a few things to find, as in the app. Each stays still when motion is reduced.
// up, up, down, down, left, right, left, right, B, A
const KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"];
let konami = 0;
document.addEventListener("keydown", e => {
  if (e.target.closest && e.target.closest("input, textarea, select, [role=radio]")) { konami = 0; return; }
  const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
  konami = k === KONAMI[konami] ? konami + 1 : k === KONAMI[0] ? 1 : 0;
  if (konami === KONAMI.length) { konami = 0; confetti(); feel({ pose: "success", face: "stars" }, 4000); toast("Every store at once. A fine hoard."); }
});

// The screenshots open bigger, in the lightbox.
const shots = [...document.querySelectorAll(".hero .shot img, .gallery figure img, .unity figure img")];
if (shots.length && typeof HTMLDialogElement === "function") mount(Lightbox, { target: document.body, props: { shots } });

// the logo, poked five times on the front page
let pokes = [], tumbled = 0;
const brand = document.querySelector(".brand");
if (brand) {
  brand.addEventListener("click", e => {
    const home = /\/(index\.html)?$/.test(location.pathname) && !location.hash;
    if (!home || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    const now = Date.now();
    pokes = [...pokes.filter(t => now - t < 2500), now];
    if (pokes.length < 5) return;
    pokes = [];
    clearTimeout(tumbled);   // (the heap topples one box at a time and builds itself back up: issue #279)
    brand.classList.remove("tumble"); void brand.offsetWidth; brand.classList.add("tumble");
    feel({ pose: "problems" }, 3000, { pose: "success" }, 1600);   // (the mascot sees it)
    tumbled = setTimeout(() => brand.classList.remove("tumble"), 3600);
    toast("Careful: everything in here is somebody's treasure.");
  });
}
