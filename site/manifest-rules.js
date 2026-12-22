// The asset manifest's rules, as the website's maker (manifest.js) and the browser extension (extension/, which
// carries a copy: scripts/build_extension.py) check one: the same checks Hoard reads one with (hoard/asset_manifest.py,
// docs/ASSET-MANIFEST.md). Plain functions on plain values: no page, no network.
"use strict";

// The stores a manifest's links may be on, by their sites; a product's page there is as Hoard checks one
// (hoard/sets.py's product_link, as site/set.js's storePage does too), or Hoard leaves the whole manifest out.
const STORES = { booth: "booth.pm", gumroad: "gumroad.com", payhip: "payhip.com", itch: "itch.io" };
const STORE_NAMES = { booth: "Booth", gumroad: "Gumroad", payhip: "Payhip", itch: "itch.io" };
const NOT_A_SHOP = new Set(["www", "app", "accounts", "manage", "api", "assets", "help", "support", "checkout", "auth", "login"]);
const BOOTH_ITEM = /^\/(?:[a-z]{2}(?:-[a-z]+)?\/)?items\/\d{1,12}$/;
const ID = /^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?)+$/;
const VERSION = /^[0-9A-Za-z](?:[0-9A-Za-z.+-]{0,38}[0-9A-Za-z])?$/;
const PICTURE = /\.(png|jpe?g|webp|gif)$/i;
// Whether text has control or invisible formatting characters, or spaces at its ends or in runs, or isn't in its
// composed form (NFC: a name pasted from a Mac's file name can be decomposed), as Hoard's check has it.
function untidy(text) {
  return /\p{C}/u.test(text) || text.normalize("NFC") !== text || text !== text.trim() || text.includes("  ");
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
  const host = u.hostname.replace(/\.$/, "").toLowerCase(), path = u.pathname.replace(/\/+$/, "");
  if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443") || !/^[\x00-\x7f]*$/.test(host))
    return { why: `"${text}" isn't a plain https address` };
  const store = Object.keys(STORES).find(s => host === STORES[s] || host.endsWith("." + STORES[s]));
  if (!store) return { why: `"${text}" isn't on Booth, Gumroad, Payhip or itch.io` };
  const dot = host.indexOf("."), name = host.slice(0, dot), rest = host.slice(dot + 1);
  // A shop's own site on a store (<shop>.booth.pm), never one of the store's own (www., accounts., ...)
  const shop = site => rest === site && /^[a-z0-9-]{1,63}$/.test(name) && !NOT_A_SHOP.has(name);
  // The store's own site, with or without www.
  const on = site => host === site || host === "www." + site;
  const ok = store === "booth" ? (on("booth.pm") && BOOTH_ITEM.test(path)) || (shop("booth.pm") && (!path || BOOTH_ITEM.test(path)))
    : store === "gumroad" ? ((on("gumroad.com") || shop("gumroad.com")) && /^\/l\/[A-Za-z0-9_-]{1,80}$/.test(path)) || (shop("gumroad.com") && !path)
    : store === "payhip" ? on("payhip.com") && /^\/b\/[A-Za-z0-9]{1,20}$/.test(path)
    : shop("itch.io") && (!path || /^\/[A-Za-z0-9_-]{1,120}$/.test(path));
  if (!ok)
    return { why: `"${text}" isn't a product's public page on ${STORE_NAMES[store]} (a search, a library or a download page isn't one)` };
  return { store, url: store === "booth" && on("booth.pm") && path.startsWith("/items/") ? `https://${host}/en${path}` : `https://${host}${path}` };
}

// The manifest from what was given (each a string, or a list of lines), and what's wrong with it ([] when it checks
// out): the website's maker and the browser extension (extension/) both use this, so they say the same things.
function checkManifest(given) {
  const problems = [];
  const m = { schema_version: 1 };
  // A text value into the manifest (key), saying what's wrong with it: none, too long, or hidden characters.
  const text = (value, key, max, what) => {
    const v = String(value || "").trim();
    if (!v) problems.push(`Give ${what}.`);
    else if (v.length > max) problems.push(`${what[0].toUpperCase() + what.slice(1)} is longer than ${max} characters.`);
    else if (untidy(v)) problems.push(`${what[0].toUpperCase() + what.slice(1)} has hidden characters or extra spaces.`);
    m[key] = v;
  };
  // A list of lines, each trimmed, empty ones left out.
  const list = value => (Array.isArray(value) ? value : String(value || "").split(/\r?\n/)).map(s => String(s).trim()).filter(Boolean);
  const id = String(given.id || "").trim();
  if (!ID.test(id) || id.length > 120) problems.push("Its ID: lower case letters, digits and -, in parts joined by dots, such as your-name.asset-name.");
  m.asset_id = id;
  text(given.name, "name", 300, "its name");
  text(given.creator, "creator", 200, "your name");
  const version = String(given.version || "").trim();
  if (!VERSION.test(version)) problems.push("Its version: letters, digits, dots, + and -, such as 2.4.0.");
  m.version = version;
  if (given.category) m.category = given.category;
  for (const [value, key, max, count, what] of [[given.avatars, "compatible_avatars", 100, 50, "avatar"],
                                                [given.needs, "dependencies", 200, 30, "thing it needs"]]) {
    const items = list(value);
    if (items.length > count) problems.push(`At most ${count} of ${what}s.`);
    if (items.some(v => v.length > max || untidy(v))) problems.push(`An ${what} is too long, or has hidden characters.`);
    if (new Set(items.map(v => v.toLowerCase())).size !== items.length) problems.push(`An ${what} is given twice.`);
    if (items.length) m[key] = items;
  }
  const links = {};
  for (const line of list(given.links)) {
    const got = storeLink(line);
    if (got.why) problems.push(got.why + ".");
    else if (links[got.store]) problems.push(`Two pages on the same store: give one.`);
    else links[got.store] = got.url;
  }
  if (Object.keys(links).length) m.store_links = links;
  const files = list(given.files);
  if (!files.length) problems.push("List its files.");
  if (files.length > 500) problems.push("At most 500 files.");
  if (files.some(f => !plainPath(f))) problems.push("A file isn't a plain path from the top of the folder or zip (with /, no ..).");
  if (new Set(files.map(f => f.toLowerCase())).size !== files.length) problems.push("A file is listed twice.");
  if (files.some(f => f.toLowerCase() === "asset-manifest.json")) problems.push("Don't list asset-manifest.json itself.");
  const thumb = String(given.thumb || "").trim();
  if (thumb && (!plainPath(thumb) || !PICTURE.test(thumb))) problems.push("Its picture: a PNG, JPEG, WebP or GIF file's path in the asset.");
  if (thumb) m.thumbnail = thumb;
  m.files = files;
  return { m, problems };
}
