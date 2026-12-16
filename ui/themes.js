// Settings' themes (Look and feel) drawn in Svelte (HoardUI.themes, ui/ThemePicker.svelte): tabs of a few themes
// each, as cards with a small picture of Hoard in their colours, in place of one long list. shared.js fills it each
// time Settings is filled, and saves a theme as it saved the old list's: each card is a radio button named setTheme.
import { mount, flushSync } from 'svelte';
import ThemePicker from './ThemePicker.svelte';
const shown = new WeakMap();   // a box: the picker drawn in it

// Draw the picker in box, or bring the one there up to date: {themes, groups, theme, mode, tr}.
export function show(box, props) {
  flushSync(() => {
    const was = shown.get(box);
    if (was) { was.set(props); return; }
    box.replaceChildren();
    shown.set(box, mount(ThemePicker, { target: box, props }));
  });
}
