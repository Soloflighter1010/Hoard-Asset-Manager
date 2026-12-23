/* The counter's tests: node --test stats/worker.test.mjs (tests/test_usage.py runs them). Not deployed. */
import assert from "node:assert/strict";
import { test } from "node:test";
import worker, { checkPing, downloads, folded, fromGitHub, readReleases, sizeOf } from "./worker.mjs";
import { fakeLimit, fakeTotals } from "./fake_storage.mjs";

const HERE = "https://hoard-stats.furryup.link";
const DAY = 86400000;
const NOW = Date.parse("2026-12-23T12:00:00Z");
const PING = { v: "6.0.0-beta.3", since: "2026-11", assets: 120 };

function call(env, method, path, { body, headers = {} } = {}) {
  const init = { method, headers: { ...headers } };
  if (body !== undefined) {
    init.body = typeof body === "string" ? body : JSON.stringify(body);
    init.headers["Content-Type"] ??= "application/json";
  }
  return worker.fetch(new Request(HERE + path, init), env);
}

test("a ping is only ever its three fields, each as Hoard sends it", () => {
  assert.deepEqual(checkPing(PING, NOW), PING);
  assert.deepEqual(checkPing({ assets: 0, since: "2024-01", v: "5.3.4" }, NOW), { v: "5.3.4", since: "2024-01", assets: 0 });
  for (const bad of [null, [], "x", {}, { ...PING, id: "abc" }, { ...PING, machine: "pc" }, { v: PING.v, since: PING.since },
                     { ...PING, v: "6.0" }, { ...PING, v: "6.0.0-rc.1" }, { ...PING, v: 6 }, { ...PING, v: "6.0.0 " },
                     { ...PING, since: "2026-13" }, { ...PING, since: "2023-12" }, { ...PING, since: "2027-01" },
                     { ...PING, since: "2026-11-02" }, { ...PING, assets: 125 }, { ...PING, assets: -10 },
                     { ...PING, assets: 100010 }, { ...PING, assets: "120" }, { ...PING, assets: 12.5 }]) {
    assert.equal(checkPing(bad, NOW), null, JSON.stringify(bad));
  }
});

test("a library's size is one of six groups", () => {
  assert.deepEqual([0, 40, 50, 190, 200, 490, 500, 990, 1000, 2490, 2500, 100000].map(sizeOf),
    ["0-49", "0-49", "50-199", "50-199", "200-499", "200-499", "500-999", "500-999", "1000-2499", "1000-2499", "2500+", "2500+"]);
});

test("each field is added to the day's totals on its own, and the ping isn't kept", async () => {
  const t = fakeTotals();
  await t.storage.put("versions", ["6.0.0-beta.3", "5.3.4"]);
  const asked = [];
  t.object.fetcher = async url => { asked.push(url); return Response.json([{ tag_name: "v6.0.0-beta.3" }, { tag_name: "v5.3.4" }]); };
  await t.object.add(PING, NOW);
  await t.object.add({ v: "5.3.4", since: "2026-03", assets: 1200 }, NOW);
  await t.object.add({ v: "9.9.9", since: "2026-11", assets: 0 }, NOW);   // (no such release: counted as Other)
  await t.object.add({ v: "9.9.8", since: "2026-11", assets: 0 }, NOW + 60000);
  assert.deepEqual(await t.storage.get("day:2026-12-23"), {
    n: 4, a: 1320, v: { "6.0.0-beta.3": 1, "5.3.4": 1, Other: 2 }, s: { "2026-11": 3, "2026-03": 1 },
    z: { "50-199": 1, "1000-2499": 1, "0-49": 2 },
    ok: { n: 2, a: 1320, v: { "6.0.0-beta.3": 1, "5.3.4": 1 }, s: { "2026-11": 1, "2026-03": 1 },
          z: { "50-199": 1, "1000-2499": 1 } } }, "released versions' pings in the verified totals too");
  assert.equal(asked.length, 1, "a version not on the list has GitHub asked once an hour at most");
  assert.deepEqual([...t.storage.kept.keys()].sort(), ["day:2026-12-23", "versions", "versions-asked"], "nothing else is kept");
});

test("a new release's pings are verified from the start", async () => {
  const t = fakeTotals();
  await t.storage.put("versions", ["5.3.4"]);
  t.object.fetcher = async () => Response.json([{ tag_name: "v6.1.0" }, { tag_name: "v5.3.4" }]);
  await t.object.add({ v: "6.1.0", since: "2026-12", assets: 50 }, NOW);
  const day = await t.storage.get("day:2026-12-23");
  assert.deepEqual([day.ok.n, day.ok.v], [1, { "6.1.0": 1 }]);
  assert.deepEqual(await t.storage.get("versions"), ["6.1.0", "5.3.4"]);
  // GitHub not answering leaves a ping unverified, and the list as it was
  const t2 = fakeTotals();
  t2.object.fetcher = async () => { throw new Error("offline"); };
  await t2.object.add({ v: "6.1.0", since: "2026-12", assets: 50 }, NOW);
  assert.deepEqual([(await t2.storage.get("day:2026-12-23")).ok.n, await t2.storage.get("versions")], [0, undefined]);
});

