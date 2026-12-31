<script>
  // The few words the mascot says, over its head: only for fun, so screen readers aren't told them (what matters is said by
  // the page itself).
  let { words } = $props();
</script>

{#if words}<span class="mascot-says" aria-hidden="true">{words}</span>{/if}
