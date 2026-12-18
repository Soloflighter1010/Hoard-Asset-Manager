<script>
  // Above Projects' list: its tabs, Find, New project, Add a project, Get from a Git address (issue #299), List or
  // Tiles, and, when the backups' drive is low on space and there are old backups, a word on it. shared.js's pjList
  // makes the model; Find and the buttons are shared.js's, by their id and data attributes.
  // low: null, or {free, count, size} (free and size in words)
  import ProjectTabs from './ProjectTabs.svelte';
  let { tabs, tiles = false, low = null, tr = s => s } = $props();
</script>

<ProjectTabs {...tabs} {tr} /><div class="pj-top"><input type="search" id="pjFind" placeholder={tr('Find a project')} aria-label={tr('Find a project')}><button class="primary sm" data-pj="new">{tr('New project')}</button><button class="ghost sm" data-pj="add" title={tr('A project you have, or a folder of them to add at once')}>{tr('Add a project...')}</button><button class="ghost sm" data-pj="gitclone">{tr('Get from a Git address...')}</button><span class="pj-layout" role="radiogroup" aria-label={tr('Show projects as')}><button class="ghost sm" role="radio" data-pj="layout" data-v="list" aria-checked={String(!tiles)}>{tr('List')}</button><button class="ghost sm" role="radio" data-pj="layout" data-v="tiles" aria-checked={String(tiles)}>{tr('Tiles')}</button></span></div>{#if low}<p class="pj-warn pj-low">{tr(low.count === 1 ? 'The drive your project backups are on has {0} left, and {1} old backup takes {2}.' : 'The drive your project backups are on has {0} left, and {1} old backups take {2}.', low.free, low.count, low.size)}{' '}<button class="linkish" data-pj="backups">{tr('Delete or move them')}</button></p>{/if}
