// The set viewer's checks (set.html, site-ui/SetPage.svelte draws it): a set someone shared from Hoard, read from the
// code after the page's "#". The code is the set itself (hoard/sets.py, share_code): a browser never sends what's after
// "#" anywhere, so the set is read here, in the page, and nothing about it reaches this site. Each product's picture
// comes from its store's own image host, and the sharer's photos from the photo sites they're on: only those hosts,
// checked here as Hoard checks them, and allowed by the page's Content-Security-Policy. Nothing from the code becomes
// page markup: the page shows each value as text.
// A short link ("S1.<id>.<key>", hoard/shortlinks.py) is a set kept locked on Hoard's share server for 14 days:
// it's fetched from there by its id, and unlocked here with its key, which is never sent anywhere.
// Nothing here draws anything, so the tests run it in Node.js as it is.
import { LANG, LOCALE, tr } from "./say.js";

export const STORES = { booth: "Booth", gumroad: "Gumroad", jinxxy: "Jinxxy", payhip: "Payhip", itch: "itch.io" };
export const STORE_IMAGE_HOSTS = { booth: ["booth.pximg.net"], gumroad: ["public-files.gumroad.com"], jinxxy: [],
                                   payhip: ["images.payhip.com"], itch: ["img.itch.zone"] };
export const PHOTO_HOSTS = ["i.imgur.com", "i.gyazo.com", "pbs.twimg.com", "cdn.bsky.app", "i.redd.it", "i.postimg.cc", "i.ibb.co",
                            "cdn.discordapp.com", "media.discordapp.net", "booth.pximg.net", "img.itch.zone",
                            "public-files.gumroad.com"];
export const PREFIX = "H1.", MAX_CODE = 256 * 1024, MAX_JSON = 1024 * 1024, MAX_ITEMS = 500, MAX_PHOTOS = 8, MAX_MARKS = 30;
export const SHARE_SERVER = "https://hoard-share.furryup.link";
export const SHORT = /^S1\.([0-9A-Za-z]{10})\.([A-Za-z0-9_-]{22})$/;
export const HOARD_LINK_MAX = 2000;   // the longest hoard:// link a browser hands to Hoard (hoardLink)

// an https address, with no user name or other port, on one of these hosts (or a subdomain, for a store's site)
export function https(value, hosts, subdomains) {
  if (typeof value !== "string" || value.length > 600) return "";
  let u;
  try { u = new URL(value); } catch (e) { return ""; }
  const host = u.hostname.replace(/\.$/, "").toLowerCase();
  if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443")) return "";
  return hosts.some(h => host === h || (subdomains && host.endsWith("." + h))) ? u.href : "";
}
// A product's public page on its store, or its creator's, as hoard/sets.py's product_link checks it: never a page
// of the buyer's own (a Gumroad purchase's download page, gumroad.com/d/..., which opens its files for whoever has
// it; Jinxxy's inventory; an itch.io download page and its key). A set shared from Hoard 4.2.0 can carry those:
// they're not shown.
const NOT_A_SHOP = new Set(["www", "app", "accounts", "manage", "api", "assets", "help", "support", "checkout", "auth", "login"]);
const JINXXY_NOT_A_CREATOR = new Set(["my", "market", "api", "auth", "cart", "checkout", "about", "login", "signup", "settings",
  "search", "help", "support", "feedback", "terms-of-service", "privacy-policy", "refund-policy", "_next", "static", "admin"]);
