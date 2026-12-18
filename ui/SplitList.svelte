<script>
  // What adding a folder to Local would add, one product for each of its folders (downloads.js, previewLocal, #109):
  // how many first (or why it can't be split), then each, and how many more past the first 200.
  let { m, tr } = $props();
</script>

<li class="muted">{m.head}</li>{#each m.rows as p, i (i)}<li class={p.added ? "muted" : undefined}
  ><strong>{p.name}</strong>{#if p.creator}{" "}<span class="muted" translate="no">{p.creator}</span>{/if}{#if p.added}{" "}<span
  >{tr("(already in Local: left as it is)")}</span>{/if}</li
>{/each}{#if m.more}<li class="muted">{m.more}</li>{/if}
