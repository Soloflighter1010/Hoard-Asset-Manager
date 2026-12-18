<script>
  // Settings' Stores (HoardUI.fields): each store turned on or off, and each one's own choices under it (gifts and free
  // downloads on Booth, archived purchases on Gumroad, game builds on itch.io). shared.js makes the rows
  // (fillSettings) and saves a box as it changes (settingsPart: data-set-store, data-opt).
  let { rows = [] } = $props();
</script>

{#each rows as r, i (i)}
  <label class="check" class:sub={r.sub}><input type="checkbox" data-set-store={r.store} data-opt={r.opt} checked={r.on}>{' '}{r.label}</label>
{/each}
