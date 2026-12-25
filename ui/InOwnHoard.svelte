<script>
  // A little surprise: Hoard's own page on a store, in someone's hoard (products.js's itsHoard says so). The mascot says
  // hello in its details, and there's a smaller one in its box, and a smaller one in that, each let out by a click. Its
  // own drawing (hoard/web/mascot.js), still with Reduce motion as it is in the bar; a screen reader is told its words.
  let { tr = s => s } = $props();
  const SAID = ["Oh! That's me. I'm in my own hoard.", "There's a smaller me in my box.", "And a smaller one in that one's.",
                "It's hoards all the way down.", "That's the last one. It's very small and very proud."];
  const OPEN = ['Look in my box', 'Look in that one too', 'And that one?', 'One more', 'Everyone back in'];
  let out = $state(1);
  const markup = $derived(typeof window !== 'undefined' && typeof window.mascotMarkup === 'function' ? window.mascotMarkup('idle') : '');
  // One of them: the smallest is delighted once they're all out, and a light theme has the logo's yellow, as in the bar
  const dress = n => node => {
    const svg = node.querySelector('.hm');
    if (svg && out === SAID.length && n === out) { svg.dataset.pose = 'success'; svg.dataset.face = 'stars'; }
    if (typeof window.mascotScheme === 'function') window.mascotScheme(node);
  };
</script>

{#if markup}<div class="itself"><span class="itself-row" aria-hidden="true">{#each { length: out } as _, n (n)}<span class="itself-one" style:--n={n} {@attach dress(n + 1)}>{@html markup}</span>{/each}</span><p aria-live="polite">{tr(SAID[out - 1])}</p><button class="ghost sm" type="button" onclick={() => { out = out % SAID.length + 1; }}>{tr(OPEN[out - 1])}</button></div>{/if}
