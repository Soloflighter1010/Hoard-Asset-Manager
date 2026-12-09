<script>
  // Ranked bars (ui/kit/README.md): one row each, biggest first, the name before the bar and the value at its end,
  // in the theme's colours. It's HTML, not a drawing: the names and values are text, so they're read out, found
  // with the page's search and translated (or not, with translate="no"); only the bars' lengths are drawn.
  // rows: [{ key, name, value, color }], color (any CSS colour, such as a theme's var(--kind-model)) only when each
  // row is a thing of its own colour, else every bar is the accent; format: how a value is written; label: what the
  // list is (its aria-label).
  let { rows, format = String, label = undefined, class: className = '', ...rest } = $props();
  const top = $derived(rows.reduce((most, row) => Math.max(most, row.value), 0));
</script>

<ul data-slot="bar-list" class={'hk-bars ' + className} aria-label={label} {...rest}>
  {#each rows as row (row.key)}
    <li class="hk-bar-row" data-bar={row.key}>
      <span class="hk-bar-name" title={row.name}>{row.name}</span>
      <span class="hk-bar-track">
        <i class="hk-bar" style:--f={top > 0 ? Math.max(0, row.value) / top : 0} style:--c={row.color}></i>
        <span class="hk-bar-value">{format(row.value)}</span>
      </span>
    </li>
  {/each}
</ul>

<style>
  /* The names take up to a third of the width, and every bar starts at the same line. A bar is its value's share
     of the biggest one's length, which leaves room for the biggest one's value after it. */
  .hk-bars { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 2px;
    font-size: 12px; font-weight: 500; }
  .hk-bar-row { display: grid; grid-template-columns: clamp(5em, 32%, 13em) minmax(0, 1fr); align-items: center;
    gap: 8px; min-height: 26px; padding: 0 4px; border-radius: 6px; }
  .hk-bar-row:hover { background: var(--stone); }
  .hk-bar-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; text-align: right;
    color: var(--dust); }
  .hk-bar-track { display: flex; align-items: center; gap: 6px; min-width: 0; }
  .hk-bar { flex: none; display: block; height: 18px; min-width: 2px; width: calc((100% - 6.5em) * var(--f));
    border-radius: 0 4px 4px 0; background: var(--c, var(--gold)); }
  .hk-bar-value { flex: none; white-space: nowrap; color: var(--bone); font-variant-numeric: tabular-nums; }
  @media (forced-colors: active) {
    .hk-bar { forced-color-adjust: none; background: Highlight; }
  }
</style>
