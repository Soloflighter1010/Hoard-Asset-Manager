// The guide: an asset-manifest.json for your product in four steps, starting from what Hoard's button read on its
// store page (background.js puts it in this page's address, after #): the page, your files, about it, check and save.
// It checks the manifest with the website maker's rules (manifest-rules.js, Hoard's own checks), and saves it as a
// file in your downloads. Files are only read by name, here; nothing is sent anywhere, and nothing becomes markup.
"use strict";
const ext = globalThis.browser || globalThis.chrome;
// A message in your browser's language (_locales), $1... filled in; its key when there's none.
const t = (key, ...subs) => (ext && ext.i18n && ext.i18n.getMessage(key, subs.map(String))) || key;
// An element of the page, by its id.
const $ = id => document.getElementById(id);
const STORE_NAMES = { booth: "Booth", gumroad: "Gumroad", payhip: "Payhip", itch: "itch.io" };
// What the rules say, in your language where it's a fixed sentence (the rest stay as Hoard says them, in English)
const PROBLEMS = {
  "Its ID: lower case letters, digits and -, in parts joined by dots, such as your-name.asset-name.": "pId",
  "Give its name.": "pNoName", "Give your name.": "pNoCreator", "List its files.": "pNoFiles",
  "Its version: letters, digits, dots, + and -, such as 2.4.0.": "pVersion", "At most 500 files.": "pTooMany",
  "A file isn't a plain path from the top of the folder or zip (with /, no ..).": "pPath",
  "A file is listed twice.": "pTwice", "Don't list asset-manifest.json itself.": "pSelf",
  "Its picture: a PNG, JPEG, WebP or GIF file's path in the asset.": "pPicture",
  "Two pages on the same store: give one.": "pTwoPages",
};
const CLUTTER = /(^|\/)(\.ds_store|thumbs\.db|desktop\.ini|__macosx\/.*)$/i;   // (systems' own files, never the product's)

let read = {};
try { read = JSON.parse(decodeURIComponent(location.hash.slice(1)) || "{}") || {}; } catch (e) { read = {}; }
let step = 0, files = [], chosen = new Set(), idTyped = false, fileVersion = "";

