// The heap's boxes, falling over the page for a moment (issue #279: Confetti.svelte), unless motion is reduced.
import { mount, unmount } from "svelte";
import Confetti from "./Confetti.svelte";

// Whether things may move: your computer doesn't ask for less.
export const motionOk = () => !matchMedia("(prefers-reduced-motion: reduce)").matches;
// Let them fall.
export function confetti() {
  if (!motionOk()) return;
  const fall = mount(Confetti, { target: document.body });
  setTimeout(() => unmount(fall), 4000);
}