const BOOTH_ITEM = /^\/(?:[a-z]{2}(?:-[a-z]+)?\/)?items\/\d{1,12}$/;
// A product's link, only when it's to the store's own site (a product or shop page there), else "".
export function storePage(store, value) {
  if (typeof value !== "string" || value.length > 600) return "";
  let u;
  try { u = new URL(value); } catch (e) { return ""; }
  const host = u.hostname.replace(/\.$/, "").toLowerCase(), path = u.pathname.replace(/\/+$/, "");
  if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443") || !/^[\x00-\x7f]*$/.test(host)) return "";
  const dot = host.indexOf("."), name = host.slice(0, dot), rest = host.slice(dot + 1);
  // Whether the address is a shop's own address on a store's site.
  const shop = site => rest === site && /^[a-z0-9-]{1,63}$/.test(name) && !NOT_A_SHOP.has(name);
  // Whether the address is on a store's site.
  const on = site => host === site || host === "www." + site;
  const segs = path ? path.split("/").slice(1) : [];
  const ok = store === "booth" ? (on("booth.pm") && BOOTH_ITEM.test(path)) || (shop("booth.pm") && (!path || BOOTH_ITEM.test(path)))
    : store === "gumroad" ? ((on("gumroad.com") || shop("gumroad.com")) && /^\/l\/[A-Za-z0-9_-]{1,80}$/.test(path)) || (shop("gumroad.com") && !path)
    : store === "jinxxy" ? on("jinxxy.com") && segs.length >= 1 && segs.length <= 2 && segs.every(x => /^[A-Za-z0-9_.~-]{1,120}$/.test(x))
        && !JINXXY_NOT_A_CREATOR.has(segs[0].toLowerCase()) && (segs.length === 1 || !["products", "lists", "posts"].includes(segs[1].toLowerCase()))
    : store === "payhip" ? on("payhip.com") && /^\/b\/[A-Za-z0-9]{1,20}$/.test(path)
    : store === "itch" ? shop("itch.io") && (!path || /^\/[A-Za-z0-9_-]{1,120}$/.test(path)) : false;
  if (ok && store === "booth" && on("booth.pm") && path.startsWith("/items/")) return `https://${host}/en${path}`;   // (as Hoard does)
  return ok ? `https://${host}${path}` : "";
}
// A value as plain text of at most n characters, or "".
export const text = (v, n) => typeof v === "string" ? v.normalize("NFC").replace(/[\p{Cc}\p{Cf}]/gu, " ").replace(/\s+/g, " ").trim().slice(0, n) : "";
// A set's note: at most 20 lines, as plain text.
export const note = v => typeof v === "string" ? v.split(/\r?\n/).slice(0, 20).map(l => text(l, 1000)).join("\n").trim().slice(0, 1000) : "";

