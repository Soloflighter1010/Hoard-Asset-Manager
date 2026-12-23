// The asset manifest maker (manifest.html): asset-manifest.json in four steps. Your files (a folder or zip you sell,
// read by name here; its picture, to show it; or a manifest you have, to check or change), about it, check and save
// (manifest-rules.js: hoard/asset_manifest.py's checks, docs/ASSET-MANIFEST.md), and try it in Hoard's demo, which
// shows it in Local as a buyer's Hoard does (site/demo/demo.js: handed over in localStorage for a moment). Nothing is
// sent anywhere, and nothing chosen or typed becomes page markup.
"use strict";

const SITE = "https://hoard.furryup.link";   // (where the badge's Markdown shows it from, and links to)
const { checkManifest, readManifest, assetFrom, manifestOf, pictureKind } = HoardManifest;
const TRY = "hoard-demo-try";               // (what the demo reads, once: site/demo/demo.js)
const PICTURE_MAX = 20 * 1024 * 1024;        // the biggest picture shown here (local.MAX_PICTURE: Hoard keeps no bigger)
const HANDED_PICTURE_MAX = 2 * 1024 * 1024;  // ...and handed to the demo (it goes through localStorage)
const IMAGE = /\.(png|jpe?g|webp|gif)$/i;
const EXAMPLE_PICTURE = "examples/hoard-mascot-sticker.png";
// Hoard's example product's manifest (examples/hoard-mascot-sticker/asset-manifest.json: tests/test_site.py keeps them
// the same), to start from
const EXAMPLE = { schema_version: 1, asset_id: "hoard.mascot-sticker", name: "Hoard Mascot Sticker", creator: "Hoard",
                  version: "1.0.0", category: "Texture", thumbnail: "preview.png",
                  files: ["HoardMascotSticker.unitypackage", "preview.png", "README.txt"] };
// An element of the page, by its id.
const $ = id => document.getElementById(id);

// What was chosen in step 1: the asset (assetFrom's, with base: where the manifest goes in it), or the example;
// chosenAt counts the choices, so a picture shown is known by the choice it's from; pictureAsked, its reads
let chosen = null, chosenAt = 0, shownPicture = "", pictureAsked = 0;

// Step 1's choice (null for a manifest alone, which has no files beside it).
function choose(value) {
  chosen = value;
  chosenAt++;
}

// The manifest from the fields, and what's wrong with it ([] when it checks out): manifest-rules.js's checks.
function build() {
  return checkManifest({ id: $("mfId").value || suggestedId(), name: $("mfName").value, creator: $("mfCreator").value,
                         version: $("mfVersion").value, category: $("mfCategory").value, avatars: $("mfAvatars").value,
                         needs: $("mfNeeds").value, links: $("mfLinks").value, files: $("mfFiles").value,
                         thumb: $("mfThumb").value });
}

// A part of an ID: lower case letters, digits and -, from a name (accents taken off).
function idPart(text) {
  return String(text || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 63).replace(/-+$/, "");
}
// The ID its name and yours suggest (yours, then the asset's), or "".
function suggestedId() {
  const a = idPart($("mfCreator").value), b = idPart($("mfName").value);
  return a && b ? `${a}.${b}` : "";
}

// The highest version in file names (Jacket_v2.4.unitypackage: 2.4), or "".
function versionIn(names) {
  let best = "";
  // Two versions compared by their numbers, part by part.
  const newer = (a, b) => { const x = a.split(".").map(Number), y = b.split(".").map(Number);
                            for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
                            return false; };
  for (const name of names)
    for (const hit of name.split("/").pop().matchAll(/(?:^|[^0-9A-Za-z])v?(\d{1,4}(?:\.\d{1,4}){1,3})(?![0-9])/gi))
      if (!best || newer(hit[1], best)) best = hit[1];
  return best;
}

