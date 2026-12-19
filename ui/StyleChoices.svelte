<script>
  // The styles to choose from (issue #159), each a radio button with a small picture of its tiles (HoardUI.fields):
  // Settings' Appearance and the setup assistant's look step. shared.js names the styles (STYLES) and saves the choice.
  let { name, now = 'standard', styles = [], tr = s => s } = $props();
  const STORES = ['booth', 'gumroad', 'jinxxy', 'payhip', 'itch', 'local'];
  // a style's picture: its tiles, each in a store's colour (Workbench: rows, a store's colour on every third)
  const tiles = id => Array.from({ length: { standard: 4, treasure: 3, workbench: 12 }[id] || 0 }, (_, i) =>
    id === 'workbench' ? (i % 3 ? '' : STORES[(i / 3) % STORES.length]) : STORES[i % STORES.length]);
</script>

{#each styles as s, i (i)}<label class="style-choice"><input type="radio" {name} value={s.id} checked={s.id === (now || 'standard')}><span class="style-pic {s.id}" aria-hidden="true">{#each tiles(s.id) as c, j (j)}<i class={c}></i>{/each}</span><span><b>{tr(s.label)}</b><small>{tr(s.about)}</small></span></label>{/each}
