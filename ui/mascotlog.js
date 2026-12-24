// The list of what went wrong, opened from the mascot (HoardUI.mascotlog, ui/MascotLog.svelte): made the first time it's
// opened, at the end of the page, and shown again after that. Returns the window drawn.
import { mount, flushSync } from 'svelte';
import MascotLog from './MascotLog.svelte';

export function make(props) {
  let drawn;
  flushSync(() => { drawn = mount(MascotLog, { target: document.body, props }); });
  return drawn;
}
