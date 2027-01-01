// Hoard's mascot on the website, on every page (one of each page's scripts asks for this: site.js, or its own): on the heap at
// the top of the front page (HeapMascot.svelte, in its own place there), and going along with you (Companion.svelte), which the
// footer sends away or has back (MascotSwitch.svelte). It comes once the page is drawn, with its styles (site/mascot.css), so nothing waits for it;
// when motion is reduced it doesn't go along, and only stands on the front page.
import { mount } from "svelte";
import HeapMascot from "./HeapMascot.svelte";
import Companion from "./Companion.svelte";
import MascotSwitch from "./MascotSwitch.svelte";
import { attend, mind, readAway } from "./mind.svelte.js";
import { motionOk } from "./confetti.js";
import { UP } from "./say.js";

const styles = document.createElement("link");
styles.rel = "stylesheet";
styles.href = `${UP}mascot.css`;
styles.onload = () => {
  const heap = document.getElementById("heroHeap"), foot = document.querySelector(".foot-links"), moves = motionOk();
  readAway();
  if (heap) mount(HeapMascot, { target: heap, props: { heap } });
  if (!moves) return;
  attend();
  mount(Companion, { target: document.body });
  if (foot) mount(MascotSwitch, { target: foot });
  setTimeout(() => { mind.comes = true; }, 500);
};
document.head.append(styles);
