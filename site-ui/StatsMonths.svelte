<script>
  // Bars up, one a month, the oldest on the left and Other last (Hoard in numbers). rows: [[month, count]].
  import { ticks, monthName, MONTHS, num, short } from "./stats-core.js";
  import { tr } from "./say.js";
  import StatsTip from "./StatsTip.svelte";
  let { id, rows } = $props();
  const H = 220, L = 40, R = 8, T = 12, B = 34;
  let width = $state(0), on = $state(-1);
  const W = $derived(Math.max(280, width)), axis = $derived(ticks(Math.max(0, ...rows.map(r => r[1])))), top = $derived(axis[axis.length - 1]);
  const band = $derived((W - L - R) / Math.max(1, rows.length)), bw = $derived(Math.max(6, Math.min(40, band - 6)));
  const every = $derived(Math.max(1, Math.ceil(rows.length / Math.floor((W - L - R) / 46))));
  // Where a month's bar is across the chart.
  const cx = i => L + band * i + band / 2;
  // Where a count goes up the chart.
  const y = v => T + (H - T - B) * (1 - v / top);
  // A month's bar: rounded at the top, square on the baseline.
  function bar(i, v) {
    const c = cx(i), r = Math.min(4, bw / 2, y(0) - y(v)), l = c - bw / 2, e = c + bw / 2;
    return `M${l} ${y(0)} V${y(v) + r} Q${l} ${y(v)} ${l + r} ${y(v)} H${e - r} Q${e} ${y(v)} ${e} ${y(v) + r} V${y(0)} Z`;
  }
  // A month's label: its year too, for a January and the first.
  function label(m, i) {
    const [y4, mm] = m.split("-").map(Number);
    return m === "Other" ? tr(m) : mm === 1 || i === 0 ? `${MONTHS[mm - 1]} ’${String(y4).slice(2)}` : MONTHS[mm - 1];
  }
  const scale = $derived(width ? width / W : 1);
  const tip = $derived(on < 0 || on >= rows.length ? null : { x: cx(on) * scale, y: y(rows[on][1]) * scale,
    title: rows[on][0] === "Other" ? "Months with fewer than 3 Hoards" : monthName(rows[on][0]), value: tr("About {0} Hoards", num(rows[on][1])) });
</script>

<div class="chart" {id} bind:clientWidth={width}>
  {#if !rows.length}
    <p class="chart-empty">Nothing counted yet.</p>
  {:else if width}
    <svg viewBox="0 0 {W} {H}" width={W} height={H} role="img" aria-label={tr("Hoards by the month they were installed: {0}", rows.map(([m, v]) => `${m === "Other" ? tr(m) : monthName(m)} ${v}`).join(", "))}>
      {#each axis as t (t)}<line class="grid" x1={L} x2={W - R} y1={y(t)} y2={y(t)} /><text class="axis" x={L - 8} y={y(t) + 4} text-anchor="end">{short(t)}</text>{/each}
      {#each rows as [m, v], i (m)}
        <g class="col" class:other={m === "Other"} role="presentation" onpointerenter={() => (on = i)} onpointerleave={() => (on = -1)}><path class="bar" d={bar(i, v)} /><rect
          class="hit" x={L + band * i} y={T} width={band} height={H - T - B} /></g>
        <!-- (counted from the newest month, which always has its label) -->
        {#if (rows.length - 1 - i) % every === 0}<text class="axis" x={cx(i)} y={H - 10} text-anchor="middle">{label(m, i)}</text>{/if}
      {/each}
    </svg>
    <StatsTip {tip} {width} />
  {/if}
</div>
