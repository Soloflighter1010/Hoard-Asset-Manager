// The setup assistant in Svelte (HoardUI.setup): library.js says which step to show and what it knows (setupModel),
// and wires the step once it's drawn. step: the step itself (ui/SetupStep.svelte); dots: how far along you are
// (ui/SetupDots.svelte); features: the parts of Hoard you'll use, with presets, in the features step's box
// (ui/SetupFeatures.svelte, #439).
import { mount, unmount, flushSync } from 'svelte';
import SetupFeatures from './SetupFeatures.svelte';
import SetupStep from './SetupStep.svelte';
import SetupDots from './SetupDots.svelte';
import { release } from './fields.js';
let shown = null, drawn = null, dotted = null;

// Draw the features step in box: {features (ui/settings.js's FEATURES), on ({key: false} for one off), change(on),
// tr}. The step before it, drawn again, is unmounted first.
export function features(box, props) {
  if (shown) unmount(shown);
  shown = null;
  flushSync(() => { shown = mount(SetupFeatures, { target: box, props }); });
}

// Draw step name in box (#setupBody) from its model m, in place of the step before it and what was drawn in it.
export function step(box, name, m, tr = s => s) {
  if (shown) unmount(shown);
  shown = null;
  if (drawn) { release(box); unmount(drawn); }
  drawn = null;
  box.textContent = '';
  flushSync(() => { drawn = mount(SetupStep, { target: box, props: { name, m, tr } }); });
}

// Draw the steps as dots in box (#setupSteps): count of them, each to at done.
export function dots(box, count, at) {
  if (dotted) unmount(dotted);
  box.textContent = '';
  flushSync(() => { dotted = mount(SetupDots, { target: box, props: { count, at } }); });
}
