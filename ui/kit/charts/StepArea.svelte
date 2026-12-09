<script>
  // A total over time, as a step line over its area (ui/kit/README.md): a total holds until the next point. It's
  // drawn in SVG in the theme's colours, as wide as its box. The left axis has round sizes, in the binary units the
  // sizes are written in. The bottom axis has the starts of days or months. Under the pointer, a line and a dot mark
  // the point, and a tooltip gives its date and value. The drawing is aria-hidden: put every value in a table
  // beside it.
  // points: [{ date, value }], oldest first (none draws nothing), at the starts of days (by 'day') or months (by 'month');
  // format: how a value is written; when: how a date is written.
  let { points, format = String, when = date => date.toLocaleDateString(), by = 'day', height = 180,
        class: className = '', ...rest } = $props();
  const PAD = { top: 10, right: 16, bottom: 26, left: 68 };
  const STEPS = [1, 2, 2.5, 5, 10];
  let width = $state(0);
  let at = $state(-1);   // the point under the pointer (-1: none)

  // Round values for the left axis, from 0 to past the biggest: about four steps of 1, 2, 2.5 or 5 times a power of
  // ten, in the biggest's unit (bytes, KB, MB or GB, each 1024 of the one before).
  function yTicks(most) {
    if (!(most > 0)) return [0, 1];
    const unit = 1024 ** Math.max(0, Math.min(3, Math.floor(Math.log(most) / Math.log(1024))));
    const rough = most / unit / 4, power = 10 ** Math.floor(Math.log10(rough));
    const step = Math.max(1, STEPS.find(s => s * power >= rough) * power * unit);
    return Array.from({ length: Math.ceil(most / step) + 1 }, (_, i) => i * step);
  }
  // The starts of days or months from the first point to the last, evenly picked to at most `most` of them.
  function xTicks(first, last, most) {
    const all = [];
    const next = d => (by === 'month' ? new Date(d.getFullYear(), d.getMonth() + 1, 1)
      : new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1));
    for (let d = first; d <= last && all.length < 4000; d = next(d)) all.push(d);
    const every = Math.ceil(all.length / most);
    return all.filter((_, i) => i % every === 0);
  }
  // A coordinate to a tenth of a pixel (the paths stay short).
  const tenth = n => Math.round(n * 10) / 10;
  // A 1px line's coordinate, on a pixel's middle (so it's sharp).
  const crisp = n => Math.round(n) + 0.5;

  const ys = $derived(yTicks(points.reduce((most, p) => Math.max(most, p.value), 0)));
  const top = $derived(ys[ys.length - 1]);
  const inner = $derived({ w: Math.max(1, width - PAD.left - PAD.right),
                           h: Math.max(1, height - PAD.top - PAD.bottom) });
  const t0 = $derived(+points[0].date);
  const span = $derived(Math.max(1, +points[points.length - 1].date - t0));
  // Where a time and a value are drawn.
  const x = t => tenth(PAD.left + ((t - t0) / span) * inner.w);
  const y = v => tenth(PAD.top + (1 - v / top) * inner.h);
  const px = $derived(points.map(p => x(+p.date)));
  const py = $derived(points.map(p => y(p.value)));
  const line = $derived(points.map((_, i) => (i ? `H${px[i]}V${py[i]}` : `M${px[0]},${py[0]}`)).join(''));
  const area = $derived(`${line}V${y(0)}H${px[0]}Z`);
  // (about 80px for each date, so they never run into each other)
  const dates = $derived(xTicks(points[0].date, points[points.length - 1].date,
                                Math.max(2, Math.min(5, Math.floor(inner.w / 80)))));
  const shown = $derived(at >= 0 && at < points.length ? at : -1);

  // The point under the pointer: the last one at or before it (its total holds until the next).
  function point(event) {
    const across = event.clientX - event.currentTarget.getBoundingClientRect().left;
    let i = 0;
    while (i + 1 < px.length && px[i + 1] <= across) i++;
    at = i;
  }
  // How a date on the bottom axis lines up: from its start near the left edge, to its end near the right.
  const anchor = left => (left < PAD.left + 24 ? 'start' : left > width - PAD.right - 24 ? 'end' : 'middle');
</script>

<div data-slot="step-area" class={'hk-step ' + className} style:height="{height}px" bind:clientWidth={width}
     onpointermove={point} onpointerleave={() => (at = -1)} aria-hidden="true" {...rest}>
  {#if points.length && width > PAD.left + PAD.right}
    <svg {width} {height} viewBox="0 0 {width} {height}">
      {#each ys as v (v)}
        <line class="hk-step-grid" x1={PAD.left} x2={width - PAD.right} y1={crisp(y(v))} y2={crisp(y(v))} />
        <text class="hk-step-tick" x={PAD.left - 8} y={y(v)} dy="0.32em" text-anchor="end">{v ? format(v) : '0'}</text>
      {/each}
      {#each dates as d (+d)}
        <text class="hk-step-tick" x={x(+d)} y={height - 8} text-anchor={anchor(x(+d))}>{when(d)}</text>
      {/each}
      <path class="hk-step-fill" d={area} />
      <path class="hk-step-line" d={line} />
      {#if shown >= 0}
        <line class="hk-step-cross" x1={crisp(px[shown])} x2={crisp(px[shown])} y1={PAD.top} y2={height - PAD.bottom} />
        <circle class="hk-step-dot" cx={px[shown]} cy={py[shown]} r="4" />
      {/if}
    </svg>
    {#if shown >= 0}
      <div class="hk-step-tip" style:left={px[shown] < width / 2 ? `${px[shown] + 12}px` : undefined}
           style:right={px[shown] < width / 2 ? undefined : `${width - px[shown] + 12}px`}>
        <span>{when(points[shown].date)}</span><b>{format(points[shown].value)}</b>
      </div>
    {/if}
  {/if}
</div>

<style>
  .hk-step { position: relative; width: 100%; touch-action: pan-y; }
  .hk-step svg { display: block; overflow: visible; }
  .hk-step-grid { stroke: var(--seam); stroke-width: 1; }
  .hk-step-tick { fill: var(--dust); font-size: 12px; font-weight: 500; font-variant-numeric: tabular-nums; }
  .hk-step-fill { fill: var(--gold); fill-opacity: 0.12; stroke: none; }
  .hk-step-line { fill: none; stroke: var(--gold); stroke-width: 2; stroke-linejoin: round; }
  .hk-step-cross { stroke: var(--dust); stroke-width: 1; stroke-dasharray: 3 3; }
  .hk-step-dot { fill: var(--gold); stroke: var(--ledge); stroke-width: 2; }
  .hk-step-tip { position: absolute; top: 4px; display: grid; gap: 1px; padding: 6px 9px; border-radius: 8px;
    pointer-events: none; white-space: nowrap; font-size: 12px; color: var(--bone); background: var(--stone);
    box-shadow: inset 0 0 0 1px var(--seam), 0 4px 12px rgb(0 0 0 / 0.18); }
  .hk-step-tip span { color: var(--dust); }
  .hk-step-tip b { font-variant-numeric: tabular-nums; }
  @media (forced-colors: active) {
    .hk-step-line, .hk-step-dot { forced-color-adjust: none; stroke: Highlight; }
    .hk-step-fill { forced-color-adjust: none; fill: Highlight; }
    .hk-step-tip { outline: 1px solid CanvasText; }
  }
</style>
