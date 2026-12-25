/* Hoard's counter: the anonymous counts behind "Hoard in numbers" (site/stats.html). A Cloudflare Worker, with one
   Durable Object (Totals) keeping running totals (see README.md here).

   A Hoard whose owner turned on Share anonymous counts (Settings: it's off unless they do) sends one ping a day:

     POST /v1/ping   {"v": "6.0.0-beta.3", "since": "2026-11", "assets": 120}

   its version, the month it was installed, and how many assets it looks after, rounded to the nearest 10. Nothing
   else: no ID, so two days' pings can't be told to come from the same Hoard. Each field is added to that day's totals
   on its own (so many Hoards ran 6.0.0 beta 3, so many were installed in November, so many look after 100 to 199
   assets), and the ping itself is never kept: what's kept can't say which version went with which month or size. The
   IP address a ping comes from is never kept either (Cloudflare's rate limiting counts pings an address sends a
   minute, as for the share server, and forgets it).

     GET  /v1/stats  the latest snapshot: every day's totals, yesterday's split by version, install month and library
                     size, and GitHub's download counts. Made every 12 hours (the cron in wrangler.toml), and read by
                     the website.

   A ping from a version that GitHub shows as one of Hoard's releases is also added to that day's verified totals,
   which the website shows with Verified Hoards only. (That proves the version is real, not that the ping came from
   a real copy of Hoard.) A version, month or size that fewer than MIN_GROUP Hoards had on a day is shown as "Other",
   so no one stands out.
   Days are kept 400 days, then deleted. Nothing is logged. */

const SITE = "https://hoard.furryup.link";   // the website, which reads the snapshot
const REPO = "Soloflighter1010/Hoard-Asset-Manager";
const KEEP_DAYS = 400;                        // days of totals kept, then deleted
const MIN_GROUP = 3;                          // a version, month or size shown with fewer than this: "Other"
const MAX_BODY = 512;                         // a ping's body at most (one is about 60 bytes)
const MAX_ASSETS = 100000;                    // a library's size at most (more is refused: no one has that many)
const MAX_PAGES = 5;                          // pages of GitHub's releases read at most (500 releases)
const MAX_KEYS = 64;                          // versions (or months) kept a day at most: the rest are "Other"
const FIRST_MONTH = "2024-01";                // the oldest install month a ping may give (Hoard is younger)
const VERSION = /^\d{1,3}\.\d{1,3}\.\d{1,3}(?:-beta\.\d{1,3})?$/;
const MONTH = /^(\d{4})-(0[1-9]|1[0-2])$/;
// The library sizes counted, by the most assets in each (rounded counts: 0, 10, 20...)
const SIZES = [["0-49", 49], ["50-199", 199], ["200-499", 499], ["500-999", 999], ["1000-2499", 2499], ["2500+", Infinity]];
// A release's files that are Hoard itself (its installers and app bundles), not its checksums or update manifest
const INSTALLER = /\.(exe|dmg|deb|AppImage|flatpak|pkg|msi)$/;

// A JSON answer, never sniffed; cached only when said.
function answer(status, body, extra = {}) {
  return new Response(body === null ? null : JSON.stringify(body), { status, headers: {
    ...(body === null ? {} : { "Content-Type": "application/json" }), "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", ...extra } });
}
const READABLE = { "Access-Control-Allow-Origin": SITE, "Vary": "Origin" };

// UTC days, as YYYY-MM-DD
const dayOf = ms => new Date(ms).toISOString().slice(0, 10);
const monthOf = ms => new Date(ms).toISOString().slice(0, 7);
const daysBefore = (day, n) => dayOf(Date.parse(day + "T00:00:00Z") - n * 86400000);

