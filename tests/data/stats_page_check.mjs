// tests/test_stats_page.py: site/stats.js run on a sample snapshot (stats-sample.json, made-up numbers) with a small
// stand-in for the page, so its numbers and charts are checked without a browser. Exits non-zero, saying why, if any
// number or chart is missing, if anything is put on the page as markup, or if a counter that can't be read isn't said.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, "..", "..");
const script = fs.readFileSync(path.join(repo, "site", "stats.js"), "utf8");
const html = fs.readFileSync(path.join(repo, "site", "stats.html"), "utf8");
const sample = JSON.parse(fs.readFileSync(path.join(here, "stats-sample.json"), "utf8"));

// Just enough of the DOM for stats.js
class Node {
  constructor(tag, doc) { this.tagName = tag; this.doc = doc; this.children = []; this.attrs = {}; this.style = {};
    this.listeners = {}; this._text = ""; this.parentElement = null; this.hidden = false;
    const classes = () => (this.attrs.class || "").split(" ").filter(Boolean);
    this.classList = { add: c => { this.attrs.class = [...new Set([...classes(), c])].join(" "); },
                       toggle: (c, on) => { this.attrs.class = (on ? [...new Set([...classes(), c])] : classes().filter(k => k !== c)).join(" "); } }; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "id") this.doc.ids[v] = this; }
  getAttribute(k) { return this.attrs[k] ?? null; }
  get dataset() { return Object.fromEntries(Object.entries(this.attrs).filter(([k]) => k.startsWith("data-"))
    .map(([k, v]) => [k.slice(5), v])); }
  append(...kids) { for (const k of kids) { k.parentElement = this; this.children.push(k); } }
  appendChild(k) { this.append(k); return k; }
  replaceChildren(...kids) { this.children = []; this.append(...kids); }
  set textContent(t) { this.children = []; this._text = String(t); }
  get textContent() { return this._text + this.children.map(c => c.textContent).join(""); }
  set innerHTML(v) { throw new Error("markup put on the page"); }
  addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); }
  fire(type, ev = {}) { for (const fn of this.listeners[type] || []) fn({ clientX: 300, ...ev }); }
  get clientWidth() { return 900; }
  get offsetWidth() { return 120; }
  get offsetHeight() { return 40; }
  getBoundingClientRect() { return { left: 0, top: 0, right: 900, width: 900, height: 280 }; }
  closest() { return null; }
  all(pred, out = []) { if (pred(this)) out.push(this); for (const c of this.children) c.all(pred, out); return out; }
}
function page() {
  const doc = { ids: {} };
  doc.createElement = tag => new Node(tag, doc);
  doc.createElementNS = (ns, tag) => new Node(tag, doc);
  doc.getElementById = id => doc.ids[id];
  const main = new Node("main", doc);
  // every element with an id in stats.html, and its buttons
  for (const [, tag, attrs] of html.matchAll(/<(\w+)([^>]*\sid="[^"]+"[^>]*)>/g)) {
    const n = new Node(tag, doc);
    for (const [, k, v] of attrs.matchAll(/([\w-]+)="([^"]*)"/g)) n.setAttribute(k, v);
    main.append(n);
  }
  const buttons = [];
  for (const group of html.matchAll(/<div class="toggle"[^>]*>([\s\S]*?)<\/div>/g)) {
    const box = new Node("div", doc);
    for (const [, attrs] of group[1].matchAll(/<button([^>]*)>/g)) {
      const b = new Node("button", doc);
      for (const [, k, v] of attrs.matchAll(/([\w-]+)="([^"]*)"/g)) b.setAttribute(k, v);
      box.append(b);
      buttons.push(b);
    }
    main.append(box);
  }
  doc.querySelectorAll = sel => sel.includes("data-trend") ? buttons : [];
  doc.querySelector = sel => sel === "main" ? main : null;
  return { doc, main, buttons };
}

async function run(fetcher) {
  const { doc, main, buttons } = page();
  const context = { document: doc, window: { addEventListener() {} }, fetch: fetcher, setTimeout, clearTimeout,
                    Intl, Date, Math, Number, JSON, Object, Array, String, Map, Promise, Error, isNaN };
  vm.runInNewContext(script, context);
  await new Promise(r => setTimeout(r, 50));
  return { doc, main, buttons };
}

// A snapshot: every tile and chart filled
{
  const { doc, main, buttons } = await run(async url => {
    assert.equal(url, "https://hoard-stats.furryup.link/v1/stats");
    return { ok: true, json: async () => sample };
  });
  const text = id => doc.getElementById(id).textContent;
  assert.equal(text("tileHoards"), sample.latest.hoards.toLocaleString("en"));
  assert.equal(text("tileAssets"), sample.latest.assets.toLocaleString("en"));
  assert.equal(text("tileVersion"), "5.3.4");
  assert.match(text("tileVersionNote"), /^Run by \d+% of them$/);
  assert.equal(text("tileDownloads"), sample.downloads.total.toLocaleString("en"));
  assert.match(text("statsUpdated"), /^Updated .+ The numbers are rough estimates for Dec 22, 2026, and change every 12 hours\.$/);
  const trend = doc.getElementById("trendChart");
  assert.equal(trend.all(n => n.attrs.class === "line").length, 1, "the daily line");
  assert.equal(doc.getElementById("trendTable").all(n => n.tagName === "tr").length, sample.days.length + 1, "a row a day");
  const rows = id => doc.getElementById(id).all(n => (n.attrs.class || "").split(" ")[0] === "row").length;
  assert.equal(rows("versionsChart"), sample.latest.versions.length);
  assert.equal(rows("sizesChart"), 6);
  assert.equal(rows("releasesChart"), sample.downloads.releases.length);
  assert.equal(doc.getElementById("sinceChart").all(n => (n.attrs.class || "").split(" ")[0] === "col").length, sample.latest.since.length);
  assert.ok(doc.getElementById("releasesChart").textContent.includes("6.0.0 β3"), "betas marked β");
  // Verified Hoards only: every number from the verified totals, and GitHub's downloads out of view (the page's CSS
  // hides .downloads-part under it)
  assert.doesNotMatch(main.attrs.class || "", /verified-only/, "off until chosen");
  const only = doc.getElementById("verifiedOnly");
  only.checked = true;
  only.fire("change");
  assert.match(main.attrs.class, /verified-only/);
  assert.equal(text("tileHoards"), sample.latest.verified.hoards.toLocaleString("en"));
  assert.equal(text("tileAssets"), sample.latest.verified.assets.toLocaleString("en"));
  assert.match(text("statsUpdated"), / Showing verified Hoards only\.$/);
  assert.equal(rows("versionsChart"), sample.latest.verified.versions.length);
  assert.equal(doc.getElementById("trendTable").all(n => n.tagName === "td")[1].textContent,
               sample.days[sample.days.length - 1].verified.hoards.toLocaleString("en"), "the daily numbers too");
  only.checked = false;
  only.fire("change");
  assert.doesNotMatch(main.attrs.class, /verified-only/);
  assert.equal(text("tileHoards"), sample.latest.hoards.toLocaleString("en"));
  // the Assets button draws the assets
  buttons.find(b => b.dataset.trend === "assets").fire("click");
  assert.match(trend.all(n => n.tagName === "svg")[0].attrs["aria-label"], /^Assets counted each day/);
  // and the pointer over the chart shows that day
  trend.all(n => n.attrs.class === "hit")[0].fire("pointermove", { clientX: 450 });
  assert.match(trend.all(n => n.attrs.class === "chart-tip")[0].textContent, /, \d{4}About [\d,]+ assets$/);
}

// A handful of Hoards: whole numbers on the axis, every version still adds up, and small months go last as Other
{
  const few = { ...sample, days: sample.days.slice(-3).map((d, i) => ({ ...d, hoards: i + 1, assets: (i + 1) * 10 })),
                latest: { ...sample.latest, hoards: 30, versions: Array.from({ length: 10 }, (_, i) => [`5.3.${i}`, 3]),
                          since: [["Other", 4], ["2026-11", 10], ["2026-10", 16]] } };
  const { doc } = await run(async () => ({ ok: true, json: async () => few }));
  const axis = doc.getElementById("trendChart").all(n => n.attrs.class === "axis").map(n => n.textContent);
  assert.ok(axis.length && axis.every(t => !/\d\.\d/.test(t)), `no fractions of a Hoard: ${axis}`);
  const rows = doc.getElementById("versionsChart").all(n => (n.attrs.class || "").split(" ")[0] === "row");
  assert.equal(rows.length, 8, "the seven most used and Other");
  assert.match(rows[7].textContent, /^Other9 · 30%$/, "the other three versions' Hoards in Other");
  const months = doc.getElementById("sinceChart").all(n => n.attrs.class === "axis" && /^[A-Z]/.test(n.textContent)).map(n => n.textContent);
  assert.equal(months[months.length - 1], "Other", `small months last, as Other: ${months}`);
}

// No snapshot: the page says the numbers aren't available
{
  const { doc, main } = await run(async () => ({ ok: false, status: 503, json: async () => ({}) }));
  assert.equal(doc.getElementById("statsUpdated").textContent, "The numbers aren't available right now. Try again later.");
  assert.match(main.attrs.class, /stats-missing/);
}
// An answer that isn't a snapshot is treated the same
{
  const { doc } = await run(async () => ({ ok: true, json: async () => ({ schema: 2 }) }));
  assert.equal(doc.getElementById("statsUpdated").textContent, "The numbers aren't available right now. Try again later.");
}
console.log("stats.js draws the sample snapshot");
