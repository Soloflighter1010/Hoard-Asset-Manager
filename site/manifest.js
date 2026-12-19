// The asset manifest maker (manifest.html): asset-manifest.json from what a creator types, checked as Hoard checks one
// (hoard/asset_manifest.py, docs/ASSET-MANIFEST.md), made and saved in the browser. Nothing is sent anywhere, and
// nothing typed becomes page markup.
"use strict";

// The stores a manifest's links may be on: each one's own sites, and the pages of a buyer's own that are never kept.
const STORES = {
  booth: { hosts: ["booth.pm"], own: [/\/library\b/, /\/downloadables?\//] },
  gumroad: { hosts: ["gumroad.com"], own: [/^\/d\//, /^\/library\b/] },
  payhip: { hosts: ["payhip.com"], own: [/\/b-account\b/] },
  itch: { hosts: ["itch.io"], own: [/\/download\//, /^\/my-purchases\b/] },
  jinxxy: { hosts: ["jinxxy.com"], own: [/^\/my\//] },
};
const ID = /^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?)+$/;
const VERSION = /^[0-9A-Za-z](?:[0-9A-Za-z.+-]{0,38}[0-9A-Za-z])?$/;
const PICTURE = /\.(png|jpe?g|webp|gif)$/i;
const SITE = "https://hoard.furryup.link";   // (where the badge's Markdown shows it from, and links to)
// An element of the page, by its id.
const $ = id => document.getElementById(id);

// A field's lines, each trimmed, empty ones left out.
function lines(id) {
  return $(id).value.split(/\r?\n/).map(s => s.trim()).filter(Boolean);
}

// Whether text has control or invisible formatting characters, or spaces at its ends or in runs.
function untidy(text) {
  return /[\u0000-\u001f\u007f-\u009f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff]/.test(text)
    || text !== text.trim() || /\s{2}/.test(text);
}

// Whether a path is a plain relative one inside the asset: / between names, no "..", "." or empty parts, no drives.
function plainPath(rel) {
  if (!rel || rel.length > 1000 || rel.startsWith("/")) return false;
  return rel.split("/").every(part => part && part !== "." && part !== ".." && part === part.trim()
    && !/[<>:"\\|?*\u0000-\u001f\u007f-\u009f]/.test(part));
}

// A store link as a manifest keeps it ({store, url}), or a reason it can't be one.
function storeLink(text) {
  let u;
  try { u = new URL(text); } catch (e) { return { why: `"${text}" isn't a web address` }; }
  if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443"))
    return { why: `"${text}" isn't a plain https address` };
  const host = u.hostname.replace(/\.$/, "").toLowerCase();
  const store = Object.keys(STORES).find(s => STORES[s].hosts.some(h => host === h || host.endsWith("." + h)));
  if (!store) return { why: `"${text}" isn't on Booth, Gumroad, Payhip, itch.io or Jinxxy` };
  if (u.pathname === "/" || STORES[store].own.some(re => re.test(u.pathname)))
    return { why: `"${text}" isn't a product's public page (a library, download page or inventory is a buyer's own)` };
  return { store, url: u.origin + u.pathname.replace(/\/$/, "") };
}

// The manifest from the fields, and what's wrong with it ([] when it checks out).
function build() {
  const problems = [];
  const m = { schema_version: 1 };
  // A text field into the manifest (key), saying what's wrong with it: none, too long, or hidden characters.
  const text = (id, key, max, what) => {
    const v = $(id).value.trim();
    if (!v) problems.push(`Give ${what}.`);
    else if (v.length > max) problems.push(`${what[0].toUpperCase() + what.slice(1)} is longer than ${max} characters.`);
    else if (untidy(v)) problems.push(`${what[0].toUpperCase() + what.slice(1)} has hidden characters or extra spaces.`);
    m[key] = v;
  };
  const id = $("mfId").value.trim();
  if (!ID.test(id) || id.length > 120) problems.push("Its ID: lower case letters, digits and -, in parts joined by dots, such as your-name.asset-name.");
  m.asset_id = id;
  text("mfName", "name", 300, "its name");
  text("mfCreator", "creator", 200, "your name");
  const version = $("mfVersion").value.trim();
  if (!VERSION.test(version)) problems.push("Its version: letters, digits, dots, + and -, such as 2.4.0.");
  m.version = version;
  if ($("mfCategory").value) m.category = $("mfCategory").value;
  for (const [field, key, max, count, what] of [["mfAvatars", "compatible_avatars", 100, 50, "avatar"],
                                                ["mfNeeds", "dependencies", 200, 30, "thing it needs"]]) {
    const list = lines(field);
    if (list.length > count) problems.push(`At most ${count} of ${what}s.`);
    if (list.some(v => v.length > max || untidy(v))) problems.push(`An ${what} is too long, or has hidden characters.`);
    if (new Set(list.map(v => v.toLowerCase())).size !== list.length) problems.push(`An ${what} is given twice.`);
    if (list.length) m[key] = list;
  }
  const links = {};
  for (const line of lines("mfLinks")) {
    const got = storeLink(line);
    if (got.why) problems.push(got.why + ".");
    else if (links[got.store]) problems.push(`Two pages on the same store: give one.`);
    else links[got.store] = got.url;
  }
  if (Object.keys(links).length) m.store_links = links;
  const files = lines("mfFiles");
  if (!files.length) problems.push("List its files.");
  if (files.length > 500) problems.push("At most 500 files.");
  if (files.some(f => !plainPath(f))) problems.push("A file isn't a plain path from the top of the folder or zip (with /, no ..).");
  if (new Set(files.map(f => f.toLowerCase())).size !== files.length) problems.push("A file is listed twice.");
  if (files.some(f => f.toLowerCase() === "asset-manifest.json")) problems.push("Don't list asset-manifest.json itself.");
  const thumb = $("mfThumb").value.trim();
  if (thumb && (!plainPath(thumb) || !PICTURE.test(thumb))) problems.push("Its picture: a PNG, JPEG, WebP or GIF file's path in the asset.");
  if (thumb) m.thumbnail = thumb;
  m.files = files;
  return { m, problems };
}

// Show the manifest and what's wrong with it; offer to save it only once it checks out.
function show() {
  const { m, problems } = build();
  $("mfOut").value = JSON.stringify(m, null, 2) + "\n";
  const list = $("mfProblems");
  list.replaceChildren(...problems.map(p => Object.assign(document.createElement("li"), { textContent: p })));
  $("mfSave").disabled = $("mfCopy").disabled = problems.length > 0;
  $("badge").hidden = problems.length > 0;   // (the Hoard Ready badge: for a manifest that checks out)
  $("mfSaid").textContent = "";
}

// Save the manifest as a file, in the browser's downloads.
function save() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([$("mfOut").value], { type: "application/json" }));
  link.download = "asset-manifest.json";
  document.body.appendChild(link);
  link.click();
  setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 10000);
  $("mfSaid").textContent = "Saved. Put it at the top of your asset's folder or zip.";
}

// The Hoard Ready badge's Markdown, in the look chosen: its SVG from Hoard's website, with its words for people who
// can't see it, linked to the website.
function embed() {
  const alt = document.querySelector(".mf-badges img").alt;
  $("mfEmbed").value = `[![${alt}](${SITE}/img/${$("mfLook").value}.svg)](${SITE}/)`;
  $("mfEmbedSaid").textContent = "";
}

// Copy a box's text (the manifest's, or the badge's Markdown), saying so beside its button.
async function copy(box, said) {
  try {
    await navigator.clipboard.writeText($(box).value);
    $(said).textContent = "Copied.";
  } catch (e) {
    $(box).select();
    $(said).textContent = "Select it and copy with Ctrl+C (Cmd+C on a Mac).";
  }
}

for (const el of document.querySelectorAll(".mf-form input, .mf-form textarea:not([readonly]), .mf-form select"))
  el.addEventListener("input", show);
$("mfSave").addEventListener("click", save);
$("mfCopy").addEventListener("click", () => copy("mfOut", "mfSaid"));
$("mfLook").addEventListener("change", embed);
$("mfEmbedCopy").addEventListener("click", () => copy("mfEmbed", "mfEmbedSaid"));
show();
embed();
