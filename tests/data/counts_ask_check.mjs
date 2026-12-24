// Runs shared.js's askCounts() (the one-time window asking whether to share anonymous counts) with stand-ins for the
// page, and checks when it asks, what saying yes or no does, and that it asks only once. tests/test_usage.py runs it.
import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const shared = readFileSync(new URL("../../hoard/web/shared.js", import.meta.url), "utf8");
const start = shared.indexOf("let countsAsking = false;");
const end = shared.indexOf("// on each page: carry on where the tour was", start);
assert.ok(start > 0 && end > start, "askCounts is in shared.js");
const code = shared.slice(start, end);

async function run({ ui = { toured: true }, settings = { counts_sent_by_build: true, share_counts: false }, answer = true,
                     setup = true, tourNoteShown = false, dialogOpen = false } = {}) {
  const seen = { asked: [], posted: [], saved: [], toasts: [] };
  const UI = { ...ui };
  const context = {
    UI, DATA: { setup_done: setup }, TOUR: { i: -1 }, SETTINGS: null,
    $: sel => sel === "#tourNote" ? { hidden: !tourNoteShown } : null,
    document: { querySelector: sel => sel === "dialog[open]" && dialogOpen ? {} : null },
    api: async () => ({ json: async () => settings }),
    ask: async (text, ok, danger, cancel) => { seen.asked.push({ text, ok, cancel }); return answer; },
    apiPost: async (url, body) => { seen.posted.push([url, body]); return { ok: true, data: { settings: { ...settings, ...body } } }; },
    uiSave: part => { Object.assign(UI, part); seen.saved.push(part); },
    toast: text => seen.toasts.push(text),
  };
  vm.createContext(context);
  vm.runInContext(code + "\nthis.askCounts = askCounts;", context);
  await context.askCounts();
  return { seen, UI, context };
}

// After an update: asked once; yes turns Share anonymous counts on
{
  const { seen, UI, context } = await run();
  assert.equal(seen.asked.length, 1);
  assert.match(seen.asked[0].text, /^Share anonymous counts with Hoard's website\?\n\n/);
  assert.match(seen.asked[0].text, /the version you run, the month you installed it, and about how many assets you have, rounded to 10/);
  assert.match(seen.asked[0].text, /Settings, under Anonymous counts/);
  assert.deepEqual([seen.asked[0].ok, seen.asked[0].cancel], ["Share counts", "Don't share"]);
  assert.equal(JSON.stringify(seen.posted), JSON.stringify([["/api/settings", { share_counts: true }]]));
  assert.equal(UI.counts_asked, true);
  assert.equal(context.SETTINGS.share_counts, true);
  await context.askCounts();
  assert.equal(seen.asked.length, 1, "never asked twice");
}
// Don't share, Escape or closing: it stays off, and isn't asked again
{
  const { seen, UI } = await run({ answer: false });
  assert.equal(seen.asked.length, 1);
  assert.equal(seen.posted.length, 0);
  assert.equal(UI.counts_asked, true);
}
// Not asked: already answered, a copy run from source, already on, a new install before the tour's offer is answered,
// the tour's offer showing, setup not done, or another window open
for (const [why, opts] of [
  ["answered", { ui: { toured: true, counts_asked: true } }],
  ["run from source", { settings: { counts_sent_by_build: false, share_counts: false } }],
  ["already on", { settings: { counts_sent_by_build: true, share_counts: true } }],
  ["tour not answered", { ui: {} }],
  ["tour offered", { tourNoteShown: true }],
  ["setup not done", { setup: false }],
  ["another window", { dialogOpen: true }],
]) {
  const { seen } = await run(opts);
  assert.equal(seen.asked.length, 0, why);
  assert.equal(seen.posted.length, 0, why);
}
console.log("askCounts asks once, and only when it should");
