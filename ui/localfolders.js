// Issue #479: Local's folders (ui/LocalFolders.svelte, HoardUI.localfolders), drawn at the top of Downloads' filters
// while Local is shown, and drawn again only when what they show changes.
import { mount, unmount, flushSync } from 'svelte';
import LocalFolders from './LocalFolders.svelte';
let side = null, was = '';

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
