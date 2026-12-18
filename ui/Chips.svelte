<script>
  // A filter's chips (the Library's Downloaded or not and New, Downloads' file types, the tags, what a product is):
  // each a button with its kind (cls: mine, sugg, ptype), its data attribute (data-disk, data-fresh, data-type,
  // data-tag, data-ptype...), pressed while it's chosen, and how many it has; or, when there are none, what the page
  // says instead ({none}).
  let { m } = $props();
</script>

{#each m as c, i (i)}{#if c.none != null}<span class="none">{c.none}</span>{:else}<button class={"chip" + (c.cls ? " " + c.cls : "")} {...c.data}
  aria-pressed={String(c.on)}>{c.label}<span class="n">{c.n}</span></button>{/if}{/each}
