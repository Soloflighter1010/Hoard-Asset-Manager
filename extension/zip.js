// The files a zip holds, by name, read from its directory at the end of the file: nothing is extracted or uncompressed,
// as Hoard reads a zip's manifest (hoard/asset_manifest.py's in_zip).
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
  const names = [], utf8 = new TextDecoder("utf-8");
  let at = 0;
  for (let n = 0; n < count; n++) {
    if (at + 46 > view.byteLength || view.getUint32(at, true) !== 0x02014b50) return { error: "notzip" };
    const flags = view.getUint16(at + 8, true), nameLen = view.getUint16(at + 28, true);
    const extra = view.getUint16(at + 30, true), comment = view.getUint16(at + 32, true);
    if (at + 46 + nameLen > view.byteLength) return { error: "notzip" };
    const raw = new Uint8Array(view.buffer, view.byteOffset + at + 46, nameLen);
    if (!(flags & 0x800) && raw.some(b => b >= 0x80)) return { error: "names" };
    const name = utf8.decode(raw).replace(/\\/g, "/");
    if (!name.endsWith("/")) names.push(name);
    at += 46 + nameLen + extra + comment;
  }
  return { names };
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
// gigabytes is never read whole); or {error}.
async function zipNamesOf(file) {
  const tail = Math.min(file.size, ZIP_TAIL);
  const end = zipEnd(new DataView(await file.slice(file.size - tail).arrayBuffer()));
  if (end.error) return end;
  if (end.start + end.size > file.size) return { error: "toobig" };
  if (end.size > ZIP_DIRECTORY_MAX) return { error: "toobig" };
  return zipDirectory(new DataView(await file.slice(end.start, end.start + end.size).arrayBuffer()), end.count);
}
