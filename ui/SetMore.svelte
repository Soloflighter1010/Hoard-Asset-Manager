<script>
  // An open set's products that the page has no tile of its own for, in groups (in your library and not downloaded,
  // not yours yet, your own packages, placeholders), or an open wishlist's, in two that fold away (not yours yet, and
  // yours already: wish). shared.js's setMoreModel makes the model: {wish, groups: [{id, title, open, total, items}]}
  // (total: {label, text, none} or null, what those not yours yet cost in all, issue #381; items: SetItem's).
  // Folding is kept by shared.js, by data-fold.
  import SetItem from './SetItem.svelte';
  let { wish = false, groups = [], tr = s => s } = $props();
</script>

{#snippet total(t)}<p class="price-total"><span>{t.label}</span>{' '}<strong translate="no">{t.text}</strong>{#if t.none}{' '}<span class="hint">{t.none}</span>{/if}</p>{/snippet}
{#if wish}<div id="wishGroups">{#each groups as g, i (i)}<details class="wishgroup" data-fold="wish-{g.id}" open={g.open}><summary>{g.title}{' '}<span class="n">{g.items.length.toLocaleString()}</span></summary>{#if g.total}{@render total(g.total)}{/if}{#if g.items.length}<div class="grid">{#each g.items as it, j (j)}<SetItem {...it} {tr} />{/each}</div>{:else}<p class="none">{tr('Nothing here matches.')}</p>{/if}</details>{/each}</div>{:else}{#each groups as g, i (i)}<h3 class="setmore-h">{g.title}{' '}<span class="n">{g.items.length.toLocaleString()}</span></h3>{#if g.total}{@render total(g.total)}{/if}<div class="grid">{#each g.items as it, j (j)}<SetItem {...it} {tr} />{/each}</div>{/each}{/if}
