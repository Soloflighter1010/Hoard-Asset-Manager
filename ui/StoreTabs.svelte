<script>
  // The Library's store tabs: Everything, each store the view has products from (or is set up), and Sets and
  // Wishlists, each with how many it has. library.js chooses one by its data-store, and marks the one chosen.
  let { m, tr } = $props();
</script>

<button role="radio" data-store="" aria-checked={String(m.all.on)}>Everything<span class="n">{m.all.n}</span></button
>{#each m.stores as s, i (i)}<button role="radio" class={s.store} data-store={s.store} aria-checked={String(s.on)}
  ><span class="dot {s.store}"></span>{s.label}<span class="n">{s.n}</span></button>{/each}<button role="radio" class="sets"
  data-store="Sets" data-feature="sets" aria-checked={String(m.sets.on)}><span class="dot sets" aria-hidden="true"></span>{tr("Sets and Wishlists")}<span
  class="n">{m.sets.n}</span></button>