// Show the manifest and what's wrong with it (a file it lists that isn't in the folder or zip chosen too, as Hoard
// says); offer to save and try it only once it checks out.
function show() {
  $("mfId").placeholder = suggestedId() || "example-creator.cyberpunk-jacket";
  let { m, problems } = build();
  if (!problems.length && chosen && chosen.asset) problems = readManifest(JSON.stringify(m), chosen.names).problems;
  $("mfOut").value = JSON.stringify(m, null, 2) + "\n";
  const list = $("mfProblems");
  list.replaceChildren(...problems.map(p => Object.assign(document.createElement("li"), { textContent: p })));
  $("mfOk").hidden = problems.length > 0;
  $("mfSave").disabled = $("mfCopy").disabled = $("mfTry").disabled = problems.length > 0;
  $("badge").hidden = problems.length > 0;   // (the Hoard Ready badge: for a manifest that checks out)
  $("mfSaid").textContent = "";
  showPicture();
}

// Its picture, shown under its field: the file it names in what was chosen (or the example's), when it's a picture
// Hoard keeps for a tile (PNG, JPEG or WebP, by its bytes), else none. Only the newest read is shown.
async function showPicture() {
  const name = $("mfThumb").value.trim(), img = $("mfThumbShown"), key = `${chosenAt}\n${name}`, asked = ++pictureAsked;
  if (key === shownPicture) return;   // (shown already)
  let src = "";
  if (chosen && chosen.example && name === EXAMPLE.thumbnail) src = EXAMPLE_PICTURE;
  else if (chosen && chosen.asset && IMAGE.test(name)) {
    const bytes = await chosen.asset.read(chosen.base + name, PICTURE_MAX);
    if (asked !== pictureAsked) return;   // (another was asked for since)
    const kind = pictureKind(bytes);
    if (kind) src = URL.createObjectURL(new Blob([bytes], { type: kind }));
  }
  if (img.src.startsWith("blob:")) URL.revokeObjectURL(img.src);
  shownPicture = src ? key : "";
  img.hidden = !src;
  if (src) { img.src = src; img.alt = `Its picture: ${name}`; } else img.removeAttribute("src");
}

// Put a manifest's values in the fields (given: what it says, checked or not), and show it.
function fill(given) {
  // a list's text entries, one to a line
  const lines = v => (Array.isArray(v) ? v : []).filter(x => typeof x === "string").join("\n");
  // a value that's text, or nothing
  const text = v => typeof v === "string" ? v : "";
  $("mfName").value = text(given.name);
  $("mfCreator").value = text(given.creator);
  $("mfId").value = text(given.asset_id);
  $("mfVersion").value = text(given.version);
  $("mfCategory").value = [...$("mfCategory").options].some(o => o.value === given.category) ? given.category : "";
  $("mfAvatars").value = lines(given.compatible_avatars);
  $("mfNeeds").value = lines(given.dependencies);
  $("mfFiles").value = lines(given.files);
  $("mfThumb").value = text(given.thumbnail);
  $("mfLinks").value = given.store_links && typeof given.store_links === "object" ? Object.values(given.store_links).filter(x => typeof x === "string").join("\n") : "";
  show();
}

// The pictures among the files, offered for Its picture.
function offerPictures(names) {
  $("mfPictures").replaceChildren(...names.filter(n => IMAGE.test(n)).slice(0, 200).map(n => Object.assign(document.createElement("option"), { value: n })));
}

