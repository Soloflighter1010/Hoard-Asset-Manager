// Sets and Wishlists drawn in Svelte (HoardUI.sets, issue #444): before a set is opened, its buttons and the tiles of
// your sets and wishlists (ui/SetsRoot.svelte, ui/SetTile.svelte); a set or wishlist opened, its head, note and
// photos and a wishlist's tools (ui/SetHead.svelte, ui/SetExtra.svelte, ui/SetPhotos.svelte), and its products that
// the page has no tile of its own for (ui/SetMore.svelte, ui/SetItem.svelte). shared.js makes their models (drawSets)
// and puts each part in again only when its model changes, so a note being written isn't lost when the page is drawn
// again; the one drawn before is let go first. While the sets are read, and their pictures in view come in, a splash
// covers them (ui/SetsSplash.svelte: opening and ready). And what two of its pop-ups hold: share and photoMarks.
import { mount, unmount, flushSync } from 'svelte';
import SetsRoot from './SetsRoot.svelte';
import SetHead from './SetHead.svelte';
import SetMore from './SetMore.svelte';
import SetsSplash from './SetsSplash.svelte';
import ShareLink from './ShareLink.svelte';
import PhotoMarks from './PhotoMarks.svelte';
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

// Draw what a pop-up of Sets' holds in box: {part, close}, close letting go of it once the pop-up has gone.
function inside(box, Part, props, tr) {
  let part;
  flushSync(() => { part = mount(Part, { target: box, props: { ...props, tr } }); });
  return { part, close: () => { unmount(part); } };
}
// Share's window (ui/ShareLink.svelte), and marking products on a photo (ui/PhotoMarks.svelte).
export const share = (box, props, tr) => inside(box, ShareLink, props, tr);
export const photoMarks = (box, props, tr) => inside(box, PhotoMarks, props, tr);

let splash = null;   // the splash up now: {at, part}; at: where it was put up for ("*" the sets, else a set's id)
let openedAt = "";   // where Sets and Wishlists was last opened, its splash up or gone ("" for not in Sets)

// Sets and Wishlists opened at a place (at: "*" for every set, a set's id, or "" for gone from Sets): the splash put up
// in box for it, with props {title, host, watch} (ui/SetsSplash.svelte's), and one up for another place taken down.
// The same place again does nothing, its splash gone or not: the page is drawn often, and one opened already isn't
// covered again while you're in it.
export function opening(box, at, props, tr) {
  if (at === openedAt) return;
  openedAt = at;
  if (splash) splash.part.close();   // (it takes itself off the page once it has faded)
  splash = null;
  if (!at || !props || !box) return;
  const made = { at, part: null };
  made.part = mount(SetsSplash, { target: box, props: { ...props, tr, done: () => {
    unmount(made.part);
    if (splash === made) splash = null;
  } } });
  splash = made;
}
// What opened at that place is drawn: its splash waits for the pictures in view, then goes.
export function ready(at) { if (splash && splash.at === at) splash.part.ready(); }
