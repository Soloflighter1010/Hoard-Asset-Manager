<script>
  // Issue #437: Projects' folders in a sidebar at the list's left, as the Library's filters are: All projects, each
  // folder with how many projects it holds, and Not in a folder (and a tag chosen, to stop showing only it). Its
  // buttons keep what Projects' clicks and drops read (data-pj, data-i, data-folder): a project dropped on a folder goes
  // in it, and a right-click on one offers to rename it or take its projects out (shared.js). A narrow window folds it
  // into a row above the list.
  import Icon from './Icon.svelte';
  let { folders = [], all = 0, loose = 0, current = null, tag = '', tr = s => s } = $props();
</script>

<nav class="pj-folders pj-side" aria-label={tr('Folders')}>
  {#if folders.length}
    <button class="pj-side-item" data-pj="folderpick" data-i="-1" aria-pressed={String(current === null)}><span class="ic"><Icon name="sets" size={15} /></span><span class="nm">{tr('All projects')}</span><span class="n">{all}</span></button>
    {#each folders as f (f.name)}
      <button class="pj-side-item" data-pj="folderpick" data-i={f.index} data-folder={f.name} aria-pressed={String(current === f.name)} translate="no"><span class="ic"><Icon name="folder" size={15} /></span><span class="nm">{f.name}</span><span class="n">{f.count}</span></button>
    {/each}
    {#if loose}
      <button class="pj-side-item loose" data-pj="folderpick" data-i="-2" aria-pressed={String(current === '')}><span class="ic"><Icon name="folder" size={15} /></span><span class="nm">{tr('Not in a folder')}</span><span class="n">{loose}</span></button>
    {/if}
  {/if}
  {#if tag}
    <button class="pj-side-item tag" data-pj="tagpick" data-tag={tag} aria-pressed="true" translate="no" aria-label={tr('Stop showing only {0}', tag)}><span class="ic"><Icon name="tag" size={15} /></span><span class="nm">{tag}</span><span class="n">×</span></button>
  {/if}
</nav>

<style>
  nav { display: flex; flex-direction: column; gap: 2px; margin: 0; position: sticky; top: 0; }
  .pj-side-item { display: flex; align-items: center; gap: 9px; min-width: 0; padding: 7px 10px; border: 0; border-radius: 8px;
    background: none; color: var(--dust); font: 600 13.5px var(--body); text-align: left; cursor: pointer; }
  .pj-side-item:hover { background: var(--ledge); color: var(--bone); }
  .pj-side-item[aria-pressed="true"] { background: var(--ledge); color: var(--bone); box-shadow: inset 3px 0 0 var(--gold); }
  .pj-side-item:focus-visible { outline: 2px solid var(--gold); outline-offset: 1px; }
  .ic { display: inline-flex; flex: none; color: var(--dust); }
  .pj-side-item[aria-pressed="true"] .ic, .pj-side-item:hover .ic { color: var(--gold-text); }
  .loose .ic { opacity: .55; }
  .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .n { flex: none; font-weight: 500; font-variant-numeric: tabular-nums; }
  .tag { margin-top: 8px; }
  /* a narrow window: a row of them above the list, as the folders were before */
  @media (max-width: 760px) {
    nav { flex-direction: row; flex-wrap: wrap; gap: 6px; position: static; }
    .pj-side-item { border-radius: 999px; box-shadow: inset 0 0 0 1px var(--seam); }
    .pj-side-item[aria-pressed="true"] { box-shadow: inset 0 0 0 1px var(--gold); }
    .nm { flex: initial; }
    .tag { margin-top: 0; }
  }
</style>
