<script>
  // Settings' Library folders (hoard/libraries.py; HoardUI.fields): each folder your downloads are kept in, the
  // downloads folder first, with what's in it and its drive's free space, Open, and Remove for the others. shared.js
  // makes the rows (renderLibs) and answers their buttons (data-lib-open, data-lib-remove).
  let { rows = [], tr = s => s } = $props();
</script>

{#each rows as l, i (i)}
  <div class="librow" class:away={!l.available}><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><rect x="2.5" y="5" width="15" height="10" rx="2.5"/><circle cx="14" cy="10" r="1" fill="currentColor"/><path d="M5.5 10h5"/></svg><span class="lp"><b translate="no">{l.name}</b><small><span translate="no">{l.path}</span>{#if l.main}{' · '}<span>{tr("new downloads go here")}</span>{/if}</small></span><span class="muted">{l.info}</span>{#if l.available}<button class="ghost sm" data-lib-open={l.n}>{tr("Open")}</button>{/if}{#if !l.main}<button class="ghost sm" data-lib-remove={l.n}>{tr("Remove")}</button>{/if}</div>
{/each}
