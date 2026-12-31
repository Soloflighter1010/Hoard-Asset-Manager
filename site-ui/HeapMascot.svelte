<script>
  // The mascot at the top of the front page: Hoard's logo drawn big, whose gold box wakes, gets up on its legs and waves. It
  // looks at your pointer and at what you point at (mind.svelte.js), and once the heap has scrolled away it jumps down to go
  // along with you (Companion.svelte), and climbs back when you're back. Reduced motion: it's awake, and stays there, still.
  import { onMount } from "svelte";
  import Mascot from "./Mascot.svelte";
  import Bubble from "./Bubble.svelte";
  import { ACTS } from "./mascot-core.js";
  import { motionOk } from "./confetti.js";
  import { doing, feel, mind, pet, say } from "./mind.svelte.js";
  let { heap } = $props();   // heap: the page's own drawing of it (its box in gold hides while it's up)
  let woken = $state(false), spot = $state();

  $effect(() => { heap.dataset.is = !woken ? "asleep" : mind.heap === "on" ? "up" : "out"; });
  onMount(() => {
    const still = !motionOk(), timers = [];
    const wake = () => {
      woken = true;
      if (still) return;
      feel({ pose: "idle", act: "land" }, ACTS.land, { pose: "idle", act: "wave" }, ACTS.wave);
      timers.push(setTimeout(() => { if (mind.heap === "on") say("Hi!"); }, 500), setTimeout(() => feel({ pose: "idle", act: "look" }, ACTS.look), 3200));
    };
    mind.heap = "on";
    if (still) wake();
    else {
      timers.push(setTimeout(() => { heap.dataset.is = "stirring"; }, 500), setTimeout(wake, 1250));
    }
    // Off it goes once most of the heap is out of the window, and back when it's in it again.
    const seen = new IntersectionObserver(([e]) => {
      if (still || !mind.comes || mind.away) return;
      if (mind.heap === "on" && e.intersectionRatio < .3) {
        mind.from = woken ? spot.getBoundingClientRect() : null;
        woken = true;
        mind.heap = "off";
      } else if (mind.heap === "off" && e.intersectionRatio > .6) mind.heap = "on";
    }, { threshold: [0, .3, .6, .9] });
    seen.observe(heap);
    return () => { timers.forEach(clearTimeout); seen.disconnect(); };
  });
</script>

{#if woken}
  <button type="button" class="heap-mascot" class:gone={mind.heap !== "on"} aria-label="Pet Hoard's mascot" bind:this={spot} onclick={pet}>
    <Mascot doing={doing()} />
    {#if mind.heap === "on"}<Bubble words={mind.words} />{/if}
  </button>
{/if}
