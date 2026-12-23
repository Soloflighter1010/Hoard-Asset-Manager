// The files a zip holds, by name, read from its directory at the end of the file: nothing is extracted or uncompressed,
// as Hoard reads a zip's manifest (hoard/asset_manifest.py's in_zip). And one file of it, when it's asked for (its
// asset-manifest.json, or the picture it names), uncompressed here in the browser: nothing is sent anywhere. The
// website's manifest maker and its demo (site/demo/demo.js) use it, and the browser extension carries a copy as zip.js
// (scripts/build_extension.py).
// Its names are kept to itself, but for HoardManifest (one object, on the page: Hoard's own pages, where the demo
// loads it, have names of their own such as STORE_NAMES).
(() => {
  "use strict";

  const ZIP_TAIL = 22 + 65535;               // its end record, with the longest comment it can have
  const ZIP_DIRECTORY_MAX = 32 * 1024 * 1024;   // a directory this long would list far more files than a manifest can

  // Where a zip's directory is and how many entries it has, from the end of the file (a DataView of its last bytes, at
  // most ZIP_TAIL of them), or {error}: "notzip", or "toobig" for one that keeps its directory elsewhere (ZIP64).
  function zipEnd(view) {
    for (let i = view.byteLength - 22; i >= 0; i--) {
      if (view.getUint32(i, true) !== 0x06054b50) continue;
      const count = view.getUint16(i + 10, true), size = view.getUint32(i + 12, true), start = view.getUint32(i + 16, true);
      if (count === 0xffff || start === 0xffffffff || size === 0xffffffff) return { error: "toobig" };
      return { count, size, start };
    }
    return { error: "notzip" };
  }

  // The paths a zip's directory (a DataView of it alone) lists, "/"-separated, folders left out; or {error}. A name
  // saved as UTF-8 is read as UTF-8; one that isn't (no UTF-8 flag) only when it's plain ASCII, the same in every
  // encoding: Hoard reads such names as zips' old encoding (cp437), so names in another (Shift_JIS, from Japanese
  // Windows) would be listed as Hoard never sees them ("names").
  function zipDirectory(view, count) {
    const names = [], entries = [], utf8 = new TextDecoder("utf-8");
    let at = 0;
    for (let n = 0; n < count; n++) {
      if (at + 46 > view.byteLength || view.getUint32(at, true) !== 0x02014b50) return { error: "notzip" };
      const flags = view.getUint16(at + 8, true), nameLen = view.getUint16(at + 28, true);
      const extra = view.getUint16(at + 30, true), comment = view.getUint16(at + 32, true);
      if (at + 46 + nameLen > view.byteLength) return { error: "notzip" };
      const raw = new Uint8Array(view.buffer, view.byteOffset + at + 46, nameLen);
      if (!(flags & 0x800) && raw.some(b => b >= 0x80)) return { error: "names" };
      const name = utf8.decode(raw).replace(/\\/g, "/");
      if (!name.endsWith("/")) {
        names.push(name);
        // (where its data is, to read it if it's asked for: how it's packed, its sizes, and its local header)
        entries.push({ name, method: view.getUint16(at + 10, true), packed: view.getUint32(at + 20, true),
                       size: view.getUint32(at + 24, true), header: view.getUint32(at + 42, true), locked: !!(flags & 1) });
      }
      at += 46 + nameLen + extra + comment;
    }
    return { names, entries };
  }

  // The paths in a zip (a Uint8Array of the whole file), or {error}.
  function zipNames(bytes) {
    const tail = Math.min(bytes.length, ZIP_TAIL);
    const end = zipEnd(new DataView(bytes.buffer, bytes.byteOffset + bytes.length - tail, tail));
    if (end.error) return end;
    if (end.start + end.size > bytes.length) return { error: "toobig" };
    return zipDirectory(new DataView(bytes.buffer, bytes.byteOffset + end.start, end.size), end.count);
  }

  // The paths in a zip you chose (a File), reading only its end and its directory, however big it is (a zip of several
  // gigabytes is never read whole), as {names, entries} (each entry with where its data is, for zipReadOf); or {error}.
  async function zipNamesOf(file) {
    const tail = Math.min(file.size, ZIP_TAIL);
    const end = zipEnd(new DataView(await file.slice(file.size - tail).arrayBuffer()));
    if (end.error) return end;
    if (end.start + end.size > file.size) return { error: "toobig" };
    if (end.size > ZIP_DIRECTORY_MAX) return { error: "toobig" };
    return zipDirectory(new DataView(await file.slice(end.start, end.start + end.size).arrayBuffer()), end.count);
  }

  // One file of a zip you chose (a File; entry: one of zipNamesOf's entries), uncompressed here: its bytes, or null when it
  // can't be read here (larger than max, locked with a password, or packed some way a browser can't unpack).
  async function zipReadOf(file, entry, max) {
    if (!entry || entry.locked || entry.size > max || entry.packed > max * 2 + 1024 || ![0, 8].includes(entry.method)) return null;
    const head = new DataView(await file.slice(entry.header, entry.header + 30).arrayBuffer());
    if (head.byteLength < 30 || head.getUint32(0, true) !== 0x04034b50) return null;
    const start = entry.header + 30 + head.getUint16(26, true) + head.getUint16(28, true);
    const packed = file.slice(start, start + entry.packed);
    if (entry.method === 0) return entry.packed === entry.size ? new Uint8Array(await packed.arrayBuffer()) : null;
    if (typeof DecompressionStream !== "function") return null;
    // (unpacked no further than the size its directory gives: one that says less than it holds is let go there)
    const reader = packed.stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader();
    const out = new Uint8Array(entry.size);
    let at = 0;
    try {
      for (let got = await reader.read(); !got.done; got = await reader.read()) {
        if (at + got.value.length > entry.size) { reader.cancel().catch(() => {}); return null; }
        out.set(got.value, at);
        at += got.value.length;
      }
    } catch (e) { return null; }
    return at === entry.size ? out : null;
  }

  // ---- An asset you chose (a folder, or a zip), as Hoard reads one for its asset-manifest.json

  const MANIFEST_NAME = "asset-manifest.json";
  const MANIFEST_MAX = 64 * 1024;   // (asset_manifest.MAX_BYTES: a bigger one isn't read)

  // A manifest's bytes as Hoard takes them ({text}), or why it doesn't ({problem}): at most 64 KB, in UTF-8. bytes is
  // null when it couldn't be read here; size, its size as the zip or folder gives it.
  function manifestOf(bytes, size) {
    if (size > MANIFEST_MAX) return { problem: `It's larger than ${MANIFEST_MAX / 1024} KB: a manifest is a few hundred bytes.` };
    if (!bytes) return { problem: "Its asset-manifest.json can't be read here (it's locked with a password, or packed in a way a " +
                                  "browser can't unpack). Check it with Hoard: hoard-server manifest." };
    try { return { text: new TextDecoder("utf-8", { fatal: true }).decode(bytes) }; }
    catch (e) { return { problem: "It isn't UTF-8 text: save it as UTF-8 (most editors can)." }; }
  }

  // The kind of picture some bytes are, as Hoard keeps one for a product's tile (safety.picture_kind: PNG, JPEG or
  // WebP, from its first bytes, whatever its name says), or null.
  function pictureKind(bytes) {
    // whether the bytes at i are those of text (one byte to a character)
    const at = (i, text) => [...text].every((c, n) => bytes[i + n] === c.charCodeAt(0));
    if (!bytes || bytes.length < 12) return null;
    if (at(0, "RIFF") && at(8, "WEBP")) return "image/webp";
    if (at(0, "\x89PNG\r\n\x1a\n")) return "image/png";
    return bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff ? "image/jpeg" : null;
  }
  const SYSTEM_FILES = new Set([".ds_store", "thumbs.db", "desktop.ini", "icon\r"]);   // (Hoard's walk and its zips leave them out)

  // What a system adds to a folder or zip, never the asset's: macOS Finder's __MACOSX folder (in a zip), .DS_Store,
  // Thumbs.db... (hoard/asset_manifest.py's _clutter, hoard/local.py's SKIP).
  function systemFile(path, inZip) {
    const parts = path.split("/");
    return (inZip && parts[0] === "__MACOSX") || SYSTEM_FILES.has(parts[parts.length - 1].toLowerCase());
  }

  // What's in an asset you chose: files, an <input webkitdirectory>'s (a folder's, each with its path from it; or a
  // dropped folder's, each with its path in hoardPath, as a drop gives none) or a zip's one File, read here and sent
  // nowhere. Returns {name, names, manifest, manifestProblem, base, zip, read} or {error} ("notzip", "toobig", "names",
  // "empty"): name, its own (the folder's or the zip's, without .zip); names, its files from where its manifest goes (a
  // zip's top, or its one top folder when the manifest is there: base, as Hoard looks), the manifest left out;
  // manifest, the manifest's text, or null when there's none or it can't be taken as one (manifestProblem then says
  // why); read(path, max), one of its files' bytes (or null), for the picture the manifest names. A zip's names are
  // matched exactly, as Hoard reads a zip; a folder's whatever their letters' case, as Windows and macOS find them.
  async function assetFrom(files) {
    files = [...files];
    // a chosen file's path from the folder chosen ("" for a file chosen alone)
    const pathOf = f => f.hoardPath || f.webkitRelativePath || "";
    if (files.length === 1 && /\.zip$/i.test(files[0].name) && !pathOf(files[0])) {
      const zip = files[0], got = await zipNamesOf(zip);
      if (got.error) return got;
      const names = got.names.filter(n => !systemFile(n, true));
      const tops = new Set(names.map(n => n.split("/")[0]));
      const base = !names.includes(MANIFEST_NAME) && tops.size === 1 && names.includes(`${[...tops][0]}/${MANIFEST_NAME}`) ? `${[...tops][0]}/` : "";
      const entries = new Map(got.entries.map(e => [e.name, e]));
      // one of the zip's files' bytes, by its path from where the manifest goes
      const read = (path, max) => zipReadOf(zip, entries.get(base + path), max);
      const kept = entries.get(base + MANIFEST_NAME);
      const taken = kept ? manifestOf(await read(MANIFEST_NAME, MANIFEST_MAX), kept.size) : {};
      return { name: zip.name.replace(/\.zip$/i, ""), base, zip: true, read,
               names: names.filter(n => n.startsWith(base) && n !== base + MANIFEST_NAME).map(n => n.slice(base.length)),
               manifest: taken.text ?? null, manifestProblem: taken.problem || null };
    }
    // a folder: each file's path from inside it (the folder's own name left out), as Hoard walks one
    const byPath = new Map();
    for (const f of files) {
      const rel = (pathOf(f) || f.name).split("/").slice(pathOf(f) ? 1 : 0).join("/");
      if (rel && !systemFile(rel, false)) byPath.set(rel, f);
    }
    if (!byPath.size) return { error: "empty" };
    const top = pathOf(files[0]).split("/")[0];
    // the folder's file at a path, whatever its letters' case, as [path, File]
    const find = path => [...byPath.entries()].find(([p]) => p.toLowerCase() === path.toLowerCase());
    // one of the folder's files' bytes, or null when it's missing or larger than max
    const read = async (path, max) => { const f = find(path); return f && f[1].size <= max ? new Uint8Array(await f[1].arrayBuffer()) : null; };
    const kept = find(MANIFEST_NAME);
    const taken = kept ? manifestOf(await read(kept[0], MANIFEST_MAX), kept[1].size) : {};
    return { name: top || "", base: "", zip: false, read, names: [...byPath.keys()].filter(p => p !== (kept && kept[0])),
             manifest: taken.text ?? null, manifestProblem: taken.problem || null };
  }

  self.HoardManifest = Object.assign(self.HoardManifest || {}, {
    zipNames, zipNamesOf, zipReadOf, systemFile, assetFrom, manifestOf, pictureKind, MANIFEST_NAME });
})();
