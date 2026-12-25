// The compiled trial has one small public boundary; Python releases serve the checked-in bundle without Node.
import { mount, unmount, flushSync } from 'svelte';
import LookInside from './LookInside.svelte';
import InsideBlocks from './InsideBlocks.svelte';
export { looker } from './insidelook.js';
const windows = new WeakMap();
const trees = new WeakMap();   // the tree each window draws
const opened = new WeakMap();   // a window's folders put in as they were opened (folder), let go with its tree

// Let go of the folders put in a window's tree as they were opened.
function letGo(target) {
  for (const part of opened.get(target) || []) unmount(part);
  opened.delete(target);
}

// Mount once, then update the component's model synchronously for the existing window's delegated events.
export function render(target, model, tr) {
  let component = windows.get(target);
  if (trees.get(target) !== model.tree) letGo(target);
  flushSync(() => {
    if (component) component.update(model);
    else { target.replaceChildren(); component = mount(LookInside, { target, props: { initial: model, tr } }); windows.set(target, component); }
  });
  trees.set(target, model.tree);
}
// Put one folder's own part (InsideBlocks' parts) at the end of where (an opened folder, or a package's slot) in the
// window target's tree. look: this file's looker.
export function folder(target, where, m, look, tr) {
  let part = null;
  flushSync(() => { part = mount(InsideBlocks, { target: where, props: { m, look, tr } }); });
  if (!opened.has(target)) opened.set(target, []);
  opened.get(target).push(part);
}
// Update selection/busy state without redrawing package folders or the focused search field.
export function bar(target, model) {
  const component = windows.get(target);
  if (component) flushSync(() => component.updateBar(model));
}
// Release the component before showing a different file's loading/error state.
export function clear(target) {
  const component = windows.get(target);
  letGo(target);
  trees.delete(target);
  if (component) { unmount(component); windows.delete(target); }
}
