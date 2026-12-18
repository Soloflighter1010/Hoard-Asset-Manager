<script>
  // Settings' Local sync folder (issue #388; HoardUI.fields): what in it wasn't added to Local, and why. shared.js
  // makes the list (showSyncFolder); nothing is shown when everything was added.
  let { items = [], tr = s => s } = $props();
</script>

{#if items.length}
  <p class="hint">{tr("Not added:")}</p>
  <ul class="sync-skipped">
    {#each items as x, i (i)}<li><b translate="no">{x.name}</b>{' '}<span class="muted">{x.why}</span></li>{/each}
  </ul>
{/if}
