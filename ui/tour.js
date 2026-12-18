// The tour in Svelte (HoardUI.tour): shared.js runs the tour (its steps, the ring, where the card goes) and says what
// the card shows; card draws it in the tour's card (ui/TourCard.svelte), and note a New here note in its own box
// (ui/SpotNote.svelte). props null: let it go, before the card or the note goes.
import { mount, unmount, flushSync } from 'svelte';
import TourCard from './TourCard.svelte';
import SpotNote from './SpotNote.svelte';
const drawn = new Map();   // box: what's drawn in it

function show(box, part, props) {
  if (!box) return;
  if (drawn.has(box)) unmount(drawn.get(box));
  drawn.delete(box);
  box.textContent = '';
  if (props) flushSync(() => { drawn.set(box, mount(part, { target: box, props })); });
}
export const card = (box, props) => show(box, TourCard, props);
export const note = (box, props) => show(box, SpotNote, props);
