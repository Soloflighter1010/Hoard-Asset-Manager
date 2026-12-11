// Disk space at a glance, drawn in Svelte (HoardUI.space, ui/SpaceOverview.svelte, issues #447 and #465): the page
// (downloads.js) says what's downloaded, as its tiles count it, and the overview's charts and lists are drawn from
// that, so their totals are the tiles'. figures adds it up the same way, for the tests.
import { mount, flushSync } from 'svelte';
import SpaceOverview from './SpaceOverview.svelte';
import { ranked, drives, growth } from './spacefigures.js';
const shown = new WeakMap();   // a box: the overview drawn in it

// Draw the overview in box, or bring the one there up to date: model is {downloads: [{size, kinds, store, creator,
// added, library}], kinds: [[kind, name]], libraries: [{n, name}], drives (from /api/space, or null while it's
// read), freeable: [{key, label, detail, count, bytes, pressed}], open, size (bytes as words), onOpen, onFree}.
export function show(box, model) {
  flushSync(() => {
    const was = shown.get(box);
    if (was) { was.set(model); return; }
    box.replaceChildren();
    shown.set(box, mount(SpaceOverview, { target: box, props: { model } }));
  });
}

// What the overview shows for model, as figures: by kind, store and creator; each drive; and how it grew.
export function figures(model) {
  return { ...ranked(model.downloads, model.kinds), drives: drives(model.drives, model.libraries, model.downloads),
           growth: growth(model.downloads) };
}
