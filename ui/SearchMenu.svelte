<script>
  // What the search box suggests (#qMenu): under a heading, each offer (an option, qOpt and its place, data-i, as
  // the page moves through them and picks one) with its prefixes, its words and a line under them; Nothing by that
  // name when there are none.
  let { m, tr } = $props();
</script>

{#if m.head}<p class="qmenu-h">{m.head}</p>{/if}{#each m.offers as o, i (i)}{#if o.head}<p class="qmenu-h">{o.head}</p>{/if}<div
  class="qopt" role="option" id={"qOpt" + i} aria-selected="false" data-i={i}><span class="qopt-t" translate={o.raw ? "no" : undefined}
  >{#each o.code as c, j (j)}<code>{c}</code>{" "}{/each}{o.text}</span><span class="qopt-s">{o.sub}</span></div>{/each
}{#if !m.offers.length}<p class="qmenu-none">{tr("Nothing by that name.")}</p>{/if}
