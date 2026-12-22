<script>
  // Under Projects' list: projects opened in Unity with Hoard for Unity that aren't on it, each with how many of
  // Hoard's assets it uses (and how many have updates), to add to the list, see its credits, or forget. shared.js's
  // pjUnlisted makes the model; Find and the buttons are shared.js's, by their data attributes.
  // reports: [{id, name, path, hay, used, updates, opened}] (opened: when, in words, or '')
  let { reports = [], hiddenLeftOut = false, tr = s => s } = $props();
</script>

{#if reports.length}<h4>{tr('Opened in Unity with Hoard, not on the list')}</h4>{#if hiddenLeftOut}<p class="hint">{tr('Hidden items are left out while your hidden library is locked.')}</p>{/if}<ul class="pj-list">{#each reports as r, i (i)}<li class="pj-row" data-report={r.id} data-path={r.path} data-hay={r.hay}><span class="pj-main"><b translate="no">{r.name}</b><span class="meta" translate="no">{r.path}</span></span><span class="pj-what">{tr(r.used === 1 ? '{0} asset from Hoard' : '{0} assets from Hoard', r.used)}{#if r.updates}{' · '}{tr(r.updates === 1 ? '{0} with an update' : '{0} with updates', r.updates)}{/if}{#if r.opened}{' · '}{tr('opened {0}', r.opened)}{/if}</span><span class="pj-acts"><button class="ghost sm" data-pj="list">{tr('Add to the list')}</button><button class="ghost sm" data-pj="report">{tr('Credits')}</button><button class="ghost sm" data-pj="forgetreport">{tr('Forget')}</button></span></li>{/each}</ul>{/if}
