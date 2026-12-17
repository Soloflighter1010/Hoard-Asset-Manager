<script>
  // A filter's chips (the Library's Downloaded or not and New, Downloads' file types): each a button with its data
  // attribute (data-disk, data-fresh, data-type...), pressed while it's chosen, and how many it has.
  let { m } = $props();
</script>

{#each m as c, i (i)}<button class="chip" {...c.data} aria-pressed={String(c.on)}>{c.label}<span class="n">{c.n}</span></button>{/each}
