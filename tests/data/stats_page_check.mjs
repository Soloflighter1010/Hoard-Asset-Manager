// tests/test_stats_page.py: Hoard in numbers' sums (site-ui/stats-core.js) on a sample snapshot (stats-sample.json, made-up
// numbers), without a browser. Exits non-zero, saying why, if any number is wrong.
import assert from "node:assert/strict";
import fs from "node:fs";
import { read, numbers, ticks, dayLabels, dayName, monthName, version, count } from "../../site-ui/stats-core.js";

const sample = JSON.parse(fs.readFileSync(new URL("stats-sample.json", import.meta.url), "utf8"));
const sum = rows => rows.reduce((s, [, n]) => s + n, 0);

// A snapshot: every number and list filled
{
  const data = read(sample), n = numbers(data), { latest, downloads } = sample;
  assert.deepEqual([n.hoards, n.assets, n.downloads, n.version], [latest.hoards, latest.assets, downloads.total, "5.3.4"]);
  assert.match(n.versionNote, /^Run by \d+% of them$/);
  assert.equal(n.days.length, sample.days.length);
  assert.deepEqual([n.versions.length, n.sizes.length, n.releases.length, n.months.length],
                   [latest.versions.length, 6, downloads.releases.length, latest.since.length]);
  assert.ok(n.releases.some(([v]) => v === "6.0.0 β3"), "betas marked β");
  // Verified Hoards only: every number from the verified totals, the daily ones too
  const v = numbers(data, true);
  assert.deepEqual([v.hoards, v.assets, v.versions.length], [latest.verified.hoards, latest.verified.assets, latest.verified.versions.length]);
  assert.equal(v.days[v.days.length - 1].hoards, sample.days[sample.days.length - 1].verified.hoards);
}
// A handful of Hoards: whole numbers on the axis, every version still adds up, and small months go last as Other
{
  const few = { ...sample, days: sample.days.slice(-3).map((d, i) => ({ ...d, hoards: i + 1, assets: (i + 1) * 10 })),
                latest: { ...sample.latest, hoards: 30, versions: Array.from({ length: 10 }, (_, i) => [`5.3.${i}`, 3]),
                          since: [["Other", 4], ["2026-11", 10], ["2026-10", 16]] } };
  const n = numbers(read(few));
  for (const max of [0, 1, 2, 3, 7, 11, 49, 456, 99680]) {
    const t = ticks(max);
    assert.ok(t.every(Number.isInteger) && t[0] === 0 && t[t.length - 1] >= max && t.length <= 7, `${max}: ${t}`);
  }
  assert.equal(n.versions.length, 8, "the seven most used and Other");
  assert.deepEqual(n.versions[7], ["Other", 9], "the other three versions' Hoards in Other");
  assert.equal(sum(n.versions), 30);
  assert.deepEqual(n.months.map(([m]) => m), ["2026-10", "2026-11", "Other"], "small months last, as Other");
  assert.equal(n.hoardsNote, "", "no week before to say anything of");
}
// Nothing counted yet, and what isn't a snapshot
{
  const n = numbers(read({ schema: 1, days: [] }));
  assert.deepEqual([n.hoards, n.version, n.versions, n.months, n.releases, n.downloads], [0, "–", [], [], [], 0]);
  assert.equal(sum(n.sizes), 0);
  for (const other of [null, {}, { schema: 2, days: [] }, { schema: 1 }, []]) assert.throws(() => read(other), /snapshot/);
  assert.equal(read({ schema: 1, days: [{ day: "2026-13-01" }, { day: "<b>" }, null, { day: "2026-12-01" }] }).days.length, 1);
  assert.deepEqual([count(-3), count("7"), count(2.6), count(NaN)], [0, 0, 3, 0]);
}
// The labels along the daily chart: month starts, and the first day where there's room
{
  const days = Array.from({ length: 90 }, (_, i) => ({ day: new Date(Date.UTC(2026, 9, 20) + i * 864e5).toISOString().slice(0, 10) }));
  const at = i => i * 10;
  assert.deepEqual(dayLabels(days, 900, at).map(l => l.text), ["Oct 2026", "Nov", "Dec", "Jan 2027"]);
  assert.deepEqual(dayLabels(days.slice(5), 900, at).map(l => l.text), ["Nov", "Dec", "Jan 2027"], "no room for the first day's");
  assert.deepEqual(dayLabels(days.slice(0, 3), 900, at).map(l => l.text), ["Oct 2026"]);
  assert.deepEqual([dayName("2026-12-02"), monthName("2026-12"), monthName("Other"), version("6.0.0-beta.3")], ["Dec 2, 2026", "Dec 2026", "Other", "6.0.0 β3"]);
}
console.log("stats-core.js reads the sample snapshot");
