// Sets and Wishlists drawn in Svelte (HoardUI.sets, issue #444): before a set is opened, its buttons and the tiles of
// your sets and wishlists (ui/SetsRoot.svelte, ui/SetTile.svelte); a set or wishlist opened, its head, note and
// photos and a wishlist's tools (ui/SetHead.svelte, ui/SetExtra.svelte, ui/SetPhotos.svelte), and its products that
// the page has no tile of its own for (ui/SetMore.svelte, ui/SetItem.svelte). shared.js makes their models (drawSets)
// and puts each part in again only when its model changes, so a note being written isn't lost when the page is drawn
// again; the one drawn before is let go first.
import { mount, unmount, flushSync } from 'svelte';
import SetsRoot from './SetsRoot.svelte';
import SetHead from './SetHead.svelte';
import SetMore from './SetMore.svelte';
const VIEWS = { root: SetsRoot, head: SetHead };
const drawn = new Map();   // box: the part drawn in it

// Draw Part in box (in place of what's there), or nothing when props is null.
function put(box, Part, props, tr) {
  if (drawn.has(box)) unmount(drawn.get(box));
  drawn.delete(box);
  box.textContent = '';
  if (Part && props) flushSync(() => { drawn.set(box, mount(Part, { target: box, props: { ...props, tr } })); });
}

// #setView: kind 'root' (SetsRoot's model), 'reading' (still reading them) or 'head' (SetHead's); null for nothing.
export function view(box, kind, props, tr) {
  put(box, kind === 'reading' ? SetsRoot : VIEWS[kind], kind === 'reading' ? { reading: true } : props, tr);
}
// #setMore: SetMore's model, or null for nothing.
export function more(box, props, tr) { put(box, SetMore, props, tr); }
