<script>
  // The filters' creators, each with how many it has, pressed while it's the one chosen (its data-creator).
  let { m } = $props();
</script>

{#each m as c, i (i)}<li><button data-creator={c.name} aria-pressed={String(c.on)}><span>{c.name}</span><span class="n">{c.n}</span></button></li>{/each}
