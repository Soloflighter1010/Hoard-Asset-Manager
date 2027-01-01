// The asset manifest's rules, as the website's maker (manifest.js) and the browser extension (extension/, which
// carries a copy: scripts/build_extension.py) check one: the same checks Hoard reads one with (hoard/asset_manifest.py,
// docs/ASSET-MANIFEST.md). Plain functions on plain values: no page, no network.
// Its names are kept to itself, but for HoardManifest (one object, on the page: Hoard's own pages, where the demo
// loads it, have names of their own such as STORE_NAMES).
(() => {
  "use strict";

  // The stores a manifest's links may be on, by their sites; a product's page there is as Hoard checks one
  // (hoard/sets.py's product_link, as site/set.js's storePage does too), or Hoard leaves the whole manifest out. A
  // Jinxxy page counts too: Hoard keeps it as a link for its owner to open, and never reads it (Hoard no longer reaches
  // Jinxxy: hoard/stores/policy.py).
  const STORES = { booth: "booth.pm", gumroad: "gumroad.com", payhip: "payhip.com", itch: "itch.io", jinxxy: "jinxxy.com" };
  const STORE_NAMES = { booth: "Booth", gumroad: "Gumroad", payhip: "Payhip", itch: "itch.io", jinxxy: "Jinxxy" };
  // Jinxxy's own pages that look like a creator's (jinxxy.com/<creator>): hoard/sets.py's _JINXXY_NOT_A_CREATOR
  const JINXXY_NOT_A_CREATOR = new Set(["my", "market", "api", "auth", "cart", "checkout", "about", "login", "signup", "settings",
    "search", "help", "support", "feedback", "terms-of-service", "privacy-policy", "refund-policy", "_next", "static", "admin"]);
  const SEGMENT = /^[A-Za-z0-9_.~-]{1,120}$/;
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
      && !/[<>:"\\|?*\u0000-\u001f\u007f-\u009f]/.test(part) && !/\p{C}/u.test(part));   // (nor any hidden or formatting character)
  }

  // Whether a path on jinxxy.com is a creator's page or one of their products (/<creator>/<product>), as Hoard's
  // product_link takes it: never one of Jinxxy's own pages, nor a creator's list of products, lists or posts.
  function jinxxyPage(path) {
    const segs = path ? path.split("/").slice(1) : [];
    return segs.length >= 1 && segs.length <= 2 && segs.every(x => SEGMENT.test(x)) && !JINXXY_NOT_A_CREATOR.has(segs[0].toLowerCase())
      && (segs.length === 1 || !["products", "lists", "posts"].includes(segs[1].toLowerCase()));
  }

  // A store link as a manifest keeps it ({store, url}), or a reason it can't be one.
  function storeLink(text) {
    let u;
    try { u = new URL(text); } catch (e) { return { why: `"${text}" isn't a web address` }; }
    const host = u.hostname.replace(/\.$/, "").toLowerCase(), path = u.pathname.replace(/\/+$/, "");
    if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443") || !/^[\x00-\x7f]*$/.test(host))
      return { why: `"${text}" isn't a plain https address` };
    const store = Object.keys(STORES).find(s => host === STORES[s] || host.endsWith("." + STORES[s]));
    if (!store) return { why: `"${text}" isn't on Booth, Gumroad, Payhip, itch.io or Jinxxy` };
    const dot = host.indexOf("."), name = host.slice(0, dot), rest = host.slice(dot + 1);
    // A shop's own site on a store (<shop>.booth.pm), never one of the store's own (www., accounts., ...)
    const shop = site => rest === site && /^[a-z0-9-]{1,63}$/.test(name) && !NOT_A_SHOP.has(name);
    // The store's own site, with or without www.
    const on = site => host === site || host === "www." + site;
    const ok = store === "booth" ? (on("booth.pm") && BOOTH_ITEM.test(path)) || (shop("booth.pm") && (!path || BOOTH_ITEM.test(path)))
      : store === "gumroad" ? ((on("gumroad.com") || shop("gumroad.com")) && /^\/l\/[A-Za-z0-9_-]{1,80}$/.test(path)) || (shop("gumroad.com") && !path)
      : store === "payhip" ? on("payhip.com") && /^\/b\/[A-Za-z0-9]{1,20}$/.test(path)
      : store === "jinxxy" ? on("jinxxy.com") && jinxxyPage(path)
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
    for (const [value, key, max, count, one, many] of [[given.avatars, "compatible_avatars", 100, 50, "An avatar", "avatars"],
                                                  [given.needs, "dependencies", 200, 30, "Something it needs", "things it needs"]]) {
      const items = list(value);
      if (items.length > count) problems.push(`At most ${count} ${many}.`);
      if (items.some(v => v.length > max || untidy(v))) problems.push(`${one} is too long, or has hidden characters.`);
      if (new Set(items.map(v => v.toLowerCase())).size !== items.length) problems.push(`${one} is given twice.`);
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

  // ---- An asset-manifest.json you have (a file's text), checked as Hoard reads one: its shape (the format's JSON Schema)
  // and what a shape can't say (hoard/asset_manifest.py's parse and check). The demo and the maker use it.

  const MANIFEST_MAX = 64 * 1024;   // a manifest is a few hundred bytes: a bigger one isn't read (asset_manifest.MAX_BYTES)
  const CATEGORIES = ["Avatar", "Clothing", "Accessory", "Hair", "Texture", "Shader", "Gimmick", "Script", "Tool",
                      "Animation", "World", "Other"];
  const FIELDS = ["schema_version", "asset_id", "name", "creator", "version", "category", "compatible_avatars", "store_links",
                  "dependencies", "thumbnail", "files", "generator"];

  // A JSON member given twice in the same object (JSON.parse keeps the last; Hoard refuses it), or null. text is JSON
  // already parsed once, so it's well formed.
  function memberTwice(text) {
    const stack = [];
    for (let i = 0; i < text.length; i++) {
      const c = text[i], top = stack[stack.length - 1];
      if (c === '"') {
        let j = i + 1;
        while (j < text.length && text[j] !== '"') j += text[j] === "\\" ? 2 : 1;
        if (top && top.keys && top.key) {
          const k = JSON.parse(text.slice(i, j + 1));
          if (top.keys.has(k)) return k;
          top.keys.add(k);
          top.key = false;
        }
        i = j;
      } else if (c === "{") stack.push({ keys: new Set(), key: true });
      else if (c === "[") stack.push({});
      else if (c === "}" || c === "]") stack.pop();
      else if (c === "," && top && top.keys) top.key = true;
    }
    return null;
  }

  // A manifest's text checked: {m, problems}, m as Hoard keeps it (its store links as public pages) or null, and what's
  // wrong with it ([] when it checks out). present: the files in the asset beside it, when known (its folder's or zip's,
  // from where the manifest is), so a file it lists that isn't there is said too.
  function readManifest(text, present) {
    const problems = [];
    text = String(text || "");
    if (new TextEncoder().encode(text).length > MANIFEST_MAX) return { m: null, problems: [`It's larger than ${MANIFEST_MAX / 1024} KB: a manifest is a few hundred bytes.`] };
    text = text.replace(/^\uFEFF/, "");
    let m;
    try { m = JSON.parse(text); } catch (e) { return { m: null, problems: [`It isn't JSON: ${e.message}.`] }; }
    if (!m || typeof m !== "object" || Array.isArray(m)) return { m: null, problems: ["It isn't a manifest: its top is a JSON object, { ... }."] };
    const twice = memberTwice(text);
    if (twice !== null) problems.push(`"${twice}" is given twice.`);
    if (m.schema_version !== 1) problems.push(typeof m.schema_version === "number" && m.schema_version > 1
      ? "It's for a later version of the format than Hoard reads (schema_version)." : "schema_version is 1.");
    for (const k of Object.keys(m)) if (!FIELDS.includes(k)) problems.push(`"${k}" isn't a field of the format (a typing mistake?).`);
    for (const k of ["asset_id", "name", "creator", "version", "files"]) if (!(k in m)) problems.push(`It needs ${k}.`);
    // whether a value is text of a length from min to max
    const str = (v, min, max) => typeof v === "string" && v.length >= min && v.length <= max;
    if ("asset_id" in m && !(str(m.asset_id, 3, 120) && ID.test(m.asset_id)))
      problems.push("asset_id: lower case letters, digits and -, in parts joined by dots, such as your-name.asset-name.");
    for (const [k, max] of [["name", 300], ["creator", 200], ["generator", 100]]) {
      if (!(k in m)) continue;
      if (!str(m[k], 1, max)) problems.push(`${k}: text of 1 to ${max} characters.`);
      else if (untidy(m[k])) problems.push(`${k}: has hidden or control characters, or extra spaces.`);
    }
    if ("version" in m && !(str(m.version, 1, 40) && VERSION.test(m.version))) problems.push("version: letters, digits, dots, + and -, such as 2.4.0.");
    if ("category" in m && !CATEGORIES.includes(m.category)) problems.push(`category: one of ${CATEGORIES.join(", ")}.`);
    for (const [k, max, count] of [["compatible_avatars", 100, 50], ["dependencies", 200, 30]]) {
      if (!(k in m)) continue;
      const v = m[k];
      if (!Array.isArray(v) || v.length > count || v.some(x => !str(x, 1, max))) { problems.push(`${k}: a list of at most ${count}, each text of 1 to ${max} characters.`); continue; }
      if (v.some(untidy)) problems.push(`${k}: one has hidden or control characters, or extra spaces.`);
      if (new Set(v.map(x => x.toLowerCase())).size !== v.length) problems.push(`${k}: one is given twice.`);
    }
    const links = {};
    if ("store_links" in m) {
      const v = m.store_links;
      if (!v || typeof v !== "object" || Array.isArray(v)) problems.push("store_links: an object of a store's name and a page, such as {\"booth\": \"https://...\"}.");
      else for (const [store, url] of Object.entries(v)) {
        if (!(store in STORES)) { problems.push(`store_links: "${store}" isn't a store the format names (booth, gumroad, payhip, itch, jinxxy).`); continue; }
        const got = str(url, 9, 2000) && url.startsWith("https://") ? storeLink(url) : { why: "" };
        if (got.why !== undefined || got.store !== store)
          problems.push(`store_links.${store}: not a product's public page on ${STORE_NAMES[store]} (a download page, an inventory or another site isn't one).`);
        else links[store] = got.url;
      }
    }
    if ("thumbnail" in m && !(str(m.thumbnail, 1, 1000) && plainPath(m.thumbnail) && PICTURE.test(m.thumbnail)))
      problems.push("thumbnail: the path of a PNG, JPEG, WebP or GIF picture inside the asset.");
    if ("files" in m) {
      const v = m.files;
      if (!Array.isArray(v) || !v.length || v.length > 500 || v.some(x => !str(x, 1, 1000))) problems.push("files: a list of 1 to 500 paths.");
      else {
        if (v.some(f => !plainPath(f))) problems.push("files: one isn't a plain path inside the asset (with /, no ..).");
        if (new Set(v.map(f => f.toLowerCase())).size !== v.length) problems.push("files: one is listed twice.");
        if (v.some(f => f.toLowerCase() === "asset-manifest.json")) problems.push("files: it lists asset-manifest.json itself.");
        if (present && !problems.length) {
          const have = new Set([...present].map(f => f.toLowerCase()));
          const gone = v.filter(f => !have.has(f.toLowerCase()));
          if (typeof m.thumbnail === "string" && !have.has(m.thumbnail.toLowerCase()) && !v.some(f => f.toLowerCase() === m.thumbnail.toLowerCase()))
            gone.push(m.thumbnail);   // (its picture too, when it isn't one of the files: said once)
          if (gone.length) problems.push(`files: not in the asset: ${gone.slice(0, 5).join(", ")}${gone.length > 5 ? ` and ${gone.length - 5} more` : ""}.`);
        }
      }
    }
    if (problems.length) return { m: null, problems: problems.slice(0, 20) };
    return { m: Object.keys(links).length ? { ...m, store_links: links } : m, problems: [] };
  }

  self.HoardManifest = Object.assign(self.HoardManifest || {}, {
    STORES, STORE_NAMES, CATEGORIES, storeLink, untidy, plainPath, checkManifest, readManifest });
})();
