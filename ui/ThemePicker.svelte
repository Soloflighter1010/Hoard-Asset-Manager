<script>
  // Settings' themes (Look and feel), as tabs of a few each instead of one long list: Classic, Nature, Neon and
  // Seasonal (hoard/themes.py's GROUPS), each theme a card with a small picture of Hoard in its colours, its name and
  // its mood. The picture is in the mode you'll see (Light, Dark, or your computer's), and a theme with shapes of its
  // own (Neon Circuit's and Redline's cut corners, Catacomb's drips, Paws and Bows' ears) has them in it too. The chosen theme is named above the tabs, and
  // its tab is marked, so it's found again in whichever tab is open.
  // Each card is a radio button named setTheme, as the old list's were: shared.js saves it as it always has, and every
  // tab's cards stay in the page (all but the open one's hidden), so there's one button for each theme.
  import { untrack } from 'svelte';
  import * as Tabs from './kit/tabs/index.js';

  let { themes = [], groups = [], theme = 'hoard', mode = 'system', tr = s => s } = $props();
  let list = $state(untrack(() => themes));
  let kinds = $state(untrack(() => groups));
  let chosen = $state(untrack(() => theme));
  let wanted = $state(untrack(() => mode));
  // The open tab: the chosen theme's, at first.
  let tab = $state(untrack(() => (themes.find(t => t.id === theme) || themes[0] || {}).group || (groups[0] || {}).id || ''));

  // Settings filled again (opened, or a theme or Light or Dark saved): the themes, the chosen one and the mode as
  // they are now. The open tab stays, unless it's gone.
  export function set(next) {
    if (next.themes) list = next.themes;
    if (next.groups) kinds = next.groups;
    if (next.theme) chosen = next.theme;
    if (next.mode) wanted = next.mode;
    if (!kinds.some(g => g.id === tab)) tab = (list.find(t => t.id === chosen) || {}).group || (kinds[0] || {}).id || '';
  }

  // Your computer's own light or dark, for Match my computer, followed as it changes.
  const query = typeof matchMedia === 'function' ? matchMedia('(prefers-color-scheme: light)') : null;
  let computerLight = $state(!!(query && query.matches));
  $effect(() => {
    if (!query) return;
    const follow = e => { computerLight = e.matches; };
    query.addEventListener('change', follow);
    return () => query.removeEventListener('change', follow);
  });
  // The mode the pictures are in: the one you'll see.
  const shown = $derived(wanted === 'light' || wanted === 'dark' ? wanted : computerLight ? 'light' : 'dark');
  const current = $derived(list.find(t => t.id === chosen) || list[0] || { name: '', mood: '', group: '' });
  const inGroup = id => list.filter(t => t.group === id);
  // A theme's colours for its picture, as the picture's own custom properties (--p-cave, --p-gold...). Only colours
  // as hoard/themes.py writes them (#RRGGBB) are used: anything else is left out.
  const colours = t => Object.entries(t[shown] || {}).filter(([k, v]) => /^[a-z-]+$/.test(k) && /^#[0-9a-f]{6}$/i.test(v))
    .map(([k, v]) => `--p-${k}: ${v}`).join('; ');
  // The stores along the picture's tiles: each tile's band.
  const TILES = ['booth', 'gumroad', 'payhip', 'itch', 'local', 'jinxxy'];
</script>

<div class="tp">
  <p class="tp-now">{tr('Your theme:')} <b>{tr(current.name)}</b><span class="tp-mood-now">{tr(current.mood)}</span></p>
  <Tabs.Root bind:value={tab}>
    <Tabs.List aria-label={tr('Kinds of theme')}>
      {#each kinds as g (g.id)}
        <Tabs.Trigger value={g.id} data-tp-group={g.id} title={inGroup(g.id).map(t => tr(t.name)).join(', ')}>
          {tr(g.name)}{#if g.id === current.group}<span class="tp-here" role="img" aria-label={tr('Your theme is in here')}></span>{/if}
        </Tabs.Trigger>
      {/each}
    </Tabs.List>
    {#each kinds as g (g.id)}
      <Tabs.Content value={g.id}>
        <p class="hint tp-about">{tr(g.about)}</p>
        <div class="tp-grid" role="radiogroup" aria-label={tr(g.name)}>
          {#each inGroup(g.id) as t (t.id)}
            <label class="tp-card" class:chosen={t.id === chosen} data-theme={t.id}>
              <input type="radio" name="setTheme" value={t.id} checked={t.id === chosen}>
              <span class="tp-shot" class:shaped={t.shape === "cut"} class:drips={t.shape === "drips"} class:paws={t.shape === "paws"} style={colours(t)} aria-hidden="true">
                <span class="tp-top"><i class="tp-mark"></i><i class="tp-tab on"></i><i class="tp-tab"></i><i class="tp-tab"></i><i class="tp-go"></i></span>
                <span class="tp-side"><i class="on"></i><i></i><i></i><i></i></span>
                <span class="tp-tiles">{#each TILES as s (s)}<i style={`--band: var(--p-${s})`}><b></b></i>{/each}</span>
              </span>
              <span class="tp-name">{tr(t.name)}{#if t.tag}<small>{tr(t.tag)}</small>{/if}</span>
              <span class="tp-mood">{tr(t.mood)}</span>
            </label>
          {/each}
        </div>
      </Tabs.Content>
    {/each}
  </Tabs.Root>
</div>

<style>
  .tp { margin: 0 0 10px; }
  .tp-now { margin: 0 0 8px; font-size: 13.5px; line-height: 1.45; color: var(--dust); }
  .tp-mood-now { display: block; }
  .tp-now b { color: var(--bone); }
  .tp-here { display: inline-block; width: 7px; height: 7px; margin-left: 7px; border-radius: 50%; background: var(--gold); }
  .tp-about { margin: 8px 0; }
  .tp-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(176px, 1fr)); gap: 10px; }
  .tp-card { position: relative; display: flex; flex-direction: column; gap: 5px; padding: 8px; border-radius: 12px;
    background: var(--cave); box-shadow: inset 0 0 0 1px var(--seam); cursor: pointer; }
  .tp-card:hover { background: var(--stone); }
  .tp-card input { position: absolute; opacity: 0; inset: 0; margin: 0; cursor: pointer; }
  .tp-card.chosen { box-shadow: inset 0 0 0 2px var(--gold); }
  /* the chosen one's tick, on the card's corner: a disc in the accent, and a tick in the text that goes on it */
  .tp-card.chosen::after { content: ""; position: absolute; top: -7px; right: -7px; width: 20px; height: 20px;
    border-radius: 50%; background: var(--gold); box-shadow: 0 0 0 2px var(--cave); pointer-events: none; }
  .tp-card.chosen::before { content: ""; position: absolute; z-index: 1; top: -3px; right: 0; width: 5px; height: 9px;
    border: solid var(--gold-ink); border-width: 0 2px 2px 0; transform: rotate(45deg); pointer-events: none; }
  .tp-card:has(input:focus-visible) { outline: 2px solid var(--gold); outline-offset: 2px; }
  .tp-name { font-weight: 700; font-size: 13.5px; color: var(--bone); }
  .tp-name small { margin-left: 6px; padding: 0 6px; border-radius: 999px; font-size: 11px; font-weight: 700;
    color: var(--dust); box-shadow: inset 0 0 0 1px var(--seam); }
  .tp-mood { font-size: 12px; line-height: 1.35; color: var(--dust); display: -webkit-box; -webkit-line-clamp: 2;
    -webkit-box-orient: vertical; overflow: hidden; }

  /* The small picture: Hoard's bar along the top, the sidebar, and six tiles with their stores' bands, in the theme's
     colours (--p-*), drawn with boxes alone. A shaped theme's corners are cut (clip-path, as corner-shape isn't in
     every web view, and it lifts what it cuts above the card's radio button: so the picture lets the pointer through to
     it, as the rest of the card does). */
  .tp-shot { pointer-events: none; display: grid; grid-template: "top top" 17% "side tiles" 1fr / 24% 1fr; gap: 5%; aspect-ratio: 16 / 10;
    padding: 5%; border-radius: 8px; overflow: hidden; background: var(--p-cave); box-shadow: inset 0 0 0 1px var(--p-seam); }
  .tp-top { grid-area: top; display: flex; align-items: center; gap: 6%; padding: 0 5%; border-radius: 4px; background: var(--p-ledge); }
  .tp-top i { display: block; height: 22%; border-radius: 2px; background: var(--p-dust); }
  .tp-top .tp-mark { width: 7%; height: 50%; border-radius: 50%; background: var(--p-gold); }
  .tp-top .tp-tab { width: 11%; }
  .tp-top .tp-tab.on { background: var(--p-gold-text); }
  .tp-top .tp-go { width: 14%; height: 50%; margin-left: auto; border-radius: 3px; background: var(--p-gold); }
  .tp-side { grid-area: side; display: flex; flex-direction: column; gap: 9%; padding: 9% 10%; border-radius: 4px; background: var(--p-ledge); }
  .tp-side i { display: block; height: 7%; min-height: 2px; width: 80%; border-radius: 2px; background: var(--p-dust); }
  .tp-side i.on { width: 95%; background: var(--p-bone); }
  .tp-tiles { grid-area: tiles; display: grid; grid-template-columns: repeat(3, 1fr); grid-template-rows: repeat(2, 1fr); gap: 7%; }
  .tp-tiles i { display: flex; align-items: flex-end; padding: 0 10% 12%; border-radius: 4px; background: var(--p-stone);
    box-shadow: inset 0 -3px 0 var(--band); }
  .tp-tiles b { display: block; width: 70%; height: 9%; min-height: 2px; border-radius: 2px; background: var(--p-bone); }
  .tp-shot.shaped, .tp-shot.shaped :is(.tp-top, .tp-side, .tp-tiles i, .tp-go) { border-radius: 0;
    clip-path: polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px); }
  .tp-shot.shaped :is(.tp-tiles i, .tp-go) { clip-path: polygon(3px 0, 100% 0, 100% calc(100% - 3px), calc(100% - 3px) 100%, 0 100%, 0 3px); }
  /* Catacomb's: ink running down from the bar, and arched pictures. Paws and Bows': everything round, and ears on the
     picture you'd point at (the shapes from finery.css's own, as small as they need to be here) */
  .tp-shot:is(.drips, .paws) .tp-top { position: relative; }
  .tp-shot.drips .tp-top { border-radius: 2px 2px 0 0; }
  .tp-shot.drips .tp-top::after { content: ""; position: absolute; left: 0; right: 0; top: 100%; height: 9px; background: color-mix(in srgb, var(--p-cave) 14%, #000);
    -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 9'%3E%3Cpath d='M0 0H60V1.500H56Q55 1.500 55 2.500V5A1.500 1.500 0 0 1 52 5V2.500Q52 1.500 51 1.500H45Q44 1.500 44 2.500V7.500A1.200 1.200 0 0 1 41.600 7.500V2.500Q41.600 1.500 40.600 1.500H33Q32 1.500 32 2.500V4A1.700 1.700 0 0 1 28.600 4V2.500Q28.600 1.500 27.600 1.500H22Q21 1.500 21 2.500V6.500A1.300 1.300 0 0 1 18.400 6.500V2.500Q18.400 1.500 17.400 1.500H10Q9 1.500 9 2.500V4.500A1.400 1.400 0 0 1 6.200 4.500V2.500Q6.200 1.500 5.200 1.500H0Z'/%3E%3C/svg%3E") 0 0 / 60px 9px repeat-x;
    mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 9'%3E%3Cpath d='M0 0H60V1.500H56Q55 1.500 55 2.500V5A1.500 1.500 0 0 1 52 5V2.500Q52 1.500 51 1.500H45Q44 1.500 44 2.500V7.500A1.200 1.200 0 0 1 41.600 7.500V2.500Q41.600 1.500 40.600 1.500H33Q32 1.500 32 2.500V4A1.700 1.700 0 0 1 28.600 4V2.500Q28.600 1.500 27.600 1.500H22Q21 1.500 21 2.500V6.500A1.300 1.300 0 0 1 18.400 6.500V2.500Q18.400 1.500 17.400 1.500H10Q9 1.500 9 2.500V4.500A1.400 1.400 0 0 1 6.200 4.500V2.500Q6.200 1.500 5.200 1.500H0Z'/%3E%3C/svg%3E") 0 0 / 60px 9px repeat-x; }
  .tp-shot.drips .tp-tiles i { border-radius: 9px 9px 1px 1px; }
  .tp-shot.drips .tp-go { border-radius: 1px; }
  .tp-shot.paws .tp-top, .tp-shot.paws .tp-go { border-radius: 99px; }
  .tp-shot.paws .tp-side { border-radius: 8px; }
  .tp-shot.paws .tp-tiles i { position: relative; border-radius: 8px; }
  .tp-shot.paws .tp-tiles i:nth-child(2)::before { content: ""; position: absolute; left: 10%; right: 10%; bottom: calc(100% - 2px); height: 7px;
    background: var(--p-gold); clip-path: polygon(0 100%, 9% 0, 42% 100%, 58% 100%, 91% 0, 100% 100%); }
  @media (forced-colors: active) {
    .tp-card.chosen { outline: 3px solid Highlight; outline-offset: -3px; }
    .tp-shot { forced-color-adjust: none; }
  }
</style>