// Step 1: a folder or zip you chose. Its files listed from where the manifest goes (a zip's one top folder, when its
// files are all in one), its picture and version suggested, or its own manifest put in the fields.
async function useAsset(files) {
  const said = $("mfFilesSaid");
  said.textContent = "Reading its file names, here in your browser…";
  let asset;
  try { asset = await assetFrom(files); } catch (e) { asset = { error: "notzip" }; }
  if (asset.error) {
    said.textContent = asset.error === "empty" ? "That folder has no files in it."
      : asset.error === "names" ? "That zip's file names aren't saved as UTF-8, so Hoard would read them differently. Make it again with a tool that saves names as UTF-8."
      : asset.error === "toobig" ? "That zip can't be read here: it's too big, or keeps its list of files elsewhere. List its files below by hand."
      : "That isn't a zip Hoard can read.";
    return;
  }
  // (a zip of one folder, without a manifest yet: the manifest goes in that folder, as Hoard looks for it there)
  let names = asset.names, base = "";
  const tops = new Set(names.map(n => n.split("/")[0]));
  if (asset.zip && !asset.base && asset.manifest === null && !asset.manifestProblem && tops.size === 1 && names.every(n => n.includes("/"))) {
    base = `${[...tops][0]}/`;
    names = names.map(n => n.slice(base.length));
  }
  choose({ asset, base, names });
  offerPictures(names);
  const folder = asset.base || base;
  $("mfWhere").textContent = asset.zip
    ? folder ? `Put it in the zip's “${folder.replace(/\/$/, "")}” folder, beside its files.` : "Put it at the top of your zip, beside its files."
    : `Put it at the top of your “${asset.name}” folder, beside its files.`;
  if (asset.manifest !== null || asset.manifestProblem) {
    const { m, problems } = asset.manifestProblem ? { m: null, problems: [asset.manifestProblem] } : readManifest(asset.manifest, names);
    let given = m;
    if (!given && asset.manifest !== null) try { given = JSON.parse(asset.manifest.replace(/^\uFEFF/, "")); } catch (e) { given = null; }
    // (what it says, to fix; or, for one that can't be read as a manifest, its files alone, to start again from)
    fill(given && typeof given === "object" && !Array.isArray(given) ? given : { files: names });
    said.textContent = !problems.length ? `It has an asset-manifest.json already, and it checks out: here's what it says. Change what you like and save it again.`
      : `It has an asset-manifest.json, which doesn't check out: ${problems.slice(0, 3).join(" ")}${problems.length > 3 ? " …" : ""}`;
    return;
  }
  $("mfFiles").value = names.join("\n");
  if (!$("mfName").value.trim()) $("mfName").value = (asset.name || "").replace(/[_]+/g, " ").trim().slice(0, 300);
  if (!$("mfVersion").value.trim()) $("mfVersion").value = versionIn(names);
  if (!$("mfThumb").value.trim()) {
    const pictures = names.filter(n => IMAGE.test(n));
    $("mfThumb").value = pictures.find(n => /(preview|thumb|cover|icon)/i.test(n.split("/").pop())) || pictures.find(n => !n.includes("/")) || pictures[0] || "";
  }
  said.textContent = `${names.length} file${names.length === 1 ? "" : "s"} listed in step 2${$("mfThumb").value ? ", its picture chosen" : ""}${$("mfVersion").value ? `, and version ${$("mfVersion").value} from its file names` : ""}. Fill in the rest there.`;
  show();
}

// Step 1: a manifest you have, opened to check or change (one that isn't JSON leaves the fields empty).
async function useManifest(file) {
  const taken = manifestOf(file.size <= 64 * 1024 ? new Uint8Array(await file.arrayBuffer()) : null, file.size);
  const { m, problems } = taken.problem ? { m: null, problems: [taken.problem] } : readManifest(taken.text, null);
  let given = m;
  if (!given && !taken.problem) try { given = JSON.parse(taken.text.replace(/^\uFEFF/, "")); } catch (e) { given = null; }
  if (Array.isArray(given) || typeof given !== "object") given = null;
  choose(null);
  fill(given || {});
  $("mfFilesSaid").textContent = !problems.length ? "It checks out: here's what it says, to change if you like."
    : `${problems.slice(0, 3).join(" ")}${problems.length > 3 ? " …" : ""}${given ? " What it says is in step 2, to fix." : ""}`;
}

// Bytes as a data: address (a picture handed to the demo).
function dataUrl(bytes, type) {
  let text = "";
  for (let i = 0; i < bytes.length; i += 0x8000) text += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return `data:${type};base64,${btoa(text)}`;
}

