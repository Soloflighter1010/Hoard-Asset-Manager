<script>
  // A chart's tooltip: what's under the pointer, at x and y in the chart, kept inside it (Hoard in numbers).
  let { tip = null, width = 0 } = $props();
  let w = $state(0), h = $state(0);
</script>

{#if tip}<div class="chart-tip" role="status" bind:offsetWidth={w} bind:offsetHeight={h}
  style="left:{Math.max(0, Math.min(width - w, tip.x - w / 2))}px;top:{Math.max(0, tip.y - h - 12)}px"><span class="tip-title">{tip.title}</span><strong>{tip.value}</strong></div>{/if}
