<script>
  // A product's type and tags in its details (HoardUI.detail): what it is, its tags, the tags suggested for it and its
  // creator's own, and a box to add one. shared.js's tagModel: {type: {name, first, options [{value, label, selected}]},
  // mine [{tag, pressed}], suggested, theirs, storeName, copies}.
  let { t, tr = s => s } = $props();
</script>

{#snippet chip(tag)}<button class="chip add" data-act="addtag" data-tag={tag} aria-label={tr("Add the tag {0}", tag)}>{tag}</button>{/snippet}

<h3>{tr("Product type")}</h3><div class="typepick"><select data-ptypeset aria-label={tr("What {0} is", t.type.name)}><option value="">{t.type.first}</option>{#each t.type.options as o, i (i)}<option value={o.value} selected={o.selected}>{o.label}</option>{/each}</select></div>
<h3>Tags</h3><div class="chips">{#each t.mine as m, i (i)}<span class="tagpill"><button class="chip" data-act="tag" data-tag={m.tag} aria-pressed={String(m.pressed)}>{m.tag}</button><button class="untag" data-act="untag" data-tag={m.tag} aria-label={tr("Remove the tag {0}", m.tag)}>×</button></span>{:else}<span class="none">No tags yet</span>{/each}</div>
{#if t.suggested.length}<p class="sub">Suggested for this product</p><div class="chips">{#each t.suggested as s, i (i)}{@render chip(s)}{/each}</div>{/if}
{#if t.theirs.length}<p class="sub">{tr("Its creator's tags on {0}", t.storeName)}</p><div class="chips">{#each t.theirs as s, i (i)}{@render chip(s)}{/each}</div>{/if}
<div class="tagadd"><input id="tagInput" list="tagList" maxlength="40" placeholder="Add a tag" aria-label="Add a tag"><button class="ghost sm" data-act="addtyped">Add</button></div>
{#if t.copies}<p class="sub">Tags apply to every copy of this product you own.</p>{/if}