// A part of an asset_id: lower case letters, digits and -.
function idPart(s) {
  return String(s || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 63).replace(/-+$/, "");
}
// The ID it gets while you haven't typed one: yours, then the product's (else the store's, then its page's number).
function suggestedId() {
  const mine = idPart($("fCreator").value), its = idPart($("fName").value);
  if (mine && its) return `${mine}.${its}`;
  const num = (($("fLink").value.match(/\/items\/(\d+)/) || [])[1]) || "";
  return read.store && num ? `${read.store}.${num}` : "";
}
// The highest version in the files' names (Jacket_v2.4.unitypackage: 2.4), or "".
function versionInNames(names) {
  const found = names.flatMap(n => [...n.replace(/\.[^./]+$/, "").matchAll(/(?<![0-9A-Za-z.])[vV]?(\d{1,4}(?:\.\d{1,4}){1,3})(?![0-9])/g)].map(m => m[1]));
  return found.sort((a, b) => { const x = a.split(".").map(Number), y = b.split(".").map(Number);
    for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] || 0) !== (y[i] || 0)) return (y[i] || 0) - (x[i] || 0); return 0; })[0] || "";
}
// The manifest from every step's fields, and what's wrong with it (manifest-rules.js).
function current() {
  return checkManifest({ id: $("fId").value || suggestedId(), name: $("fName").value, creator: $("fCreator").value,
                         version: $("fVersion").value, category: $("fCategory").value, avatars: $("fAvatars").value,
                         needs: $("fNeeds").value, links: $("fLink").value, files: files.filter(f => chosen.has(f)),
                         thumb: $("fThumb").value });
}
// Show one step, and what the last one says: the manifest, and what's wrong with it.
function show(n) {
  step = Math.max(0, Math.min(3, n));
  for (let i = 0; i < 4; i++) $(`step${i}`).hidden = i !== step;
  for (const b of document.querySelectorAll("[data-go]")) {
    if (+b.dataset.go === step) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
  }
  $("back").disabled = step === 0;
  $("next").hidden = step === 3;
  if (step === 2 && !idTyped) $("fId").value = suggestedId();
  if (step === 3) check();
  window.scrollTo(0, 0);
}
// Check the manifest and show it, with what's wrong; Save and the badge only once it checks out.
function check() {
  const { m, problems } = current();
  $("out").value = JSON.stringify(m, null, 2) + "\n";
  $("problems").replaceChildren(...problems.map(p => Object.assign(document.createElement("li"), { textContent: PROBLEMS[p] ? t(PROBLEMS[p]) : p })));
  $("checksOut").hidden = problems.length > 0;
  $("save").disabled = problems.length > 0;
  $("badge").hidden = problems.length > 0;
  $("saveSaid").textContent = "";
}
// The files chosen (a folder's or a zip's), as paths from the top of the product: one top folder they all share is
// left out, as Hoard reads a zip made with one; the systems' own clutter and asset-manifest.json itself too.
function useFiles(names) {
  names = names.map(n => n.replace(/\\/g, "/")).filter(n => n && !n.endsWith("/"));
  const tops = new Set(names.map(n => n.split("/")[0]));
  if (tops.size === 1 && names.every(n => n.includes("/"))) names = names.map(n => n.slice(n.indexOf("/") + 1));
  files = names.filter(n => !CLUTTER.test(n) && n.toLowerCase() !== "asset-manifest.json").slice(0, 2000);
  chosen = new Set(files);
  fileVersion = versionInNames(files);
  drawFiles();
  if (!$("fVersion").value && (read.version || fileVersion)) $("fVersion").value = fileVersion || read.version;
  sayVersion();
}
// The list of files to tick, and the pictures among them to choose from.
function drawFiles() {
  $("filesBox").hidden = !files.length;
  $("filesCount").textContent = t("filesCount", chosen.size, files.length);
  $("filesList").replaceChildren(...files.map(f => {
    const li = document.createElement("li"), label = document.createElement("label"), box = document.createElement("input");
    box.type = "checkbox"; box.checked = chosen.has(f);
    box.addEventListener("change", () => { box.checked ? chosen.add(f) : chosen.delete(f); $("filesCount").textContent = t("filesCount", chosen.size, files.length); });
    const name = document.createElement("span"); name.textContent = f; name.translate = false;
    label.append(box, name); li.append(label); return li;
  }));
  const pictures = files.filter(f => /\.(png|jpe?g|webp|gif)$/i.test(f));
  const keep = $("fThumb").value;
  $("fThumb").replaceChildren($("fThumb").options[0], ...pictures.map(p => Object.assign(document.createElement("option"), { value: p, textContent: p })));
  $("fThumb").value = pictures.includes(keep) ? keep : pictures.find(p => /preview|thumb|cover|サムネ|main/i.test(p)) || pictures[0] || "";
}
// Where the version came from, to check it.
function sayVersion() {
  $("versionSaid").textContent = read.version && $("fVersion").value === read.version ? t("versionFromPage", read.version)
    : fileVersion && $("fVersion").value === fileVersion ? t("versionFromFiles", fileVersion) : "";
}
// Save the manifest as a file, in the browser's downloads.
function save() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([$("out").value], { type: "application/json" }));
  link.download = "asset-manifest.json";
  document.body.append(link);
  link.click();
  setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 10000);
  $("saveSaid").textContent = t("saved");
}
// Copy the manifest's text.
async function copy() {
  try { await navigator.clipboard.writeText($("out").value); $("saveSaid").textContent = t("copied"); }
  catch (e) { $("out").select(); $("saveSaid").textContent = t("copyByHand"); }
}

// What the page said, in the first step's fields; and why, when it wasn't a product's page.
for (const el of document.querySelectorAll("[data-i18n]")) el.textContent = t(el.dataset.i18n);
document.title = t("guideTitle");
document.documentElement.lang = (ext && ext.i18n && ext.i18n.getUILanguage && ext.i18n.getUILanguage()) || "en";
$("fStore").value = STORE_NAMES[read.store] || "";
$("fLink").value = read.isProduct ? read.url || "" : "";
$("fName").value = read.name || "";
$("fCreator").value = read.creator || "";
$("pageSaid").textContent = read.error ? t(read.error === "jinxxy" ? "noJinxxy" : "unreadable") + " " + t("fillYourself")
  : !read.store || !read.isProduct ? t("notProduct") + " " + t("fillYourself") : t("pageIntro");

$("fFolder").addEventListener("change", e => {
  useFiles([...e.target.files].map(f => f.webkitRelativePath || f.name));
  $("filesSaid").textContent = "";
});
$("fZip").addEventListener("change", async e => {
  const file = e.target.files[0];
  if (!file) return;
  const got = zipNames(new Uint8Array(await file.arrayBuffer()));
  $("filesSaid").textContent = got.error ? t(got.error === "toobig" ? "zipTooBig" : "notZip") : "";
  if (!got.error) useFiles(got.names);
});
$("filesAll").addEventListener("click", () => { chosen = new Set(files); drawFiles(); });
$("filesNone").addEventListener("click", () => { chosen = new Set(); drawFiles(); });
$("fId").addEventListener("input", () => { idTyped = $("fId").value.trim() !== ""; });
$("fVersion").addEventListener("input", sayVersion);
for (const b of document.querySelectorAll("[data-go]")) b.addEventListener("click", () => show(+b.dataset.go));
$("back").addEventListener("click", () => show(step - 1));
$("next").addEventListener("click", () => show(step + 1));
$("save").addEventListener("click", save);
$("copy").addEventListener("click", copy);
show(0);
