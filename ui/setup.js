// The setup assistant's Svelte steps (HoardUI.setup): library.js draws each step, and a step drawn here is mounted in
// the box it leaves for it. features: the parts of Hoard you'll use, with presets (ui/SetupFeatures.svelte, #439).
import { mount, unmount, flushSync } from 'svelte';
import SetupFeatures from './SetupFeatures.svelte';
let shown = null;

// Draw the features step in box: {features (ui/settings.js's FEATURES), on ({key: false} for one off), change(on),
// tr}. The step before it, drawn again, is unmounted first.
export function features(box, props) {
  if (shown) unmount(shown);
  shown = null;
  flushSync(() => { shown = mount(SetupFeatures, { target: box, props }); });
}
