// Hoard in numbers' sums (stats.html, site-ui/StatsPage.svelte draws them): the counter's latest snapshot
// (stats/worker.mjs), read as the page shows it. The counter makes one every 12 hours, from the anonymous counts Hoards
// send when their owners turn on Share anonymous counts, and from GitHub's download counts. Nothing here draws anything
// or asks for anything, so the tests run it in Node.js as it is. Numbers, days and months are written as the page's
// language writes them (say.js).
import { LANG, tr } from "./say.js";

// Library sizes, by the counter's names for them
export const SIZES = [["0-49", "Under 50"], ["50-199", "50 to 199"], ["200-499", "200 to 499"], ["500-999", "500 to 999"],
                      ["1000-2499", "1,000 to 2,499"], ["2500+", "2,500 or more"]];
const ENGLISH = LANG === "en";
export const MONTHS = ENGLISH ? ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
  : Array.from({ length: 12 }, (_, m) => new Intl.DateTimeFormat(LANG, { month: "short", timeZone: "UTC" }).format(Date.UTC(2026, m, 1)).replace(/\.$/, ""));
export const TOP_VERSIONS = 7, TOP_RELEASES = 8;   // (bars shown: every other version is one Other bar)
const number = new Intl.NumberFormat(LANG), compact = new Intl.NumberFormat(LANG, { notation: "compact", maximumFractionDigits: 1 });
const percent = new Intl.NumberFormat(LANG, { style: "percent", maximumFractionDigits: 0 });
// A number as the page writes it: 99,680.
export const num = v => number.format(v);
// ...in short, for a chart's axis: 100K.
export const short = v => compact.format(v);
// ...and a share of a whole: 36%.
export const pct = v => percent.format(v);
// A count as a whole number, 0 for anything else.
export const count = v => Number.isFinite(v) && v >= 0 ? Math.round(v) : 0;
// A month and its year, in few letters: Dec 2026 (dez. de 2026 in Portuguese).
const longDay = new Intl.DateTimeFormat(LANG, { dateStyle: "medium", timeZone: "UTC" }), longMonth = new Intl.DateTimeFormat(LANG, { month: "short", year: "numeric", timeZone: "UTC" });
const monthYear = (m, y) => ENGLISH ? `${MONTHS[m - 1]} ${y}` : longMonth.format(Date.UTC(y, m - 1, 1));
// A day (2026-12-23) as people read it: Dec 23, 2026.
export const dayName = d => { const [y, m, dd] = d.split("-").map(Number); return ENGLISH ? `${MONTHS[m - 1]} ${dd}, ${y}` : longDay.format(Date.UTC(y, m - 1, dd)); };
// A month (2026-12) as people read it: Dec 2026.
export const monthName = m => { const [y, mm] = m.split("-").map(Number); return mm ? monthYear(mm, y) : m; };
// A version as the page shows it: 6.0.0-beta.3 as 6.0.0 β3.
export const version = v => v.replace(/-beta\.(\d+)$/, " β$1");
// A snapshot's tally ([[name, count], ...]) as checked pairs, each count a whole number; anything else gives none.
const pairs = t => Array.isArray(t) ? t.filter(p => Array.isArray(p) && typeof p[0] === "string").map(([k, v]) => [k, count(v)]) : [];
// Other last, then as by says.
const otherLast = by => (a, b) => (a[0] === "Other") - (b[0] === "Other") || by(a, b);

// The counter's answer, checked: throws when it isn't a snapshot this page knows.
export function read(json) {
  if (!json || json.schema !== 1 || !Array.isArray(json.days)) throw new Error("not the counter's snapshot");
  return { ...json, days: json.days.filter(d => d && /^\d{4}-(0[1-9]|1[0-2])-\d{2}$/.test(d.day)) };
}