// A ping's body, checked: {v, since, assets}, or null. Anything more, or anything else, is refused.
export function checkPing(sent, now = Date.now()) {
  if (!sent || typeof sent !== "object" || Array.isArray(sent)) return null;
  const keys = Object.keys(sent).sort().join(",");
  if (keys !== "assets,since,v") return null;
  const { v, since, assets } = sent;
  if (typeof v !== "string" || !VERSION.test(v)) return null;
  if (typeof since !== "string" || !MONTH.test(since) || since < FIRST_MONTH || since > monthOf(now)) return null;
  if (!Number.isInteger(assets) || assets < 0 || assets > MAX_ASSETS || assets % 10 !== 0) return null;
  return { v, since, assets };
}

export function sizeOf(assets) {
  return SIZES.find(([, most]) => assets <= most)[0];
}

// One day's totals: how many pings (n), assets they look after (a), and each field's counts (v, s, z); and the same
// for the verified pings alone (ok: from a version of Hoard that GitHub shows as released)
const emptyTally = () => ({ n: 0, a: 0, v: {}, s: {}, z: {} });
const emptyDay = () => ({ ...emptyTally(), ok: emptyTally() });
const RECHECK = 60 * 60 * 1000;   // a version not on the list has GitHub asked again, an hour apart at most
const bump = (counts, key) => {
  if (!(key in counts) && Object.keys(counts).length >= MAX_KEYS) key = "Other";
  counts[key] = (counts[key] || 0) + 1;
};

