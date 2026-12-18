<script>
  // A dropdown's choices (HoardUI.fields): Files to leave out's What to leave out and From which store.
  let { options = [] } = $props();
</script>

{#each options as o, i (i)}<option value={o.value}>{o.label}</option>{/each}
