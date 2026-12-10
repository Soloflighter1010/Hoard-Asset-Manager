// When the news comes, in Svelte (HoardUI.notifywhen, ui/NotifyWhen.svelte, issue #457): Settings draws it in its box
// each time it's filled, or its addresses change, with what's chosen now.
import { mount, unmount, flushSync } from 'svelte';
import NotifyWhen from './NotifyWhen.svelte';
const shown = new WeakMap();   // a box: what's drawn in it

// Draw it in box: {places: [{id, name, label}], chosen: {id: "immediate" | "digest" | "off"}, digestAt, waiting,
// prices, rule, minPct, save(part), sendNow(), tr}. What was drawn there before goes first.
export function show(box, props) {
  flushSync(() => {
    if (shown.has(box)) unmount(shown.get(box));
    box.replaceChildren();
    shown.set(box, mount(NotifyWhen, { target: box, props }));
  });
}
