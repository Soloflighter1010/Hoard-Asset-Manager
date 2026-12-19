// A product's tile (ui/ProductTile.svelte, HoardUI.tiles), for the grids of the Library and Downloads: products.js's
// productTile makes its values and picture, tile draws it, and lazyCards lets go of a grid's tiles before drawing them
// again (release).
import { mount, unmount, flushSync } from 'svelte';
import ProductTile from './ProductTile.svelte';
const drawn = new WeakMap();   // a tile's button -> its component, to let go of it

// A tile for m (see ProductTile.svelte), as its button: not yet on the page, for the grid to add.
export function tile(m) {
  const box = document.createDocumentFragment();
  let part = null;
  flushSync(() => { part = mount(ProductTile, { target: box, props: { m } }); });
  const node = box.querySelector('button');
  drawn.set(node, part);
  return node;
}
// Let go of the tiles drawn in box (before they're drawn again).
export function release(box) {
  if (!box) return;
  for (const node of box.querySelectorAll('button.slot')) {
    const part = drawn.get(node);
    if (part) { drawn.delete(node); unmount(part); }
  }
}
