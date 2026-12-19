<script module>
  // A long list (a wishlist of 800 products, say) is drawn a batch at a time, the next as you scroll near its end,
  // as the library's tiles are (shared.js lazyCards): drawing every one took a second or more each time it was
  // opened, sorted or filtered. How far each group of a set was drawn is kept, so the set drawn again (a price
  // read, a filter, a sort) doesn't jump back to its first batch.
  const BATCH = 120;
  let kept = { id: '', n: {} };
</script>

<script>
  // An open set's products that the page has no tile of its own for, in groups (in your library and not downloaded,
  // not yours yet, your own packages, placeholders), or an open wishlist's, in two that fold away (not yours yet, and
  // yours already: wish). shared.js's setMoreModel makes the model: {id, wish, groups: [{id, title, open, total,
  // items}]} (id: the set's; total: {label, text, none} or null, what those not yours yet cost in all, issue #381;
  // items: SetItem's). Folding is kept by shared.js, by data-fold.
  import SetItem from './SetItem.svelte';
  let { id = '', wish = false, groups = [], tr = s => s } = $props();
  const saved = () => (kept.id === id ? kept.n : (kept = { id, n: {} }).n);   // (this set's, kept between drawings)
  const named = g => g.id || g.title;   // (a group, by its id or title: which groups there are changes as you filter)
  let shown = $state({});
  const upTo = g => Math.max(BATCH, shown[named(g)] || saved()[named(g)] || 0);
  // The next batch, once the point after the last tile drawn comes near the screen (drawn again for each batch, so
  // one still in view after it draws the next too).
  function near(node, g) {
    const io = new IntersectionObserver(seen => {
      if (!seen.some(e => e.isIntersecting)) return;
      io.disconnect();
      shown[named(g)] = saved()[named(g)] = upTo(g) + BATCH;
    }, { rootMargin: '600px 0px' });
    io.observe(node);
    return { destroy: () => io.disconnect() };
  }
</script>

{#snippet total(t)}<p class="price-total"><span>{t.label}</span>{' '}<strong translate="no">{t.text}</strong>{#if t.none}{' '}<span class="hint">{t.none}</span>{/if}</p>{/snippet}
{#snippet tiles(g)}<div class="grid">{#each g.items.slice(0, upTo(g)) as it, j (j)}<SetItem {...it} {tr} />{/each}</div>{#if g.items.length > upTo(g)}{#key upTo(g)}<div class="more-near" aria-hidden="true" use:near={g}></div>{/key}{/if}{/snippet}
{#if wish}<div id="wishGroups">{#each groups as g, i (i)}<details class="wishgroup" data-fold="wish-{g.id}" open={g.open}><summary>{g.title}{' '}<span class="n">{g.items.length.toLocaleString()}</span></summary>{#if g.total}{@render total(g.total)}{/if}{#if g.items.length}{@render tiles(g)}{:else}<p class="none">{tr('Nothing here matches.')}</p>{/if}</details>{/each}</div>{:else}{#each groups as g, i (i)}<h3 class="setmore-h">{g.title}{' '}<span class="n">{g.items.length.toLocaleString()}</span></h3>{#if g.total}{@render total(g.total)}{/if}{@render tiles(g)}{/each}{/if}

<style>
  .more-near { height: 1px; }   /* (a point to watch, under the last tile drawn) */
</style>
