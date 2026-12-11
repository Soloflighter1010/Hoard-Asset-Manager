// Projects' parts drawn in Svelte (HoardUI.projects): a folder's tile (ui/FolderTile.svelte, issue #424), the
// folders' sidebar (ui/ProjectFolders.svelte, issue #437), and a project's picture in its details
// (ui/ProjectPicture.svelte). shared.js draws the list as markup with a placeholder for
// each, then puts them in their places here; those drawn before (a list drawn again replaces them) are let go first.
import { mount, unmount, flushSync } from 'svelte';
import FolderTile from './FolderTile.svelte';
import ProjectFolders from './ProjectFolders.svelte';
import ProjectPicture from './ProjectPicture.svelte';
let shown = [], side = null, pic = null;

// Put each folder's tile in place of its placeholder ([data-folder-slot] with the folder's number) in box: tiles[i] is
// the folder's {name, index, hay, count, projects: [{initials, hue}], updates}.
export function folders(box, tiles, tr) {
  clear();
  flushSync(() => {
    for (const slot of box.querySelectorAll('[data-folder-slot]')) {
      const props = tiles[+slot.dataset.folderSlot];
      if (props) shown.push(mount(FolderTile, { target: slot.parentNode, anchor: slot, props: { ...props, tr } }));
      slot.remove();
    }
  });
}
// Put the folders' sidebar in place of its placeholder ([data-pj-side]) in box: {folders: [{name, index, count}], all,
// loose (how many are in no folder), current (null: all; '': in none; a folder's name), tag}.
export function sidebar(box, props, tr) {
  if (side) unmount(side);
  side = null;
  const slot = box.querySelector('[data-pj-side]');
  if (!slot) return;
  if (props) flushSync(() => { side = mount(ProjectFolders, { target: slot.parentNode, anchor: slot, props: { ...props, tr } }); });
  slot.remove();
}
// Put a project's picture in place of its placeholder ([data-pj-picture]) in its details: {name, initials, favorite,
// src, pick (file or null: keep it), say}.
export function picture(box, props, tr) {
  if (pic) unmount(pic);
  pic = null;
  const slot = box.querySelector('[data-pj-picture]');
  if (!slot) return;
  if (props) flushSync(() => { pic = mount(ProjectPicture, { target: slot.parentNode, anchor: slot, props: { ...props, tr } }); });
  slot.remove();
}
// Let go of the folders' tiles, their sidebar and a project's picture (the list is drawn again, or put away).
export function clear() {
  for (const tile of shown) unmount(tile);
  shown = [];
  if (side) unmount(side);
  side = null;
  if (pic) unmount(pic);
  pic = null;
}
