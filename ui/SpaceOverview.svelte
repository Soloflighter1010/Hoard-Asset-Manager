<script>
  // Disk space at a glance (issue #447), above its tiles: what takes the room, by file type, store or creator (one
  // chart, chosen with Hoard's tabs: ui/kit/tabs, on Bits UI); how full each drive is and Hoard's share of it; what
  // could be freed, each with a button that shows those downloads below; and how the room grew. The charts are
  // LayerChart's (issue #465), drawn in the theme's colours (--gold for the marks, --bone and --dust for text, the
  // panels' --ledge and --stone; ui/kit/README.md), and every value is also in a table under its chart. The page
  // (downloads.js) gives the downloads, as the tiles count them, and the words; ui/spacefigures.js adds them up.
  import { untrack } from 'svelte';
  import { BarChart, AreaChart } from 'layerchart';
  import { curveStepAfter } from 'd3-shape';
  import * as Tabs from './kit/tabs/index.js';
  import { ranked, drives, growth } from './spacefigures.js';
  let { model: first } = $props();
  // (as given, not made deeply reactive: thousands of downloads aren't watched one by one)
  let model = $state.raw(untrack(() => first));
  let downloads = $state.raw(untrack(() => first.downloads));
  let by = $state('kind');

  // The overview as it is now (the page gives it again as it draws; its downloads are new only when they changed,
  // and only then are the charts worked out and drawn again).
  export function set(next) {
    model = next;
    if (next.downloads !== downloads) downloads = next.downloads;
  }

  const lists = $derived(ranked(downloads, untrack(() => model.kinds)));
  const disks = $derived(drives(model.drives, model.libraries, downloads));
  const grew = $derived(growth(downloads, untrack(() => model.now)));
  const size = $derived(model.size);
  const lang = typeof document === 'object' ? document.documentElement.lang || undefined : undefined;
  const TABS = [['kind', tr('File type')], ['store', tr('Store')], ['creator', tr('Creator')]];
  // A share of a drive, as a percentage of its width (a sliver still shows).
  const pct = (part, whole) => (whole > 0 && part > 0 ? Math.max(0.6, (part / whole) * 100) : 0);
  // A name on a chart's axis, cut short with … (the whole name is in its tooltip and the table).
  const short = name => (String(name).length > 22 ? String(name).slice(0, 21) + '…' : String(name));
  // A date on the growth chart's axis: a month and year, or a day and month.
  const when = date => date.toLocaleDateString(lang, grew.monthly ? { month: 'short', year: 'numeric' } : { month: 'short', day: 'numeric' });
</script>

