<script>
  // What adding a folder to Local would add, one product for each of its folders (downloads.js, previewLocal, #109):
  // how many first (or why it can't be split), then each, and how many more past the first 200. One whose
  // asset-manifest.json checks out has Hoard ready's chip (looks.css) before its name; a folder added whole shows only
  // that one, with a note after (m.note) and no head. m.warn: that there are so many it could take a while.
  let { m, tr } = $props();
</script>

{#if m.head}<li class="muted">{m.head}</li>{/if}{#if m.warn}<li class="warn">{m.warn}</li>{/if}{#each m.rows as p, i (i)}<li class={p.added ? "muted" : undefined}
  >{#if p.ready}<span class="ready-chip" translate="no">Hoard ready</span>{" "}{/if}<strong>{p.name}</strong>{#if p.creator}{" "}<span class="muted" translate="no">{p.creator}</span>{/if}{#if p.added}{" "}<span
  >{tr("(already in Local: left as it is)")}</span>{/if}</li
>{/each}{#if m.more}<li class="muted">{m.more}</li>{/if}{#if m.note}<li class="muted">{m.note}</li>{/if}
