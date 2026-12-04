# Hoard's Svelte kit

Issue #465 sets out how Hoard's Svelte parts use three libraries:

- **[Bits UI](https://bits-ui.com)** gives the accessible controls: keyboard use, roles and focus.
- **[shadcn-svelte](https://www.shadcn-svelte.com)** gives how those controls are put together: their parts and their
  names. Its components are copied into a project, not installed, and they're styled with Tailwind. Hoard has no
  Tailwind, so the kit keeps shadcn-svelte's parts and `data-slot` names and draws them in Hoard's own theme colours.
- **[LayerChart](https://layerchart.com)** draws the charts.

The first screen built this way is Disk space's **At a glance** (issue #447, `ui/SpaceOverview.svelte`). New screens
reuse what's here, in the same way.

## Tabs: `ui/kit/tabs`

```svelte
<script>
  import * as Tabs from './kit/tabs/index.js';
  let by = $state('kind');
</script>

<Tabs.Root bind:value={by}>
  <Tabs.List aria-label="What takes the room, by">
    <Tabs.Trigger value="kind">File type</Tabs.Trigger>
    <Tabs.Trigger value="store">Store</Tabs.Trigger>
  </Tabs.List>
  <Tabs.Content value="kind">…</Tabs.Content>
  <Tabs.Content value="store">…</Tabs.Content>
</Tabs.Root>
```

Bits UI does the following:
- The arrow keys move between the tabs, and choose one as they go.
- Home and End go to the first and the last tab.
- Each tab has `role="tab"` and `aria-selected`.
- Each panel has `role="tabpanel"` and is labelled by its tab.
- Every panel stays in the page, and all but the chosen tab's are `hidden`. Put anything costly to draw, such as a
  chart, inside `{#if value === key}`, as `SpaceOverview.svelte` does, so only the shown panel draws it.

Give `Tabs.List` an `aria-label` that says what the tabs choose.

### States and their colours

| Part | State | Colours |
|---|---|---|
| List (`.hk-tabs-list`) | | `--cave` trough, `--seam` 1px edge, 10px corners |
| Trigger (`.hk-tabs-trigger`) | resting | `--dust` text, no background |
| | hover | `--bone` text on `--stone` |
| | chosen (`data-state="active"`) | `--bone` text on `--ledge`, `--seam` 1px edge |
| | keyboard focus | 2px `--gold` ring, 2px out, as everywhere on the pages |
| | turned off (`data-disabled`) | half opacity, no pointer |
| | forced colours (Windows contrast themes) | the chosen one is outlined in `CanvasText` |
| Content (`.hk-tabs-content`) | keyboard focus | 2px `--gold` ring |

These are the same colours as the sidebar's views (`library.html`, `.views`). A tab reads like the other choices on
the page.

## Charts: LayerChart

LayerChart's parts take their colours from a few CSS variables. Set them on the box around the charts, as
`SpaceOverview.svelte`'s `.so` does. Set them on `.lc-tooltip-root` too, for a tooltip drawn outside that box:

| LayerChart's variable | Hoard's colour | What it colours |
|---|---|---|
| `--color-primary` | `--gold` | the marks: bars, the line and its area (at 12%) |
| `--color-surface-100` | `--ledge` | the tooltip's ground, and the halo around axis text |
| `--color-surface-200` | `--stone` | |
| `--color-surface-300` | `--seam` | |
| `--color-surface-content` | `--bone` | the text; the gridlines and the band under the pointer, mixed down to 10% and 5% |

On top of these, `SpaceOverview.svelte` colours:
- the axis names in `--dust`;
- the value at each bar's end in `--bone`;
- the drives' bars: Hoard's share in `--gold`, everything else in `--dust`, the free room in `--stone`.

Every theme sets each of these colours, in light and in dark. `tests/test_themes.py` checks their contrast.
`tests/test_space_glance.py` checks that the charts take them in every theme, mode and style.

What the charts follow:
- **One colour per chart.** Each chart is one series, in the accent, so it needs no legend. A chart with more than
  one series needs a legend.
- **Ranked bars, biggest first,** at most 8 of them. The rest are summed in a line under the chart.
- **Each bar says its value at its end,** so the bar charts have no value axis.
- **Bars have no outline.** They are at most about 20px thick, with 4px corners at the end away from the axis.
- **Growth is a step line.** A total holds until the next download arrives.
- **Every value is also in a table** (The figures), under its chart. The chart itself is `aria-hidden`.
- **The tooltip shows what's under the pointer.** Nothing is only in the tooltip.

### Layers

LayerChart puts its styles in the CSS layers `base` and `components`. Their order is declared once, at the top of
`hoard/web/looks.css`. That sheet is on in both of the page's views, and the declaration comes before any of
LayerChart's styles. If the order is declared anywhere else, the gridlines and the hover band come out in full text
colour.

## What it costs

LayerChart brings d3's scales, shapes and geography with it. Hoard's bundle (`hoard/web/ui.generated.js`) grew:

| | Before #447 | With the charts and tabs |
|---|---|---|
| The bundle | 153 KB (52 KB compressed) | 827 KB (260 KB compressed) |
| Read and run once, in an empty page (median of 15) | 5 ms | 40 ms |
| Hoard's page opened, to its products shown (median of 8) | 302 ms | 313 ms |

These were measured in Playwright's Chromium on a 4-core Linux container, as `tests/test_space_glance.py` sets Hoard
up. The bundle is built into the page, which Hoard serves from this computer, so it's read once, as the window opens.

Loading the overview's code only when Disk space is first opened was tried. It ran in 27 ms in place of 40, but the
bundle grew to 880 KB: esbuild can't leave out LayerChart's unused parts from code loaded that way.

Every package built in is credited in `hoard/credits.json`, and its license is shipped in `hoard/web/ui.LICENSE.txt`.