<section class="so" aria-labelledby="soHead">
  <header class="so-head">
    <h3 id="soHead">{tr('At a glance')}</h3>
    <button type="button" class="linkish" aria-expanded={!!model.open} aria-controls={model.open ? 'soBody' : undefined} data-so-open
            onclick={() => model.onOpen(!model.open)}>{model.open ? tr('Hide') : tr('Show')}</button>
  </header>
  {#if model.open}
    <div class="so-grid" id="soBody">
      <article class="so-card so-what" aria-labelledby="soWhat">
        <h4 id="soWhat">{tr('What takes the room')}</h4>
        <Tabs.Root bind:value={by}>
          <Tabs.List aria-label={tr('What takes the room, by')}>
            {#each TABS as [key, label] (key)}<Tabs.Trigger value={key} data-so-by={key}>{label}</Tabs.Trigger>{/each}
          </Tabs.List>
          {#each TABS as [key] (key)}
            {@const list = lists[key]}
            <Tabs.Content value={key}>
              <!-- (Bits UI keeps every panel, hidden: only the one shown draws its chart) -->
              {#if by !== key}{''}{:else if list.rows.length}
                <div class="so-chart" style:height="{list.rows.length * 30 + 8}px" data-so-chart={key} aria-hidden="true">
                  <BarChart data={list.rows} x="bytes" y="name" orientation="horizontal" axis="y" grid={false} rule={false}
                            bandPadding={0.36} padding={{ left: 160, right: 72 }} labels={{ placement: 'outside', format: size }}
                            props={{ yAxis: { format: short, tickLength: 0, rule: false, tickLabelProps: { dx: -8 } },
                                     bars: { strokeWidth: 0 }, tooltip: { item: { label: tr('Size'), format: size } } }} />
                </div>
                {#if list.more.count}
                  <p class="so-note">{tr(list.more.count === 1 ? 'And 1 more: {1}' : 'And {0} more: {1}', list.more.count.toLocaleString(), size(list.more.bytes))}</p>
                {/if}
                <details class="so-table">
                  <summary>{tr('The figures')}</summary>
                  <table>
                    <thead><tr><th scope="col">{TABS.find(t => t[0] === key)[1]}</th><th scope="col">{tr('Downloads')}</th><th scope="col">{tr('Size')}</th></tr></thead>
                    <tbody>
                      {#each list.rows as row (row.key)}<tr><th scope="row" translate={key === 'kind' ? undefined : 'no'}>{row.name}</th><td>{row.count.toLocaleString()}</td><td>{size(row.bytes)}</td></tr>{/each}
                      {#if list.more.count}<tr><th scope="row">{tr(list.more.count === 1 ? '1 more' : '{0} more', list.more.count.toLocaleString())}</th><td></td><td>{size(list.more.bytes)}</td></tr>{/if}
                    </tbody>
                  </table>
                </details>
              {:else}
                <p class="so-note">{tr('Nothing is downloaded yet.')}</p>
              {/if}
            </Tabs.Content>
          {/each}
        </Tabs.Root>
      </article>

      <article class="so-card" aria-labelledby="soDrives">
        <h4 id="soDrives">{tr('Drives')}</h4>
        {#if model.drivesFailed}
          <p class="so-note">{tr("Couldn't look at the drives just now.")}</p>
        {:else if model.drives == null}
          <p class="so-note">{tr('Looking at the drives…')}</p>
        {:else}
          <ul class="so-drives">
            {#each disks.shown as d (d.key)}
              <li data-so-drive>
                <span class="so-dname" translate="no">{d.names.join(', ')}</span>
                <span class="so-meter" role="img" aria-label={tr("Hoard's downloads {0}, everything else {1}, free {2}, of {3}", size(d.hoard), size(d.other), size(d.free), size(d.total))}>
                  <i class="so-hoard" style:width="{pct(d.hoard, d.total)}%"></i><i class="so-other" style:width="{pct(d.other, d.total)}%"></i>
                </span>
                <span class="so-dfig">{tr('{0} free of {1}', size(d.free), size(d.total))} · {tr("Hoard's downloads: {0}", size(d.hoard))}</span>
              </li>
            {/each}
            {#each disks.away as d, i (i)}
              <li class="so-away"><span class="so-dname" translate="no">{d.names.join(', ')}</span>
                <span class="so-dfig">{tr("Its drive isn't connected.")}</span></li>
            {/each}
          </ul>
          {#if disks.shown.length}
            <p class="so-key" aria-hidden="true"><span><i class="so-hoard"></i>{tr("Hoard's downloads")}</span>
              <span><i class="so-other"></i>{tr('Everything else')}</span><span><i class="so-free"></i>{tr('Free')}</span></p>
          {/if}
        {/if}
      </article>

      <article class="so-card" aria-labelledby="soFree">
        <h4 id="soFree">{tr('What could be freed')}</h4>
        <ul class="so-freed">
          {#each model.freeable as f (f.key)}
            <li data-so-free={f.key}>
              <span class="so-fl">{f.label}<small>{f.detail}</small></span>
              <b class="so-fv">{f.bytes == null ? '…' : size(f.bytes)}</b>
              <button type="button" class="ghost sm" aria-pressed={!!f.pressed} disabled={!f.count}
                      onclick={() => model.onFree(f.key)}>{f.pressed ? tr('Show everything') : tr('Show them')}</button>
            </li>
          {/each}
        </ul>
      </article>

      <article class="so-card so-wide" aria-labelledby="soGrew">
        <h4 id="soGrew">{tr('How it grew')}</h4>
        {#if grew.points.length > 1}
          <div class="so-chart so-area" data-so-chart="growth" aria-hidden="true">
            <AreaChart data={grew.points} x="date" y="bytes" padding={{ left: 68, bottom: 24, top: 8, right: 36 }}
                       props={{ yAxis: { format: v => (v ? size(v) : '0'), ticks: 4, tickLength: 0, tickLabelProps: { dx: -6 } },
                                xAxis: { format: when, ticks: 5 },
                                area: { fillOpacity: 0.12, curve: curveStepAfter, line: { strokeWidth: 2 } },
                                tooltip: { header: { format: when }, item: { label: tr('Downloads take'), format: size } } }} />
          </div>
          <details class="so-table">
            <summary>{tr('The figures')}</summary>
            <table>
              <thead><tr><th scope="col">{tr('By')}</th><th scope="col">{tr('Downloads take')}</th></tr></thead>
              <tbody>{#each grew.points as p (+p.date)}<tr><th scope="row">{when(p.date)}</th><td>{size(p.bytes)}</td></tr>{/each}</tbody>
            </table>
          </details>
        {:else}
          <p class="so-note">{tr("Once Hoard has seen downloads arrive on more than one day, this shows how the room they take grew.")}</p>
        {/if}
        <p class="so-note">{tr("From when Hoard first saw each download that's here now: what you deleted isn't counted.")}
          {#if grew.undated.count}{' '}{tr(grew.undated.count === 1 ? "1 download ({1}) is from before Hoard noted the date, and isn't in the chart." : "{0} downloads ({1}) are from before Hoard noted the date, and aren't in the chart.", grew.undated.count.toLocaleString(), size(grew.undated.bytes))}{/if}</p>
      </article>
    </div>
  {/if}
</section>

<style>
  /* LayerChart's colours, from the theme's (ui/kit/README.md): the marks in the accent, the axes' and labels' text in
     the page's text colour, the tooltip on a panel. */
  .so, :global(.lc-tooltip-root) {
    --color-primary: var(--gold);
    --color-surface-100: var(--ledge);
    --color-surface-200: var(--stone);
    --color-surface-300: var(--seam);
    --color-surface-content: var(--bone);
  }
  .so { margin: 0 0 16px; }
  .so-head { display: flex; align-items: baseline; gap: 12px; margin: 0 0 10px; }
  .so-head h3 { margin: 0; font: 700 15px var(--body); }
  .so-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 12px; }
  .so-card { min-width: 0; padding: 14px 16px; border-radius: 12px; background: var(--ledge); box-shadow: inset 0 0 0 1px var(--seam); }
  .so-wide { grid-column: 1 / -1; }
  .so-card h4 { margin: 0 0 10px; font: 700 13.5px var(--body); color: var(--bone); }
  .so-chart { position: relative; width: 100%; font-size: 12px; }
  .so-chart :global(.lc-axis-tick-label), .so-chart :global(.lc-label) { font-size: 12px; font-weight: 500; fill: var(--bone);
    stroke: none; }
  .so-chart :global(.lc-axis-tick-label) { fill: var(--dust); }
  .so-area { height: 180px; }
  .so-note { margin: 8px 0 0; font-size: 12.5px; color: var(--dust); }
  .so-table { margin-top: 8px; font-size: 12.5px; }
  .so-table summary { cursor: pointer; color: var(--dust); width: fit-content; }
  .so-table summary:hover { color: var(--gold-text); }
  .so-table table { margin-top: 6px; border-collapse: collapse; width: 100%; }
  .so-table :is(th, td) { padding: 3px 8px 3px 0; text-align: left; font-weight: 500; border-bottom: 1px solid var(--seam); }
  .so-table td { font-variant-numeric: tabular-nums; text-align: right; }
  .so-table thead th { color: var(--dust); }
  .so-table thead th + th { text-align: right; }
  .so-drives, .so-freed { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 12px; }
  .so-drives li { display: grid; gap: 5px; }
  .so-dname { font-weight: 700; font-size: 13px; overflow-wrap: anywhere; }
  .so-meter { display: flex; gap: 2px; height: 10px; border-radius: 5px; background: var(--stone); overflow: hidden; }
  .so-meter i { display: block; min-width: 0; }
  .so-hoard { background: var(--gold); }
  .so-other { background: var(--dust); }
  .so-free { background: var(--stone); box-shadow: inset 0 0 0 1px var(--seam); }
  .so-dfig { font-size: 12.5px; color: var(--dust); font-variant-numeric: tabular-nums; }
  .so-away .so-dname { color: var(--dust); }
  .so-key { display: flex; flex-wrap: wrap; gap: 4px 14px; margin: 12px 0 0; font-size: 12px; color: var(--dust); }
  .so-key span { display: inline-flex; align-items: center; gap: 6px; }
  .so-key i { display: inline-block; width: 12px; height: 8px; border-radius: 3px; }
  .so-freed li { display: grid; grid-template-columns: 1fr auto auto; align-items: center; gap: 4px 12px; }
  .so-fl { font-size: 13px; font-weight: 600; min-width: 0; }
  .so-fl small { display: block; font-weight: 500; font-size: 12px; color: var(--dust); }
  .so-fv { font-size: 13px; font-variant-numeric: tabular-nums; }
  @media (forced-colors: active) {
    .so-hoard { background: Highlight; }
    .so-other { background: GrayText; }
    .so-meter { outline: 1px solid CanvasText; }
  }
</style>
