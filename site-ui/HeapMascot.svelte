<script>
  // The mascot at the top of the front page: Hoard's logo drawn big, whose gold box wakes, gets up on its legs and waves. It
  // looks at your pointer and at what you point at (mind.svelte.js), and once the heap has scrolled away it jumps down to go
  // along with you (Companion.svelte), and climbs back when you're back. Reduced motion: it's awake, and stays there, still.
  import { onMount } from "svelte";
  import Mascot from "./Mascot.svelte";
  import Bubble from "./Bubble.svelte";
  import { ACTS } from "./mascot-core.js";
  import { motionOk } from "./confetti.js";
  import { doing, fancy, mind, pet, say } from "./mind.svelte.js";
  let { heap } = $props();   // heap: the page's own drawing of it (its box in gold hides while it's up)
  const still = !motionOk();
  let woken = $state(false), spot = $state(), seen = $state(1);   // seen: how much of the heap is in the window

  $effect(() => { heap.dataset.is = !woken ? "asleep" : mind.heap === "on" ? "up" : "out"; });
  // Off it goes once most of the heap is out of the window, and back when that's in it again. Sent away, it's on the heap,
  // as the logo has it.
  $effect(() => {
    const goes = !still && mind.comes && !mind.away;
    if (mind.heap === "off" && (!goes || seen > .6)) mind.heap = "on";
    else if (mind.heap === "on" && goes && seen < .3) {
      const r = woken && spot.getBoundingClientRect();
      mind.from = r && r.bottom > -innerHeight ? r : null;   // (far up the page: it comes from the side)
      woken = true;
      mind.heap = "off";
    }
  });
  onMount(() => {
    const timers = [];
    // Up it gets, and says hello.
    const wake = () => {
      woken = true;
      if (still) return;
      fancy({ pose: "idle", act: "land" }, ACTS.land, { pose: "idle", act: "wave" }, ACTS.wave);
      timers.push(setTimeout(() => { if (mind.heap === "on") say("Hi!"); }, 500), setTimeout(() => fancy({ pose: "idle", act: "look" }, ACTS.look), 3200));
    };
    mind.heap = "on";
    if (still) wake();
    else {
      timers.push(setTimeout(() => { heap.dataset.is = "stirring"; }, 500), setTimeout(wake, 1250));
    }
    const eye = new IntersectionObserver(all => { seen = all.at(-1).intersectionRatio; }, { threshold: [0, .15, .29, .45, .61, .9] });
    eye.observe(heap);
    return () => { timers.forEach(clearTimeout); eye.disconnect(); };
  });
</script>

{#if woken}
  <button type="button" class="heap-mascot" class:gone={mind.heap !== "on"} aria-label="Pet Hoard's mascot" bind:this={spot} onclick={pet}>
    <Mascot doing={doing()} />
    {#if mind.heap === "on"}<Bubble words={mind.words} />{/if}
  </button>
{/if}
