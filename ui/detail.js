// A product's details in Svelte (HoardUI.detail): products.js draws the frame (its picture, name, store, facts and
// 18+ mark), and show adds under it what the page's own details show (ui/LibraryDetail.svelte or
// ui/DownloadDetail.svelte, with ui/ProductNote.svelte, ui/ProductTags.svelte and ui/ProductSets.svelte). release lets
// go of what's drawn before the frame is drawn again.
import { mount, unmount, flushSync } from 'svelte';
import LibraryDetail from './LibraryDetail.svelte';
import DownloadDetail from './DownloadDetail.svelte';
const PARTS = { library: LibraryDetail, downloads: DownloadDetail };
const drawn = new Map();   // the details: what's drawn in them

export function release(box) {
  if (drawn.has(box)) unmount(drawn.get(box));
  drawn.delete(box);
}
// Add a page's part of the details (by its name in PARTS) at the end of box.
export function show(box, part, m, tr = s => s) {
  if (!box) return;
  release(box);
  if (m) flushSync(() => { drawn.set(box, mount(PARTS[part], { target: box, props: { m, tr } })); });
}
