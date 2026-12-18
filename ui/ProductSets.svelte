<script>
  // The sets a product is in, in its details, and Add it to one (HoardUI.detail). shared.js's setsModel:
  // {mine [{id, name}], options [{value, label, own}]} (own: a set's own name, not translated).
  let { s, tr = x => x } = $props();
</script>

<h3>Sets</h3><div class="chips">{#each s.mine as m, i (i)}<span class="tagpill"><button class="chip" data-act="showset" data-set={m.id} translate="no">{m.name}</button><button class="untag" data-act="unset" data-set={m.id} aria-label={tr("Take it out of {0}", m.name)}>×</button></span>{:else}<span class="none">{tr("In no set yet")}</span>{/each}</div>
<div class="tagadd"><select id="setPick" aria-label="Set to add it to">{#each s.options as o, i (i)}<option value={o.value} translate={o.own ? 'no' : undefined}>{o.label}</option>{/each}</select><button class="ghost sm" data-act="toset">Add</button></div>