test("the snapshot has every day to yesterday, folds small groups and keeps 400 days", async () => {
  const t = fakeTotals();
  const day = n => new Date(NOW - n * DAY).toISOString().slice(0, 10);
  await t.storage.put(`day:${day(500)}`, { n: 9, a: 90, v: {}, s: {}, z: {} });   // past 400 days: deleted
  await t.storage.put(`day:${day(3)}`, { n: 2, a: 30, v: {}, s: {}, z: {} });
  await t.storage.put(`day:${day(1)}`, { n: 7, a: 2100, v: { "6.0.0-beta.3": 4, "5.3.4": 2, "5.3.3": 1 },
    s: { "2026-12": 3, "2026-11": 3, "2025-10": 1 }, z: { "0-49": 1, "200-499": 5, "2500+": 1 },
    ok: { n: 6, a: 2080, v: { "6.0.0-beta.3": 4, "5.3.4": 2 }, s: { "2026-12": 3, "2026-11": 3 }, z: { "200-499": 5, "2500+": 1 } } });
  await t.storage.put(`day:${day(0)}`, { n: 1, a: 10, v: {}, s: {}, z: {} });   // today: not over, not shown
  const releases = [{ tag_name: "v6.0.0-beta.3", prerelease: true, published_at: "2026-12-20T00:54:00Z",
                      assets: [{ name: "Hoard-6.0.0-beta.3-windows-setup.exe", download_count: 7 },
                               { name: "Hoard-6.0.0-beta.3-macos-intel.dmg", download_count: 2 },
                               { name: "Hoard-update.json", download_count: 50 }, { name: "SHA256SUMS.txt", download_count: 9 },
                               { name: "Hoard-6.0.0-beta.3-macos-intel.app.tar.gz", download_count: 3 }] },
                    { tag_name: "v5.3.4", published_at: "2026-11-30T10:00:00Z",
                      assets: [{ name: "Hoard-5.3.4-linux-x86_64.AppImage", download_count: 11 }] },
                    { tag_name: "media-2026-12-01", assets: [{ name: "x.exe", download_count: 99 }] },
                    { tag_name: "v6.1.0", draft: true, assets: [] }];
  const snap = await t.object.rebuild(fromGitHub(releases), NOW);
  assert.equal(snap.schema, 1);
  assert.equal(snap.updated, "2026-12-23T12:00:00Z");
  assert.deepEqual(snap.days, [{ day: day(3), hoards: 2, assets: 30, verified: { hoards: 0, assets: 0 } },
                               { day: day(2), hoards: 0, assets: 0, verified: { hoards: 0, assets: 0 } },
                               { day: day(1), hoards: 7, assets: 2100, verified: { hoards: 6, assets: 2080 } }],
                   "a day kept before verified totals were (no ok) counts none as verified");
  assert.equal(snap.day, day(1));
  assert.deepEqual(snap.latest, { day: day(1), hoards: 7, assets: 2100,
    versions: [["6.0.0-beta.3", 4], ["Other", 3]], since: [["2026-11", 3], ["2026-12", 3], ["Other", 1]],
    sizes: [["0-49", 0], ["50-199", 0], ["200-499", 5], ["500-999", 0], ["1000-2499", 0], ["2500+", 0]],
    verified: { hoards: 6, assets: 2080, versions: [["6.0.0-beta.3", 4], ["Other", 2]], since: [["2026-11", 3], ["2026-12", 3]],
                sizes: [["0-49", 0], ["50-199", 0], ["200-499", 5], ["500-999", 0], ["1000-2499", 0], ["2500+", 0]] } });
  assert.deepEqual(snap.downloads, { total: 20, releases: [
    { version: "6.0.0-beta.3", downloads: 9, beta: true, published: "2026-12-20" },
    { version: "5.3.4", downloads: 11, beta: false, published: "2026-11-30" }] }, "installers only, newest first");
  assert.equal(await t.storage.get(`day:${day(500)}`), undefined, "older than 400 days: deleted");
  assert.deepEqual(await t.storage.get("versions"), ["6.0.0-beta.3", "5.3.4"]);
  // GitHub didn't answer: the last download counts stay
  const again = await t.object.rebuild(null, NOW + 12 * 3600000);
  assert.deepEqual(again.downloads, snap.downloads);
});

