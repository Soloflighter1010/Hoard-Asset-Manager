// Disk space's overview, as figures (issue #447): what ui/SpaceOverview.svelte draws, worked out from the same
// downloads and sizes as the tiles below it, so its totals are theirs. Plain functions, so tests can check them.

export const TOP = 8;   // a ranked chart's bars: past these, the rest are summed in a line under it

// The downloads' total size, by their files' kinds, their stores and their creators: [{key, name, bytes, count}],
// biggest first. downloads: [{size, kinds: {kind: bytes}, store, creator}]; kinds: [[kind, name]] in the order a tie
// keeps. A ranked list's TOP biggest are its rows; the rest are {count, bytes} in "more".
export function ranked(downloads, kinds) {
  const byKind = new Map(), byStore = new Map(), byCreator = new Map();
  // Add a download's bytes to one row of a list.
  const add = (list, key, name, bytes) => {
    const row = list.get(key) || { key, name, bytes: 0, count: 0 };
    row.bytes += bytes; row.count++;
    list.set(key, row);
  };
  for (const d of downloads) {
    for (const [kind, bytes] of Object.entries(d.kinds || {})) if (bytes > 0) add(byKind, kind, kind, bytes);
    add(byStore, d.store, d.store, d.size);
    add(byCreator, d.creator, d.creator, d.size);
  }
  const order = new Map(kinds.map(([k], i) => [k, i]));
  for (const row of byKind.values()) row.name = (kinds.find(([k]) => k === row.key) || [, row.key])[1];
  // Biggest first; a tie keeps the kinds' own order, or names' alphabetical order.
  const sorted = (list, byOrder) => [...list.values()].sort((a, b) => b.bytes - a.bytes
    || (byOrder ? (order.get(a.key) ?? 99) - (order.get(b.key) ?? 99) : String(a.name).localeCompare(String(b.name))));
  // The TOP rows, and the rest summed.
  const top = rows => ({ rows: rows.slice(0, TOP),
    more: { count: rows.length - Math.min(rows.length, TOP), bytes: rows.slice(TOP).reduce((t, r) => t + r.bytes, 0) } });
  return { kind: top(sorted(byKind, true)), store: top(sorted(byStore)), creator: top(sorted(byCreator)) };
}

// Each drive Hoard keeps downloads on: the room on it, what Hoard's downloads take, what else does, and what's free.
// drives: /api/space's [{library, drive, total, used, free}] or [{library, away}]; libraries: [{n, name}]; downloads
// by library. The room is what's in use and what's free (on Linux and macOS, less than the drive's size: the system
// keeps some for itself, which no one can use). Returns [{key, names, total, free, hoard, other}] and [{names,
// hoard}] for folders whose drive isn't connected, the drives in the library folders' order.
export function drives(list, libraries, downloads) {
  const name = n => (libraries.find(l => l.n === n) || { name: String(n) }).name;
  const takes = new Map();
  for (const d of downloads) takes.set(d.library || 0, (takes.get(d.library || 0) || 0) + d.size);
  const on = new Map(), away = [];
  for (const f of list || []) {
    if (f.away) { away.push({ names: [name(f.library)], hoard: takes.get(f.library) || 0 }); continue; }
    const room = Number.isFinite(f.used) ? f.used + f.free : f.total;
    const drive = on.get(f.drive) || { key: f.drive, names: [], total: room, free: f.free, hoard: 0 };
    drive.names.push(name(f.library));
    drive.hoard += takes.get(f.library) || 0;
    on.set(f.drive, drive);
  }
  // (the rest in use is everything else on the drive; never below nothing, if a drive's figures lag a deletion)
  const shown = [...on.values()].map(d => ({ ...d, hoard: Math.min(d.hoard, Math.max(0, d.total - d.free)),
                                             other: Math.max(0, d.total - d.free - d.hoard) }));
  return { shown, away };
}

// How the room downloads take grew: [{date, bytes}], each point the total of what's here now that Hoard had first
// seen by then (its "added"), a point a day or, over more than 92 days, a month, and one for now (the total since the
// last arrived). Downloads with no date are counted in "undated" ({count, bytes}) and left out of the line, so its
// last point is the total of the dated ones.
export function growth(downloads, now = Date.now()) {
  const dated = [], undated = { count: 0, bytes: 0 };
  for (const d of downloads) {
    const t = d.added ? Date.parse(d.added) : NaN;
    if (Number.isFinite(t)) dated.push([t, d.size]);
    else { undated.count++; undated.bytes += d.size; }
  }
  dated.sort((a, b) => a[0] - b[0]);
  if (!dated.length) return { points: [], undated };
  const end = Math.max(now, dated[dated.length - 1][0]);
  const monthly = end - dated[0][0] > 92 * 86400000;
  // The start of a point's day, or month (in the computer's own time).
  const bucket = t => { const d = new Date(t); return monthly ? new Date(d.getFullYear(), d.getMonth(), 1) : new Date(d.getFullYear(), d.getMonth(), d.getDate()); };
  const points = [];
  let total = 0;
  for (const [t, bytes] of dated) {
    total += bytes;
    const date = bucket(t), last = points[points.length - 1];
    if (last && +last.date === +date) last.bytes = total;
    else points.push({ date, bytes: total });
  }
  if (+bucket(end) !== +points[points.length - 1].date) points.push({ date: bucket(end), bytes: total });
  return { points, undated, monthly };
}