// A set from its code: decompressed and checked. Throws when it isn't one.
export async function unpack(code) {
  code = code.replace(/\s+/g, "");
  if (!code.startsWith(PREFIX) || code.length > MAX_CODE) throw new Error("not a code");
  const b64 = code.slice(PREFIX.length).replace(/-/g, "+").replace(/_/g, "/");
  const bytes = Uint8Array.from(atob(b64 + "===".slice((b64.length + 3) % 4)), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  const reader = stream.getReader(), parts = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > MAX_JSON) { reader.cancel(); throw new Error("too large"); }
    parts.push(value);
  }
  return JSON.parse(new TextDecoder().decode(await new Blob(parts).arrayBuffer()));
}
// A product's price when the set was shared (issue #468): [its words, the amount, the currency], as hoard/sets.py's
// clean_price checks it; null for none (an older link, or one Hoard hadn't read a price for).
function price(given) {
  if (!Array.isArray(given) || given.length !== 3) return null;
  const [words, amount, currency] = given;
  if (!text(words, 40) || typeof amount !== "number" || !(amount >= 0 && amount < 1e9) || typeof currency !== "string" ||
      !/^([A-Z]{3})?$/.test(currency)) return null;
  return { text: text(words, 40), amount, currency };
}
// A product's own tags (its creator's, from its store: issue #469), as hoard/sets.py's shared_tags keeps them.
function tagsOf(given) {
  const out = [];
  for (const t of Array.isArray(given) ? given : []) {
    const tag = text(t, 30);
    if (tag && !out.includes(tag)) out.push(tag);
    if (out.length >= 8) break;
  }
  return out;
}
// A set as hoard/sets.py's from_code checks it: {name, note, dependencies, photos, marks, items, adult}. Throws when
// it isn't one.
export function check(doc) {
  if (!doc || doc.v !== 1 || !Array.isArray(doc.i)) throw new Error("not a set");
  const items = [], rowAt = new Map();   // (each product by its place in the code, for the marks on the photos)
  for (const [n, row] of doc.i.slice(0, MAX_ITEMS).entries()) {
    if (!Array.isArray(row)) continue;
    const store = typeof row[0] === "string" ? row[0].toLowerCase() : "";
    const name = text(row[2], 300);
    if (!STORES[store] || !name) continue;
    items.push({ store, name, creator: text(row[3], 200), url: storePage(store, row[4]),
                 picture: https(row[5], STORE_IMAGE_HOSTS[store], false),
                 adult: row[6] === 1 || row[6] === true,   // (for adults: hoard/adult.py)
                 price: price(row[7]), tags: tagsOf(row[8]) });   // (its price when shared, its creator's tags: #468, #469)
    rowAt.set(n, items[items.length - 1]);
  }
  if (!items.length) throw new Error("empty");
  const given = (Array.isArray(doc.p) ? doc.p.slice(0, MAX_PHOTOS) : []).map(u => https(u, PHOTO_HOSTS, false));
  const photos = [...new Set(given.filter(Boolean))];
  // what's marked on each photo (issue #346): [photo, product, x, y], by their places in the code; x and y of 1000
  const marks = new Map();
  for (const m of Array.isArray(doc.m) ? doc.m.slice(0, MAX_PHOTOS * MAX_MARKS) : []) {
    if (!Array.isArray(m) || m.length !== 4 || !m.every(Number.isInteger)) continue;
    const url = given[m[0]], item = rowAt.get(m[1]), list = marks.get(url) || [];
    if (!url || !item || m[2] < 0 || m[2] > 1000 || m[3] < 0 || m[3] > 1000 || list.length >= MAX_MARKS || list.some(x => x.item === item)) continue;
    list.push({ item, x: m[2], y: m[3] });
    marks.set(url, list);
  }
  return { name: text(doc.n, 60) || "A shared set", note: note(doc.d), dependencies: [...new Set((Array.isArray(doc.r) ? doc.r.slice(0, 30) : []).map(x => text(x, 120)).filter(Boolean))], photos, marks, items,
           adult: doc.a === 1 || items.some(i => i.adult) };   // an Adult set: one with a product for adults in it
}

/* An Adult set asks its viewer's age before it's shown (issue #337). The answer, "adult" or "minor" and nothing
   more, is kept in a cookie for this page alone: "adult" for a year, so the question isn't asked each time, and
   "minor" only until the browser is closed, so a browser that once said under 18 (someone trying the page, say)
   is asked again next time. Hoard never asks for ID, and no code of Hoard's reads the answer anywhere but here, in
   the viewer's browser. */
const AGE_COOKIE = "hoard_age";
// The answer kept, if there is one.
export function ageKept() {
  const m = document.cookie.match(/(?:^|;\s*)hoard_age=(adult|minor)(?:;|$)/);
  return m ? m[1] : "";
}
// Keep the answer (or, with none, forget it): 18 or older for a year, under 18 until the browser is closed.
export function keepAge(answer) {
  const lasts = answer === "adult" ? "; Max-Age=31536000" : answer ? "" : "; Max-Age=0";
  document.cookie = `${AGE_COOKIE}=${answer}${lasts}; Path=${location.pathname}; SameSite=Lax` +
    (location.protocol === "https:" ? "; Secure" : "");
}
// The set as someone of that age sees it: under 18, without its products for adults or the sharer's photos.
export function forAge(set, age) {
  if (age === "adult") return { ...set, said: "You said you're 18 or older, so its products for adults are shown." };
  const items = set.items.filter(i => !i.adult), left = set.items.length - items.length;
  return { ...set, items, photos: [], said: (left === 1 ? "1 product for adults isn't shown" : left + " products for adults aren't shown") +
    (set.photos.length ? ", and neither are the sharer's photos" : "") + ": you said you're under 18." };
}

