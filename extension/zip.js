// The files a zip holds, by name, read from its directory at the end of the file: nothing is extracted or uncompressed,
// as Hoard reads a zip's manifest (hoard/asset_manifest.py's in_zip).
"use strict";

// The paths in a zip (a Uint8Array of the whole file), "/"-separated, folders left out; or {error} when it can't be
// read this way (not a zip, or a very large one, which keeps its directory elsewhere).
function zipNames(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let end = -1;
  for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 22 - 65535); i--) {
    if (view.getUint32(i, true) === 0x06054b50) { end = i; break; }
  }
  if (end < 0) return { error: "notzip" };
  const count = view.getUint16(end + 10, true), size = view.getUint32(end + 12, true), start = view.getUint32(end + 16, true);
  if (count === 0xffff || start === 0xffffffff || size === 0xffffffff || start + size > bytes.length) return { error: "toobig" };
  const names = [];
  const utf8 = new TextDecoder("utf-8"), latin = new TextDecoder("latin1");
  let at = start;
  for (let n = 0; n < count; n++) {
    if (at + 46 > bytes.length || view.getUint32(at, true) !== 0x02014b50) return { error: "notzip" };
    const flags = view.getUint16(at + 8, true), nameLen = view.getUint16(at + 28, true);
    const extra = view.getUint16(at + 30, true), comment = view.getUint16(at + 32, true);
    const raw = bytes.subarray(at + 46, at + 46 + nameLen);
    const name = (flags & 0x800 ? utf8 : latin).decode(raw).replace(/\\/g, "/");
    if (!name.endsWith("/")) names.push(name);
    at += 46 + nameLen + extra + comment;
  }
  return { names };
}
