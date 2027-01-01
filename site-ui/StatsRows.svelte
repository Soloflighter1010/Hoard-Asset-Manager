<script>
  // Bars across, one row a thing, its name on the left and its number at the bar's end (Hoard in numbers). rows: [[name,
  // count]]; unit: what's counted; total: what a row's share is of (none for no shares).
  import { num, pct } from "./stats-core.js";
  import { tr } from "./say.js";
  import StatsTip from "./StatsTip.svelte";
  let { id, rows, unit, total = 0 } = $props();
  let width = $state(0), box, tip = $state(null);
  const max = $derived(Math.max(1, ...rows.map(r => r[1])));
  // A row pointed at: its number over its bar's end.
  function point(e, [name, value]) {
    const r = box.getBoundingClientRect(), b = e.currentTarget.querySelector(".row-bar").getBoundingClientRect();
    tip = { x: b.right - r.left, y: b.top - r.top, title: name, value: tr(`About {0} ${unit}`, num(value)) + (total ? ` (${pct(value / total)})` : "") };
  }
</script>

<div class="chart" {id} bind:this={box} bind:clientWidth={width}>
  {#if !rows.some(r => r[1] > 0)}
    <p class="chart-empty">Nothing counted yet.</p>
  {:else}
    <ol class="rows">
      {#each rows as r (r[0])}
        <li class="row" class:other={r[0] === "Other"} onpointerenter={e => point(e, r)} onpointerleave={() => (tip = null)}><span class="row-name">{r[0]}</span><span
          class="row-track"><span class="row-bar" style="width:{Math.max(1.5, r[1] / max * 100)}%"></span></span><span
          class="row-value">{num(r[1])}{total ? ` · ${pct(r[1] / total)}` : ""}</span></li>
      {/each}
    </ol>
    <StatsTip {tip} {width} />
  {/if}
</div>