// Counts with the small ones folded into "Other", as [[name, count]], biggest first (or in order, for months)
export function folded(counts, byName = false) {
  const out = [];
  let other = 0;
  for (const [k, n] of Object.entries(counts || {})) {
    if (k === "Other" || n < MIN_GROUP) other += n; else out.push([k, n]);
  }
  out.sort(byName ? (a, b) => a[0].localeCompare(b[0]) : (a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  if (other) out.push(["Other", other]);
  return out;
}

// A day's tally as the snapshot shows it: small groups folded into "Other" (a library size with too few Hoards
// shows as none: the six sizes are fixed, so there's no "Other" to put it in)
function split(t) {
  return { hoards: t.n, assets: t.a, versions: folded(t.v), since: folded(t.s, true),
           sizes: SIZES.map(([k]) => [k, (t.z[k] || 0) < MIN_GROUP ? 0 : t.z[k]]) };
}

// GitHub's download counts for Hoard's releases, newest first: each release's installers and app bundles
export function downloads(releases) {
  const list = [];
  for (const r of Array.isArray(releases) ? releases : []) {
    if (!r || r.draft || typeof r.tag_name !== "string" || !VERSION.test(r.tag_name.replace(/^v/, ""))) continue;
    const n = (r.assets || []).filter(a => a && INSTALLER.test(String(a.name)))
      .reduce((sum, a) => sum + (Number.isInteger(a.download_count) ? a.download_count : 0), 0);
    list.push({ version: r.tag_name.slice(1), downloads: n, beta: /-beta\./.test(r.tag_name),
                published: typeof r.published_at === "string" ? r.published_at.slice(0, 10) : "" });
  }
  list.sort((a, b) => b.published.localeCompare(a.published));
  return { total: list.reduce((s, r) => s + r.downloads, 0), releases: list.slice(0, 12) };
}

// GitHub's releases, as the counter keeps them: the download counts, and which versions Hoard has released
export function fromGitHub(releases) {
  if (!Array.isArray(releases)) return null;
  const versions = releases.filter(r => r && !r.draft && typeof r.tag_name === "string")
    .map(r => r.tag_name.replace(/^v/, "")).filter(v => VERSION.test(v));
  return { downloads: downloads(releases), versions };
}

// The running totals, in one Durable Object (one, named "totals"): a day's record at "day:<YYYY-MM-DD>", the
// snapshot at "snapshot", and Hoard's released versions (from GitHub, at the last snapshot) at "versions". A Durable
// Object handles one request at a time, so two pings never lose one another's counts. The Worker asks it by fetch:
//   POST /add {v, since, assets}, POST /rebuild {downloads, versions} (or null: GitHub didn't answer), GET /snapshot
export class Totals {
  constructor(ctx, env) {
    this.storage = ctx.storage;
    this.env = env;
  }

  async fetch(request) {
    const path = new URL(request.url).pathname;
    if (path === "/add") { await this.add(await request.json()); return new Response(null, { status: 204 }); }
    if (path === "/rebuild") return Response.json(await this.rebuild(await request.json()));
    if (path === "/snapshot") return Response.json(await this.snapshot());
    return new Response(null, { status: 404 });
  }

  // Hoard's released versions, as GitHub last listed them; asked again (an hour apart at most) for a version that
  // isn't on the list, so a new release's pings are verified from the start, and made-up versions can't make the
  // counter ask GitHub more than that
  async released(version, now) {
    let known = await this.storage.get("versions");
    if (Array.isArray(known) && known.includes(version)) return known;
    const asked = await this.storage.get("versions-asked");
    if (!(typeof asked === "number" && now - asked < RECHECK)) {
      await this.storage.put("versions-asked", now);
      const github = fromGitHub(await readReleases(this.env || {}, this.fetcher || fetch));
      if (github && github.versions.length) await this.storage.put("versions", known = github.versions);
    }
    return Array.isArray(known) ? known : [];
  }

  // Add one checked ping to today's totals: to every ping's, and to the verified pings' when it's from a version
  // GitHub shows as released. Any other version is counted as "Other".
  async add(ping, now = Date.now()) {
    const key = `day:${dayOf(now)}`;
    const verified = (await this.released(ping.v, now)).includes(ping.v);
    const t = (await this.storage.get(key)) || emptyDay();
    t.ok ||= emptyTally();
    for (const tally of verified ? [t, t.ok] : [t]) {
      tally.n += 1;
      tally.a += ping.assets;
      bump(tally.v, verified ? ping.v : "Other");
      bump(tally.s, ping.since);
      bump(tally.z, sizeOf(ping.assets));
    }
    await this.storage.put(key, t);
  }

  // The snapshot the website reads, made now from the totals and GitHub's releases (fromGitHub's, or null when
  // GitHub didn't answer: the last snapshot's download counts stay); days past KEEP_DAYS are deleted.
  async rebuild(github, now = Date.now()) {
    const today = dayOf(now), oldest = daysBefore(today, KEEP_DAYS);
    const days = new Map();
    for (const [key, t] of await this.storage.list({ prefix: "day:" })) {
      const day = key.slice(4);
      if (day < oldest) await this.storage.delete(key);
      else if (day < today) days.set(day, t);   // (today's isn't over: it's in a later snapshot)
    }
    // every day from the first counted to yesterday, a day with no pings as 0
    const series = [];
    const first = [...days.keys()].sort()[0];
    for (let d = first; d && d < today; d = daysBefore(d, -1)) {
      const t = days.get(d);
      const ok = (t && t.ok) || emptyTally();
      series.push({ day: d, hoards: t ? t.n : 0, assets: t ? t.a : 0, verified: { hoards: ok.n, assets: ok.a } });
    }
    const lastDay = series.length ? series[series.length - 1].day : "";
    const last = days.get(lastDay) || emptyDay();
    const before = await this.storage.get("snapshot");
    if (github && Array.isArray(github.versions)) await this.storage.put("versions", github.versions);
    const snapshot = {
      schema: 1, updated: new Date(now).toISOString().replace(/\.\d+Z$/, "Z"), day: lastDay, days: series,
      latest: { day: lastDay, ...split(last), verified: split(last.ok || emptyTally()) },
      downloads: github && github.downloads ? github.downloads : before && before.downloads ? before.downloads
        : { total: 0, releases: [] },
    };
    await this.storage.put("snapshot", snapshot);
    return snapshot;
  }

  async snapshot() {
    return (await this.storage.get("snapshot")) || null;
  }
}

const totals = env => env.TOTALS.get(env.TOTALS.idFromName("totals"));
const ask = (env, path, body) => totals(env).fetch(new Request(`https://totals${path}`, body === undefined ? {}
  : { method: "POST", body: JSON.stringify(body), headers: { "Content-Type": "application/json" } }));

// Pings from one address, a few a minute at most (the PINGS rate limit, where it's set up)
async function tooMany(request, env) {
  if (!env.PINGS) return false;
  const { success } = await env.PINGS.limit({ key: request.headers.get("CF-Connecting-IP") || "" });
  return !success;
}

// GitHub's list of Hoard's releases (with a token, where one is set: Workers share addresses, and GitHub limits each
// address without one), or null when it can't be read
export async function readReleases(env, fetcher = fetch) {
  const headers = { "Accept": "application/vnd.github+json", "User-Agent": "hoard-stats",
                    "X-GitHub-Api-Version": "2022-11-28" };
  if (env.GITHUB_TOKEN) headers.Authorization = `Bearer ${env.GITHUB_TOKEN}`;
  // (a page at a time, a hundred to a page: Hoard has more than a hundred releases, and the newest come first)
  const list = [];
  try {
    for (let page = 1; page <= MAX_PAGES; page++) {
      const r = await fetcher(`https://api.github.com/repos/${REPO}/releases?per_page=100&page=${page}`, { headers });
      if (!r.ok) return null;
      const got = await r.json();
      if (!Array.isArray(got)) return null;
      list.push(...got);
      if (got.length < 100) break;
    }
    return list;
  } catch (e) {
    return null;
  }
}

async function readBody(request) {
  if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY) return undefined;
  const reader = request.body ? request.body.getReader() : null, parts = [];
  let size = 0;
  while (reader) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > MAX_BODY) { reader.cancel(); return undefined; }
    parts.push(value);
  }
  try {
    return JSON.parse(new TextDecoder().decode(await new Blob(parts).arrayBuffer()));
  } catch (e) {
    return undefined;
  }
}

