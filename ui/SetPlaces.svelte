<script>
  // Settings' Hoard's folders (hoard/places.py; HoardUI.fields): every folder Hoard uses, what it's for and where it
  // is, with Open (or that it isn't there yet) and Change... for those that can move, and a move that waits for Hoard
  // to start again or that failed. shared.js makes the model (loadPlaces) and answers the buttons (data-place,
  // data-place-change). error: the folders couldn't be read.
  let { error = false, pending = '', failed = '', rows = [], tr = s => s } = $props();
</script>

{#if error}
  <p class="hint">{tr("Hoard's folders couldn't be read just now.")}</p>
{:else}
  {#if pending}<p class="pj-warn">{pending}</p>{/if}
  {#if failed}<p class="pj-warn">{failed}</p>{/if}
  {#each rows as p, i (i)}
    <div class="librow" class:away={!p.opens} data-place-row={p.id}><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M2.5 6.5a2 2 0 0 1 2-2h3.2l1.8 2h6a2 2 0 0 1 2 2v5.5a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2z"/></svg><span class="lp"><b>{#if p.label}<span translate="no">{p.label}</span>{:else}{p.name}{/if}</b><small>{p.what}</small><small translate="no">{p.path}</small></span>{#if p.opens}<button class="ghost sm" data-place={p.id}>{tr("Open")}</button>{:else}<span class="muted">{tr("Not there yet")}</span>{/if}{#if p.change}<button class="ghost sm" data-place-change={p.id}>{tr("Change...")}</button>{/if}</div>
  {/each}
{/if}
