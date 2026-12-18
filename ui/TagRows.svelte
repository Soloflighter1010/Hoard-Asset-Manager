<script>
  // The tag manager's lists (Tags): your tags, with how many products each is on and Rename, Match names (or Change
  // match) and Delete; Hoard's suggestions, with Keep and Hide; and the words hidden, with Suggest again. Each button
  // by its data-tact and data-tag.
  let { m, tr } = $props();
</script>

{#if m.kind === "tags"}{#each m.rows as x, i (i)}<li><span class="tname">{x.name}</span><span class="tmeta">{x.count + (x.count === 1 ? " item" : " items")
  + (x.match ? ", including every name with “" + x.match + "”" : "")}</span><span class="tbtns"><button class="ghost sm" data-tact="rename"
  data-tag={x.name}>Rename</button><button class="ghost sm" data-tact="match" data-tag={x.name} data-match={x.match || ""}
  >{x.match ? "Change match" : "Match names"}</button><button class="ghost sm" data-tact="delete" data-tag={x.name} data-count={x.count}
  >Delete</button></span></li>{:else}<li class="none">No tags yet. Create one above, keep one of the suggestions below, or add one from a product's details.</li
  >{/each}{:else if m.kind === "sugg"}{#each m.rows as x, i (i)}<li><span class="tname">{x.name}</span><span class="tmeta">{tr(x.count === 1
  ? "in 1 name" : "in {0} names", x.count)}</span><span class="tbtns"><button class="ghost sm" data-tact="keep" data-tag={x.name}>Keep</button><button
  class="ghost sm" data-tact="hide" data-tag={x.name}>Hide</button></span></li>{:else}<li class="none">No suggestions right now.</li>{/each
}{:else}{#each m.rows as w, i (i)}<li><span class="tname">{w}</span><span class="tbtns"><button class="ghost sm" data-tact="unhide" data-tag={w}
  >Suggest again</button></span></li>{:else}<li class="none">Nothing hidden.</li>{/each}{/if}
