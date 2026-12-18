<script>
  // Settings' Store colours, My own (HoardUI.fields): a colour picker for each store, starting from the colour it shows
  // now. shared.js makes the rows (fillColours) and saves them all as one changes (settingsPart: data-colour).
  let { rows = [] } = $props();
</script>

{#each rows as r, i (i)}
  <label class="check"><input type="color" data-colour={r.c} value={r.value}>{' '}{r.name}</label>
{/each}
