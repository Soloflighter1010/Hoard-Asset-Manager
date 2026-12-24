<script>
  // Why a grid is empty: the page couldn't reach Hoard; nothing's there yet (Hoard's heap of boxes, the logo's own art:
  // m.heap draws it, as the bar's logo is drawn); nothing matches what's searched and filtered (Clear filters, and what your other stores have that does: others); or the
  // view has nothing in it, with the page's own words for why.
  let { m } = $props();
  // The logo's boxes, drawn by the page (shared.js's heapMarkup, the same art heap.py draws).
  const heap = g => { if (m.heap) m.heap(g); };
</script>

{#if m.kind === "error"}<h2>{m.title}</h2><p>{m.text}</p
>{:else if m.kind === "library"}<svg viewBox="0 0 64 64" aria-hidden="true"><g class="boxes heap" {@attach heap}></g></svg><h2>Your hoard is empty</h2><p
  >Sign in to the stores you buy from, then refresh them. Hoard reads what you've bought using your own login, without downloading anything.</p><p
  ><button class="primary" id="openStores">Set up stores</button></p
>{:else if m.kind === "downloads"}<svg viewBox="0 0 64 64" aria-hidden="true"><g class="boxes heap" {@attach heap}></g></svg><h2>Nothing downloaded yet</h2
  >{#if m.found}<p>Looking in <code>{m.root}</code>.</p><ul>{#each m.rows as r, i (i)}<li>{#if r.found}{r.store + ": manifest found, " + r.assets + " assets with files"}{:else}{r.store + ": no "}<code>{r.manifest}</code>{/if}</li
    >{/each}{#each m.other as p, i (i)}<li>Downloads found in <code>{p}</code>. To use them, choose that folder in Settings.</li>{/each}</ul
    ><p>Choose <strong>Download new</strong> to download everything you own.</p
  >{:else}<p>Sign in to your stores (in the Library, choose <strong>Stores</strong>), then choose <strong>Download new</strong>. Files go to <code>{m.root}</code
    >. You can pick another folder in Settings.</p>{#if m.other.length}<ul>{#each m.other as p, i (i)}<li>Downloads found in <code>{p}</code
    >. To use them, choose that folder in Settings.</li>{/each}</ul>{/if}{/if
}{:else if m.kind === "nomatch"}<h2>{m.title}</h2>{#if m.others}<p><button class="ghost" data-clear="store">{m.others}</button></p>{/if}<p><button class="linkish" data-clear="all">Clear filters</button></p
>{:else}<h2>{m.title}</h2>{#if m.note}<p>{m.note}</p>{/if}{/if}