export default {
  async fetch(request, env) {
    const path = new URL(request.url).pathname, method = request.method;
    if (path === "/v1/stats") {
      if (method === "OPTIONS") return answer(204, null, { ...READABLE, "Access-Control-Allow-Methods": "GET", "Access-Control-Max-Age": "86400" });
      if (method !== "GET") return answer(405, { error: "Not here." }, { ...READABLE, "Allow": "GET" });
      const snap = await (await ask(env, "/snapshot")).json();
      if (!snap) return answer(503, { error: "There are no numbers yet: the first are made within 12 hours." }, READABLE);
      return answer(200, snap, { ...READABLE, "Cache-Control": "public, max-age=1800" });
    }
    if (path === "/v1/ping") {
      if (method !== "POST") return answer(405, { error: "Not here." }, { "Allow": "POST" });
      // Pings come from Hoard itself, never from a web page (which would send its Origin)
      if (request.headers.get("Origin")) return answer(403, { error: "Only Hoard sends counts." });
      if (!/^application\/json\s*(;|$)/i.test(request.headers.get("Content-Type") || "")) return answer(415, { error: "Send JSON." });
      if (await tooMany(request, env)) return answer(429, { error: "Too many at once." });
      const ping = checkPing(await readBody(request));
      if (!ping) return answer(400, { error: "That isn't a count Hoard sends." });
      try {
        const r = await ask(env, "/add", ping);
        if (!r.ok) throw new Error(String(r.status));
      } catch (e) {   // (the Durable Object's limits)
        return answer(503, { error: "Busy: try tomorrow." }, { "Retry-After": "3600" });
      }
      return answer(204, null);
    }
    return answer(404, { error: "This is Hoard's counter: see https://hoard.furryup.link/stats.html." });
  },

  // Every 12 hours (wrangler.toml's cron): a new snapshot, with GitHub's download counts as they are now
  async scheduled(event, env, ctx) {
    ctx.waitUntil((async () => ask(env, "/rebuild", fromGitHub(await readReleases(env))))());
  },
};
