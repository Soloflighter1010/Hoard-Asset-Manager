<script>
  // Issue #479: Local's folders, at the top of its filters, as Projects' are beside its list (ui/ProjectFolders.svelte):
  // All of Local, each folder with how many it holds, and Not in a folder. A folder only keeps things together: what's
  // in one is where it always was, on disk and in search. Its buttons keep what Downloads' clicks, right-clicks and
  // drops read (data-lg: -1 all, -2 in none, else the folder's place; data-lgroup: its name): a product dropped on a
  // folder goes in it, and a right-click on one offers to rename it or take what's in it out (downloads.js).
  import Icon from './Icon.svelte';
  let { folders = [], all = 0, loose = 0, current = null, tr = s => s } = $props();
</script>

<nav class="lf" aria-label={tr('Local folders')}>
  <h2 class="lf-head">{tr('Folders')}</h2>
  <button class="lf-item" data-lg="-1" aria-pressed={String(current === null)}><span class="ic"><Icon name="sets" size={15} /></span><span class="nm">{tr('All of Local')}</span><span class="n">{all}</span></button>
  {#each folders as f, i (f.name)}
    <button class="lf-item" data-lg={i} data-lgroup={f.name} aria-pressed={String(current === f.name)} translate="no"><span class="ic"><Icon name="folder" size={15} /></span><span class="nm">{f.name}</span><span class="n">{f.count}</span></button>
  {/each}
  {#if loose}
    <button class="lf-item loose" data-lg="-2" aria-pressed={String(current === '')}><span class="ic"><Icon name="folder" size={15} /></span><span class="nm">{tr('Not in a folder')}</span><span class="n">{loose}</span></button>
  {/if}
</nav>

<style>
  nav { display: flex; flex-direction: column; gap: 2px; margin: 0 0 14px; }
  .lf-head { margin: 0 0 6px; font: 700 12px var(--body); color: var(--dust); text-transform: uppercase; letter-spacing: .06em; }
  .lf-item { display: flex; align-items: center; gap: 9px; min-width: 0; padding: 7px 10px; border: 0; border-radius: 8px;
    background: none; color: var(--dust); font: 600 13.5px var(--body); text-align: left; cursor: pointer; }
  .lf-item:hover { background: var(--ledge); color: var(--bone); }
  .lf-item[aria-pressed="true"] { background: var(--ledge); color: var(--bone); box-shadow: inset 3px 0 0 var(--gold); }
  .lf-item:focus-visible { outline: 2px solid var(--gold); outline-offset: 1px; }
  :global(.lf-item.drop-on) { background: color-mix(in srgb, var(--gold) 18%, var(--ledge)); color: var(--bone); }
  .ic { display: inline-flex; flex: none; color: var(--dust); }
  .lf-item[aria-pressed="true"] .ic, .lf-item:hover .ic { color: var(--gold-text); }
  .loose .ic { opacity: .55; }
  .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .n { flex: none; font-weight: 500; font-variant-numeric: tabular-nums; }
</style>