// A short link's set, unlocked as Hoard's page locks it (hoard/web/shared.js: lockSet)
const LOCKED_AS = new TextEncoder().encode("Hoard set S1");
// URL-safe base64 as bytes.
const unb64u = t => Uint8Array.from(atob(t.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((t.length + 3) % 4)), c => c.charCodeAt(0));
// A shared set's code, decrypted with the key from its short link.
export async function unlockSet(data, key) {
  const bytes = unb64u(data), k = await crypto.subtle.importKey("raw", unb64u(key), "AES-GCM", false, ["decrypt"]);
  return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: bytes.subarray(0, 12), additionalData: LOCKED_AS }, k, bytes.subarray(12)));
}
// The code behind a short link, and when the link runs out: {code, expires}, or {why} it can't be had
export async function fromServer(id, key) {
  let r, got = null;
  try {
    r = await fetch(`${SHARE_SERVER}/v1/sets/${id}`, { credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer" });
  } catch (e) {
    return { why: "Couldn't reach Hoard's share server, where this short link's set is kept. Check your connection, and try again." };
  }
  if (r.status === 404) return { why: "This short link has run out (short links last 14 days), or whoever shared it deleted it. Ask them for the set again." };
  try { if (r.ok) got = await r.json(); } catch (e) { /* (not the server's answer: an error page on the way) */ }
  if (!got || typeof got.data !== "string" || !Number.isInteger(got.expires)) return { why: "Hoard's share server is busy. Try again in a while." };
  try { return { code: await unlockSet(got.data, key), expires: got.expires }; }
  catch (e) { return { why: "This link's key doesn't open its set: part of the link is missing or changed. Ask for it again, and copy all of it." }; }
}

// A product with no picture, or one that won't load, gets the tile Hoard's own pages draw: its initials on a
// colour worked out from its creator's name (hoard/web/shared.js: hue, initials)
export const hue = s => { let h = 7; for (const c of s) h = (h * 31 + c.codePointAt(0)) % 360; return h; };
// Up to two initials of a name, for a product with no picture.
export const initials = s => (s.match(/[\p{L}\p{N}]+/gu) || ["?"]).slice(0, 2).map(w => [...w][0]).join("").toUpperCase();

// Which stores a set's products are from, in words: "Booth and Gumroad", "Booth, Gumroad and itch.io", as the page's
// language lists things.
export function storesSaid(items) {
  const stores = [...new Set(items.map(i => STORES[i.store]))];
  return new Intl.ListFormat(LANG === "en" ? "en-GB" : LANG, { type: "conjunction" }).format(stores);   // (en-GB: no comma before "and")
}
// A set's name as Discord shows it: its own markdown taken as letters, and @everyone or @here never a mention.
export function discordText(name) {
  return String(name).replace(/[\\*_~|`>#\[\]()-]/g, c => "\\" + c).replace(/@(everyone|here)/gi, "@\u200b$1");
}
// The message to paste for a set (as Hoard's own Share makes it): its name, how many products, its link, and when a
// short link stops working: in Discord's markup (each reader sees it in their own time zone, and "in 13 days"), or
// written out with its time zone.
export function shareMessage(name, count, link, expires, discord) {
  // A moment (in seconds), written out with its time zone.
  const zoned = s => new Date(s * 1000).toLocaleString(LOCALE, { year: "numeric", month: "long", day: "numeric", hour: "numeric",
                                                                    minute: "2-digit", timeZoneName: "short" });
  const until = !expires ? "" : discord ? tr("This link works until {0}.", `<t:${expires}:F> (<t:${expires}:R>)`) : tr("This link works until {0}.", zoned(expires));
  return [`${discord ? "**" + discordText(name) + "**" : name} · ${count === 1 ? tr("1 product") : tr("{0} products", count)}`, link, until]
    .filter(Boolean).join("\n");
}
// Open in Hoard (issue #396): the hoard://set/ link with the set's code, which Hoard asks about before it adds the set,
// or "" when it won't fit. A browser won't hand a longer link than about 2,000 characters to another program
// (Chromium's limit on Windows), so a long one says to copy the link instead.
export function hoardLink(code) {
  const link = "hoard://set/" + code;
  return /^[SH]1\.[A-Za-z0-9_.-]+$/.test(code) && link.length <= HOARD_LINK_MAX ? link : "";
}

/* Make a set here, without Hoard (issue #379): a name, a note, and products by their store links, packed as Hoard
   packs a set (hoard/sets.py: _pack) into a link whose set is after the "#". Nothing is sent anywhere or kept, and
   nothing about who made it. A web page can't read the stores' own pages (they don't let other sites read them),
   so each product is what its link says, with the name and creator typed here; Hoard fills in its picture,
   creator and price from its store when the set is added to it. */
export const MAKE_MAX = 200;
// Words from a link's part ("snow-cap_2" -> "snow cap 2").
const words = s => { try { s = decodeURIComponent(s); } catch (e) { /* (as it is) */ } return text(s.replace(/[-_+]+/g, " "), 300); };
// What a store link says of its product: {store, id, name, creator, url}, or null for one that isn't a product's page.
export function fromLink(raw) {
  let u;
  try { u = new URL(String(raw).trim()); } catch (e) { return null; }
  const host = u.hostname.toLowerCase().replace(/\.$/, ""), sub = host.split(".")[0];
  const store = host === "booth.pm" || host.endsWith(".booth.pm") ? "booth"
    : host === "gumroad.com" || host.endsWith(".gumroad.com") ? "gumroad"
    : host === "jinxxy.com" || host === "www.jinxxy.com" ? "jinxxy"
    : host === "payhip.com" || host === "www.payhip.com" ? "payhip" : host.endsWith(".itch.io") ? "itch" : "";
  const url = store ? storePage(store, u.origin + u.pathname) : "";
  if (!url) return null;
  const segs = new URL(url).pathname.split("/").filter(Boolean), own = !["www", store === "booth" ? "booth" : ""].includes(sub);
  if (store === "booth") {
    const id = segs[segs.length - 1];
    return segs.includes("items") ? { store, id, name: "Booth item " + id, creator: host.endsWith(".booth.pm") && own ? sub : "", url } : null;
  }
  if (store === "gumroad") return segs[0] === "l" ? { store, id: "", name: words(segs[1]), creator: host.endsWith(".gumroad.com") && own ? sub : "", url } : null;
  if (store === "jinxxy") return segs.length === 2 ? { store, id: "", name: words(segs[1]), creator: words(segs[0]), url } : null;
  if (store === "payhip") return { store, id: segs[1], name: "Payhip product " + segs[1], creator: "", url };
  return segs.length === 1 ? { store, id: "", name: words(segs[0]), creator: sub, url } : null;   // (itch.io)
}
// URL-safe base64 of bytes.
const b64u = bytes => btoa(Array.from(bytes, b => String.fromCharCode(b)).join("")).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
// A set as Hoard's code (H1.): its JSON, raw-deflated, in URL-safe base64.
export async function pack(doc) {
  const stream = new Blob([new TextEncoder().encode(JSON.stringify(doc))]).stream().pipeThrough(new CompressionStream("deflate-raw"));
  return PREFIX + b64u(new Uint8Array(await new Response(stream).arrayBuffer()));
}
// The set made here, as Hoard's code's document: its name, note and products (each with a name), in order.
export function madeSet(name, said, products) {
  const rows = products.filter(p => text(p.name, 300)).map(p => {
    const row = [p.store, p.id || "", text(p.name, 300), text(p.creator, 200), p.url, "", p.adult ? 1 : ""];
    while (row.length && row[row.length - 1] === "") row.pop();
    return row;
  });
  const doc = { v: 1, n: text(name, 60), i: rows };
  if (rows.some(r => r[6] === 1)) doc.a = 1;
  if (note(said)) doc.d = note(said);
  return doc;
}