// What the page shows of a snapshot: every counted Hoard's numbers, or, with verified, only those from versions of Hoard
// that GitHub shows as released (the counter's "verified" totals). {day, days: [{day, hoards, assets}], hoards, assets,
// and tiles' notes, versions, months, sizes and releases as [[name, count]], biggest or oldest first, Other last}
export function numbers(data, verified = false) {
  const latest = data.latest || {}, own = verified ? (latest.verified && typeof latest.verified === "object" ? latest.verified : {}) : latest;
  const days = data.days.map(d => { const t = verified ? d.verified || {} : d; return { day: d.day, hoards: count(t.hoards), assets: count(t.assets) }; });
  const hoards = count(own.hoards), assets = count(own.assets);
  const versions = pairs(own.versions).sort(otherLast((a, b) => b[1] - a[1]));
  // the seven most used, and every other version as one Other bar, so the bars still add up
  const named = versions.filter(([v]) => v !== "Other"), top = named.slice(0, TOP_VERSIONS);
  const rest = versions.reduce((s, [, n]) => s + n, 0) - top.reduce((s, [, n]) => s + n, 0);
  const sizes = new Map(pairs(own.sizes)), dl = data.downloads || {};
  const releases = (Array.isArray(dl.releases) ? dl.releases : []).filter(r => r && typeof r.version === "string");
  const before = days.length > 7 ? days[days.length - 8].hoards : 0, change = before ? (hoards - before) / before : 0;
  return {
    day: latest.day || "", days, hoards, assets, downloads: count(dl.total),
    hoardsNote: !before ? "" : Math.abs(change) < 0.005 ? "The same as a week before" : tr(change > 0 ? "Up {0} on a week before" : "Down {0} on a week before", pct(Math.abs(change))),
    assetsNote: hoards ? tr("About {0} each", num(Math.round(assets / hoards))) : "",
    version: named.length ? version(named[0][0]) : "–", versionNote: named.length && hoards ? tr("Run by {0} of them", pct(named[0][1] / hoards)) : "",
    downloadsNote: releases.length ? tr("{0} for {1}", num(count(releases[0].downloads)), version(releases[0].version)) : "",
    versions: top.map(([v, n]) => [version(v), n]).concat(rest > 0 ? [["Other", rest]] : []),
    // (in order, oldest first; "Other" is the months too small to show on their own, so it goes last)
    months: pairs(own.since).sort(otherLast((a, b) => a[0].localeCompare(b[0]))),
    sizes: SIZES.map(([k, name]) => [name, sizes.get(k) || 0]),
    releases: releases.slice(0, TOP_RELEASES).map(r => [version(r.version), count(r.downloads)]),
  };
}

// Round numbers for an axis: about four steps from 0 to at least max. (Whole steps only: these are counts, so an axis
// never reads 0.5 Hoards.)
export function ticks(max) {
  if (!(max > 0)) return [0, 1];
  const raw = max / 4, mag = 10 ** Math.floor(Math.log10(raw));
  const step = Math.max(1, [1, 2, 2.5, 5, 10].map(s => s * mag).find(s => s >= raw && Number.isInteger(s)) || Math.ceil(raw));
  const out = [];
  for (let t = 0; t <= max + step * 0.001; t += step) out.push(t);
  if (out[out.length - 1] < max) out.push(out[out.length - 1] + step);
  return out;
}

// The daily chart's labels along the bottom, at each month's first day shown (every other month or more when they'd
// crowd), and the first day too unless a month starts too close to it for both to fit: [{i, text}]. width: the chart's,
// in pixels; at(i): where a day is across it.
export function dayLabels(days, width, at) {
  const firsts = days.map((d, i) => [d.day, i]).filter(([d]) => d.endsWith("-01"));
  if (!firsts.length || at(firsts[0][1]) - at(0) > 100) firsts.unshift([days[0].day, 0]);
  const every = Math.max(1, Math.ceil(firsts.length / Math.max(2, Math.floor(width / 80))));
  return firsts.filter((_, n) => n % every === 0).map(([d, i]) => {
    const [y, m] = d.split("-").map(Number);
    return { i, text: m === 1 || i === 0 ? monthYear(m, y) : MONTHS[m - 1] };
  });
}