// The picture to hand to the demo: the file it names in what was chosen, or the example's (drawn from its picture on
// the page), as a data: address; "" when there's none or it's too big to hand over.
async function pictureForDemo(name) {
  if (!name) return "";
  if (chosen && chosen.example && name === EXAMPLE.thumbnail) {
    const img = $("mfThumbShown");
    if (!img.complete || !img.naturalWidth) return "";
    const canvas = Object.assign(document.createElement("canvas"), { width: img.naturalWidth, height: img.naturalHeight });
    canvas.getContext("2d").drawImage(img, 0, 0);
    return canvas.toDataURL("image/png");
  }
  if (!chosen || !chosen.asset) return "";
  const bytes = await chosen.asset.read(chosen.base + name, HANDED_PICTURE_MAX);
  const kind = pictureKind(bytes);   // (as Hoard keeps one: PNG, JPEG or WebP, by its bytes)
  return kind ? dataUrl(bytes, kind) : "";
}

// Step 4: try it in Hoard's demo, in this tab: the manifest, the names of the files beside it in what was chosen (so
// the demo checks they're there, as Hoard does) and its picture, handed over in localStorage, read once by the demo and taken away.
async function tryIt() {
  const { m, problems } = build();
  if (problems.length) return;
  const said = $("mfTrySaid");
  said.textContent = "Opening Hoard's demo…";
  const names = chosen && chosen.asset ? chosen.names : null;   // (the example's: not chosen, so not checked)
  const handed = { text: $("mfOut").value, names, name: (chosen && chosen.asset && chosen.asset.name) || m.name, at: Date.now(),
                   picture: await pictureForDemo(m.thumbnail || "") };
  try {
    localStorage.setItem(TRY, JSON.stringify(handed));
  } catch (e) {
    try { localStorage.setItem(TRY, JSON.stringify({ ...handed, picture: "" })); }
    catch (e2) { said.textContent = "Your browser won't keep it for the demo (its storage is off or full). Use Add your own in the demo instead."; return; }
  }
  location.href = "demo/downloads#store=Local&try";
}

// Save the manifest as a file, in the browser's downloads.
function save() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([$("mfOut").value], { type: "application/json" }));
  link.download = "asset-manifest.json";
  document.body.appendChild(link);
  link.click();
  setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 10000);
  $("mfSaid").textContent = "Saved, as asset-manifest.json. " + $("mfWhere").textContent;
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
// The pickers open from buttons, which a keyboard reaches (a file input that's hidden is never focused).
for (const [button, input] of [["mfChooseFolder", "mfFolderIn"], ["mfChooseZip", "mfZipIn"], ["mfChooseJson", "mfJsonIn"]])
  $(button).addEventListener("click", () => $(input).click());
$("mfFolderIn").addEventListener("change", e => { if (e.target.files.length) useAsset(e.target.files); e.target.value = ""; });
$("mfZipIn").addEventListener("change", e => { if (e.target.files.length) useAsset(e.target.files); e.target.value = ""; });
$("mfJsonIn").addEventListener("change", e => { if (e.target.files.length) useManifest(e.target.files[0]); e.target.value = ""; });
$("mfExample").addEventListener("click", () => {
  choose({ example: true });
  offerPictures(EXAMPLE.files);
  $("mfWhere").textContent = "Put it at the top of the product's folder, beside its files, as the example's zip has it.";
  fill(EXAMPLE);
  $("mfFilesSaid").textContent = "The example's manifest is in step 2. Change it to make it yours, or try it in step 4.";
  $("make").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
});
$("mfSave").addEventListener("click", save);
$("mfCopy").addEventListener("click", () => copy("mfOut", "mfSaid"));
$("mfTry").addEventListener("click", tryIt);
$("mfLook").addEventListener("change", embed);
$("mfEmbedCopy").addEventListener("click", () => copy("mfEmbed", "mfEmbedSaid"));
show();
embed();
