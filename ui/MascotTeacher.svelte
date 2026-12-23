<script>
  // The mascot as a teacher (issue #634, from 6.0 beta 3's notes): beside the tour's card (ui/TourCard.svelte) and the
  // setup assistant's steps (ui/SetupStep.svelte), in a pose for what each is about: one of the poses it has in the
  // bar (hoard/web/mascot.js's mascotMarkup, its own drawing, in the theme's colours). A picture only, hidden from
  // screen readers; still with Reduce motion, as in the bar (mascot.css); none where the page has no mascot (the
  // website's demo).
  let { pose = 'idle' } = $props();
  const markup = $derived(typeof window !== 'undefined' && typeof window.mascotMarkup === 'function'
    ? window.mascotMarkup(pose) : '');
  let box = $state(null);
  // (a light theme's yellow, as in the bar: mascotScheme)
  $effect(() => { if (box && markup && typeof window.mascotScheme === 'function') window.mascotScheme(box); });
</script>

{#if markup}<span class="hm-teacher" aria-hidden="true" bind:this={box}>{@html markup}</span>{/if}
