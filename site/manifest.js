// The asset manifest maker (manifest.html): asset-manifest.json from what a creator types, checked as Hoard checks one
// (manifest-rules.js: hoard/asset_manifest.py's checks, docs/ASSET-MANIFEST.md), made and saved in the browser.
// Nothing is sent anywhere, and nothing typed becomes page markup.
"use strict";

const SITE = "https://hoard.furryup.link";   // (where the badge's Markdown shows it from, and links to)
// An element of the page, by its id.
const $ = id => document.getElementById(id);

// The manifest from the fields, and what's wrong with it ([] when it checks out): manifest-rules.js's checks.
function build() {
  return checkManifest({ id: $("mfId").value, name: $("mfName").value, creator: $("mfCreator").value,
                         version: $("mfVersion").value, category: $("mfCategory").value, avatars: $("mfAvatars").value,
                         needs: $("mfNeeds").value, links: $("mfLinks").value, files: $("mfFiles").value,
                         thumb: $("mfThumb").value });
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