test("small groups fold into Other", () => {
  assert.deepEqual(folded({ a: 5, b: 2, c: 3, Other: 1 }), [["a", 5], ["c", 3], ["Other", 3]]);
  assert.deepEqual(folded({ "2026-02": 4, "2025-12": 3 }, true), [["2025-12", 3], ["2026-02", 4]]);
  assert.deepEqual(folded({}), []);
  assert.deepEqual(downloads("nope"), { total: 0, releases: [] });
});

test("a ping is counted, from Hoard only", async () => {
  const env = { TOTALS: fakeTotals() };
  assert.equal((await call(env, "POST", "/v1/ping", { body: PING })).status, 204);
  const today = new Date().toISOString().slice(0, 10);
  assert.equal((await env.TOTALS.storage.get(`day:${today}`)).n, 1);
  assert.equal((await call(env, "POST", "/v1/ping", { body: PING, headers: { Origin: "https://example.com" } })).status, 403,
               "never from a web page");
  assert.equal((await call(env, "POST", "/v1/ping", { body: { ...PING, id: "x" } })).status, 400);
  assert.equal((await call(env, "POST", "/v1/ping", { body: "{" })).status, 400);
  assert.equal((await call(env, "POST", "/v1/ping", { body: JSON.stringify(PING), headers: { "Content-Type": "text/plain" } })).status, 415);
  assert.equal((await call(env, "POST", "/v1/ping", { body: { ...PING, pad: "x".repeat(600) } })).status, 400, "too big");
  assert.equal((await call(env, "GET", "/v1/ping")).status, 405);
  assert.equal((await env.TOTALS.storage.get(`day:${today}`)).n, 1, "only the good one counted");
});

test("an address sending too many is turned away", async () => {
  const env = { TOTALS: fakeTotals(), PINGS: fakeLimit(2) };
  const got = [];
  for (let i = 0; i < 4; i++) got.push((await call(env, "POST", "/v1/ping", { body: PING, headers: { "CF-Connecting-IP": "203.0.113.9" } })).status);
  assert.deepEqual(got, [204, 204, 429, 429]);
});

test("the website reads the snapshot, cached a while", async () => {
  const env = { TOTALS: fakeTotals() };
  const none = await call(env, "GET", "/v1/stats");
  assert.equal(none.status, 503, "no snapshot yet");
  await env.TOTALS.object.rebuild(null, NOW);
  const r = await call(env, "GET", "/v1/stats");
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("Access-Control-Allow-Origin"), "https://hoard.furryup.link");
  assert.equal(r.headers.get("Cache-Control"), "public, max-age=1800");
  assert.equal((await r.json()).schema, 1);
  assert.equal((await call(env, "POST", "/v1/stats", { body: {} })).status, 405);
  assert.equal((await call(env, "GET", "/")).status, 404);
});

test("the cron asks GitHub and makes a snapshot", async () => {
  const env = { TOTALS: fakeTotals() };
  const realFetch = globalThis.fetch;
  const asked = [];
  globalThis.fetch = async (url, init) => { asked.push([url, init.headers]); return Response.json([{ tag_name: "v5.3.4", published_at: "2026-11-30T00:00:00Z", assets: [{ name: "a.deb", download_count: 3 }] }]); };
  try {
    let work;
    await worker.scheduled({}, env, { waitUntil: p => { work = p; } });
    await work;
  } finally {
    globalThis.fetch = realFetch;
  }
  assert.equal(asked.length, 1);
  assert.equal(asked[0][0], "https://api.github.com/repos/Soloflighter1010/Hoard-Asset-Manager/releases?per_page=100&page=1");
  assert.equal(asked[0][1].Authorization, undefined, "no token unless one is set");
  assert.equal((await env.TOTALS.storage.get("snapshot")).downloads.total, 3);
  const withToken = [];
  await readReleases({ GITHUB_TOKEN: "t0k" }, async (url, init) => { withToken.push(init.headers.Authorization); return new Response("[]"); });
  assert.deepEqual(withToken, ["Bearer t0k"]);
  assert.equal(await readReleases({}, async () => { throw new Error("offline"); }), null);
  // more than a hundred releases: every page is read, until one isn't full
  const pages = [];
  const many = await readReleases({}, async url => {
    const page = Number(new URL(url).searchParams.get("page"));
    pages.push(page);
    return Response.json(Array.from({ length: page < 3 ? 100 : 7 }, (_, i) => ({ tag_name: `v1.${page}.${i}` })));
  });
  assert.deepEqual([pages, many.length], [[1, 2, 3], 207]);
  assert.equal(await readReleases({}, async () => new Response("nope", { status: 403 })), null);
});
