<script>
  // The status line: what's searched and filtered, each a pill to clear it (its data-clear and data-v), and Clear all
  // when there's more than one. Its kind's name (Search, Store, Creator...) is the page's word, translated with the page.
  let { m } = $props();
</script>

{#each m as p, i (i)}<button class="pill" data-clear={p.k} data-v={p.v} aria-label="Remove {p.label.toLowerCase()} filter {p.text}"
  ><b>{p.label}</b> {p.text}<span aria-hidden="true">×</span></button>{/each}{#if m.length > 1}<button class="linkish" data-clear="all">Clear all</button>{/if}
