// A product's details in Svelte (HoardUI.detail, issue #444): the frame the Library and Downloads share
// (ui/ProductFrame.svelte: its picture, name, store, facts and 18+ mark) with the page's own part under it
// (ui/LibraryDetail.svelte or ui/DownloadDetail.svelte, with ui/ProductNote.svelte, ui/ProductTags.svelte and
// ui/ProductSets.svelte). products.js makes the frame's model, and each page its part's. release lets go of what's
// drawn, and empties the box.
import { mount, unmount, flushSync } from 'svelte';
import ProductFrame from './ProductFrame.svelte';
import LibraryDetail from './LibraryDetail.svelte';
import DownloadDetail from './DownloadDetail.svelte';
const PARTS = { library: LibraryDetail, downloads: DownloadDetail };
const drawn = new Map();   // the details: what's drawn in them

export function release(box) {
  if (drawn.has(box)) unmount(drawn.get(box));
  drawn.delete(box);
  box.replaceChildren();
}
// Draw a product's details in box: the frame (f), and a page's part of them (by its name in PARTS), from m.
export function show(box, part, f, m, tr = s => s) {
  release(box);
  flushSync(() => { drawn.set(box, mount(ProductFrame, { target: box, props: { f, Part: PARTS[part], m, tr } })); });
}
