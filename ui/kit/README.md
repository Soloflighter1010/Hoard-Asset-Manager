# Hoard's Svelte kit

Issue #465 sets out how Hoard's Svelte parts are built:

- **[Bits UI](https://bits-ui.com)** gives the accessible controls: keyboard use, roles and focus.
- **[shadcn-svelte](https://www.shadcn-svelte.com)** gives how those controls are put together: their parts and their
  names. Its components are copied into a project, not installed, and they're styled with Tailwind. Hoard has no
  Tailwind, so the kit keeps shadcn-svelte's parts and `data-slot` names and draws them in Hoard's own theme colours.
- **The charts are Hoard's own** (`ui/kit/charts`). [LayerChart](https://layerchart.com) was tried first, and it drew
  the same charts, but it made the bundle more than five times as big (see What it costs).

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

## Charts: `ui/kit/charts`

```svelte
<script>
  import { BarList, StepArea } from './kit/charts/index.js';
</script>

<BarList rows={[{ key: 'unity', name: 'Unity packages', value: 4194304 }]} format={sizeText} />
<StepArea points={[{ date, value }, …]} format={sizeText} when={d => d.toLocaleDateString()} by="month" />
```

- **`BarList`** ranks things by size: one row each, biggest first, with the name before the bar and the value at its
  end. It's an HTML list, not a drawing. Its names and values are text, so a screen reader reads them, the page's
  search finds them, and a translator translates them (`translate="no"` on it keeps names such as stores' and
  creators' as they are). Only the bars' lengths are drawn.
- **`StepArea`** shows a total over time, as a step line over its area, in SVG. It's as wide as its box. The left axis
  has round sizes in the binary units Hoard writes sizes in (1, 2, 2.5 or 5 times a power of ten of KB, MB or GB). The
  bottom axis has the starts of days or months (`by`), about one per 80px. Under the pointer, a dashed line and a dot
  mark the point, and a tooltip gives its date and value. The drawing is `aria-hidden`, so put every value in a table
  beside it.

| Part | Colour |
|---|---|
| A bar (`.hk-bar`), the line (`.hk-step-line`), the point under the pointer (ringed in `--ledge`) | `--gold` |
| The area under the line (`.hk-step-fill`) | `--gold` at 12% |
| A bar's value (`.hk-bar-value`), the tooltip's value | `--bone` |
| A bar's name (`.hk-bar-name`), the axes' text (`.hk-step-tick`), the tooltip's date | `--dust` |
| The gridlines (`.hk-step-grid`) | `--seam`, 1px |
| The row under the pointer; the tooltip's ground | `--stone` |
| Forced colours (Windows contrast themes) | the bars, the line and its area in `Highlight` |

`SpaceOverview.svelte` also colours the drives' bars: Hoard's share in `--gold`, everything else in `--dust`, and the
free room in `--stone`.

Every theme sets each of these colours, in light and in dark. `tests/test_themes.py` checks their contrast.
`tests/test_space_glance.py` checks that the charts take them in every theme, mode and style.

What the charts follow:
- **One colour per chart.** Each chart is one series, in the accent, so it needs no legend. A chart with more than
  one series needs a legend.
- **Ranked bars, biggest first,** at most 8 of them. The rest are summed in a line under the chart.
- **Each bar says its value at its end,** so the bar charts have no value axis.
- **Bars have no outline.** They are 18px thick, with 4px corners at the end away from the names.
- **Growth is a step line.** A total holds until the next download arrives.
- **Every value is also in a table** (The figures), under its chart.
- **The tooltip shows what's under the pointer.** Nothing is only in the tooltip.

## What it costs

The charts and the tabs added to Hoard's bundle (`hoard/web/ui.generated.js`), against main without them:

| | Main, without them | With them | With LayerChart's charts in their place |
|---|---|---|---|
| The bundle | 168 KB (57 KB compressed) | 225 KB (76 KB compressed) | 827 KB (260 KB compressed) |
| Read and run once, in an empty page (median of 15) | 8 ms | 11 ms | 40 ms (against 5 ms) |
| Hoard's page opened, to its products shown (median of 8) | 362 ms | 374 ms | 313 ms (against 302 ms) |

These were measured in Playwright's Chromium on a 4-core Linux container, as `tests/test_space_glance.py` sets Hoard
up. LayerChart's were measured earlier, against main as it was then, so they're beside their own "against" figures.
The page's open time varies by more than the difference between them from one run to the next. The bundle is built
into the page, which Hoard serves from this computer, so it's read once, as the window opens. Of the 57 KB the
overview adds, Bits UI and its packages (for the tabs) are 23 KB, the overview's own code is 16 KB and the charts are
8 KB. The rest is the tabs' parts and more of Svelte's own runtime.

Every package built in is credited in `hoard/credits.json`, and its license is shipped in `hoard/web/ui.LICENSE.txt`.
