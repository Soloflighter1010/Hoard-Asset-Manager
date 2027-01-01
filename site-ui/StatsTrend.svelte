<script>
  // Every day's Hoards or assets (Hoard in numbers): one line over an area, with a crosshair and the day's number under
  // the pointer. days: [{day, hoards, assets}]; what: "hoards" or "assets".
  import { ticks, dayLabels, dayName, num, short } from "./stats-core.js";
  import { tr } from "./say.js";
  import StatsTip from "./StatsTip.svelte";
  let { days, what } = $props();
  const H = 280, L = 56, R = 16, T = 16, B = 34;
  let width = $state(0), at = $state(-1), svg = $state();
  const W = $derived(Math.max(320, width)), vals = $derived(days.map(d => d[what])), last = $derived(vals.length - 1);
  const axis = $derived(ticks(Math.max(0, ...vals))), top = $derived(axis[axis.length - 1]);
  // Where a day's point goes across the chart.
  const x = i => L + (days.length === 1 ? (W - L - R) / 2 : i * (W - L - R) / (days.length - 1));
  // Where a count goes up the chart.
  const y = v => T + (H - T - B) * (1 - v / top);
  const line = $derived(vals.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" "));
  // (the day under the pointer: none once the days shown have changed to fewer)
  const on = $derived(at >= 0 && at <= last ? at : -1);
  const scale = $derived(width ? width / W : 1);
  const tip = $derived(on < 0 ? null : { x: x(on) * scale, y: y(vals[on]) * scale, title: dayName(days[on].day), value: tr(what === "hoards" ? "About {0} hoards" : "About {0} assets", num(vals[on])) });
  // The day nearest the pointer.
  function point(e) {
    const r = svg.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width;
    at = Math.max(0, Math.min(last, Math.round((px - L) / ((W - L - R) / Math.max(1, last)))));
  }
</script>

<div class="chart" id="trendChart" bind:clientWidth={width}>
  {#if !days.length}
    <p class="chart-empty">No days counted yet.</p>
  {:else if width}
    <svg bind:this={svg} viewBox="0 0 {W} {H}" width={W} height={H} role="img" aria-label={tr(what === "hoards" ? "Hoards counted each day, {0} to {1}" : "Assets counted each day, {0} to {1}", dayName(days[0].day), dayName(days[last].day))}>
      {#each axis as t (t)}<line class="grid" x1={L} x2={W - R} y1={y(t)} y2={y(t)} /><text class="axis" x={L - 8} y={y(t) + 4} text-anchor="end">{short(t)}</text>{/each}
      {#each dayLabels(days, W - L - R, x) as l (l.i)}<text class="axis" x={x(l.i)} y={H - 10} text-anchor={l.i === 0 ? "start" : "middle"}>{l.text}</text>{/each}
      <path class="area" d="{line} L{x(last)} {y(0)} L{x(0)} {y(0)} Z" /><path class="line" d={line} />
      <circle class="dot" cx={x(last)} cy={y(vals[last])} r="5" />
      {#if on >= 0}<line class="cross" x1={x(on)} x2={x(on)} y1={T} y2={y(0)} /><circle class="dot" cx={x(on)} cy={y(vals[on])} r="5" />{/if}
      <rect class="hit" x={L} y={T} width={W - L - R} height={H - T - B} role="presentation" onpointermove={point} onpointerleave={() => (at = -1)} />
    </svg>
    <StatsTip {tip} {width} />
  {/if}
</div>
<details class="chart-table"><summary>Show as a table</summary><div id="trendTable"><table class="data-table">
  <thead><tr><th scope="col">Day</th><th scope="col">Hoards</th><th scope="col">Assets</th></tr></thead>
  <tbody>{#each days.slice().reverse() as d (d.day)}<tr><td>{dayName(d.day)}</td><td>{num(d.hoards)}</td><td>{num(d.assets)}</td></tr>{/each}</tbody>
</table></div></details>
