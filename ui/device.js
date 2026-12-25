// Notifications on this device in Svelte (HoardUI.device, ui/DeviceAlerts.svelte, issue #457): Settings draws them in
// its box each time it's filled, with what's chosen now.
import { mount, unmount, flushSync } from 'svelte';
import DeviceAlerts from './DeviceAlerts.svelte';
const shown = new WeakMap();   // a box: what's drawn in it

// Draw this device's notifications in box: {canNotify, off (Windows has notifications off), events: [{key, label}],
// chosen, countsOnly, save(part), test(sample) (its answer), system() (open Windows' settings), tr}. What was drawn there before goes first.
export function show(box, props) {
  flushSync(() => {
    if (shown.has(box)) unmount(shown.get(box));
    box.replaceChildren();
    shown.set(box, mount(DeviceAlerts, { target: box, props }));
  });
}
