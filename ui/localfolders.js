// Issue #479: Local's folders (ui/LocalFolders.svelte, HoardUI.localfolders), drawn at the top of Downloads' filters
// while Local is shown, and drawn again only when what they show changes; and as tiles at the start of Local's grid
// (ui/LocalFolderTile.svelte), as Projects' are, while all of Local is shown.
import { mount, unmount, flushSync } from 'svelte';
import LocalFolders from './LocalFolders.svelte';
import LocalFolderTile from './LocalFolderTile.svelte';
let side = null, was = '', tiled = [];

// Draw them in box: props {folders: [{name, count}], all, loose (how many are in no folder), current (null: all; '':
// in none; a folder's name)}; null takes them away.
export function draw(box, props, tr) {
  const now = props ? JSON.stringify(props) : '';
  if (now === was && (side || !props)) return;
  was = now;
  if (side) unmount(side);
  side = null;
  box.replaceChildren();
  if (props) flushSync(() => { side = mount(LocalFolders, { target: box, props: { ...props, tr } }); });
}

// The folders' tiles, for the start of the grid: an element that lays its tiles out as the grid's own (display:
// contents), each folder {name, count, papers: [{initials, h, src, adult}], problems, updates}. The same folders as
// last time give the same element, so their pictures aren't asked for and drawn again at each of the grid's redraws;
// others, new tiles (those drawn before let go). With no folders, null (and those drawn before let go).
let tileBox = null, tilesWere = '';
export function tiles(folders, tr) {
  const now = JSON.stringify(folders);
  if (tileBox && now === tilesWere) return tileBox;
  for (const t of tiled) unmount(t);
  tiled = []; tileBox = null; tilesWere = '';
  if (!folders.length) return null;
  const box = document.createElement('div');
  box.className = 'lf-tiles';
  box.style.display = 'contents';
  flushSync(() => {
    folders.forEach((f, index) => tiled.push(mount(LocalFolderTile, { target: box, props: { ...f, index, tr } })));
  });
  tileBox = box; tilesWere = now;
  return box;
}
