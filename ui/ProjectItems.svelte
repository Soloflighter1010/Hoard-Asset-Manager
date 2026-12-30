<script>
  // Projects' list (issue #444): each project as a row (issue #246: what you need at a glance, choosing it opens its
  // details) or as a tile (issue #250), with each folder one tile of its own when all of them are shown
  // (ui/FolderTile.svelte). shared.js's pjList makes the models: projects [{path, name, initials, hue, exists, on (its
  // details open), last (opened last), favorite, src (its picture's address), picture (its name), adult (its scene, blurred), kind, unity, folder
  // (said only when every folder is shown), opened (how long ago, in words) and when (that day), packages and products (how many have updates),
  // hay (what Find a project looks at)}], folders [FolderTile's], tiles (shown as tiles). The rows and tiles keep what
  // Projects' clicks, drags and Find read from them (data-pj, data-path, data-hay), and their classes and ids.
  import FolderTile from './FolderTile.svelte';
  import ProjectChips from './ProjectChips.svelte';
  import ProjectUpdates from './ProjectUpdates.svelte';
  let { projects = [], folders = [], tiles = false, tr = s => s } = $props();
  const classes = p => `k-${p.hue}${p.exists ? '' : ' gone'}${p.on ? ' on' : ''}${p.last ? ' last' : ''}`;
</script>

{#snippet last(p)}{#if p.last}<span class="pj-last">{tr('Last opened')}</span>{/if}{/snippet}

{#if tiles}
  <div class="pj-tiles">
    {#each folders as f (f.name)}<FolderTile {...f} {tr} />{/each}{#each projects as p (p.path)}<button class="pj-tile {classes(p)}" data-pj="details" data-path={p.path} data-hay={p.hay} aria-pressed={String(p.on)} draggable="true"><span class="pj-tile-art" class:has-pic={!!p.src} class:adult={p.adult}>{#if p.favorite}<i class="pj-fav" aria-label={tr('Favourite')}>★</i>{/if}<b translate="no">{p.initials}</b>{#if p.src}<img class="pj-pic" src={p.src} data-pic={p.picture} alt="" loading="lazy" decoding="async" draggable="false">{/if}</span><span class="nm-t" translate="no">{p.name}</span>{@render last(p)}<span class="cr">{#if p.exists}<ProjectChips {...p} {tr} />{:else}{tr("The folder isn't there")}{/if}</span>{#if p.opened}<span class="cr pj-when" title={p.when}>{tr('opened {0}', p.opened)}</span>{/if}<ProjectUpdates packages={p.packages} products={p.products} {tr} /></button>{/each}
  </div>
{:else}
  <ul class="pj-list">{#each projects as p (p.path)}<li class="pj-row {classes(p)}" data-path={p.path} data-hay={p.hay} draggable="true"><button class="pj-star" data-pj="star" aria-pressed={String(p.favorite)} title={tr('Favourite')} aria-label={tr('Favourite')}>★</button><button class="pj-open" data-pj="details" aria-pressed={String(p.on)}><span class="pj-main"><span class="pj-name"><b translate="no">{p.name}</b>{@render last(p)}</span><span class="meta" translate="no">{p.path}</span></span><span class="pj-what">{#if p.folder}<span class="pj-in"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M2.5 6.5a2 2 0 0 1 2-2h3.2l1.8 2h6a2 2 0 0 1 2 2v5.5a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2z"/></svg><span translate="no">{p.folder}</span></span>{' · '}{/if}{#if p.exists}<ProjectChips {...p} {tr} />{#if p.opened}{' · '}{tr('opened {0}', p.opened)}{/if}{:else}{tr("The folder isn't there")}{/if}</span><ProjectUpdates packages={p.packages} products={p.products} {tr} /></button></li>{/each}</ul>
{/if}
