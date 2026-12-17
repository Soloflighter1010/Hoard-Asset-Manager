<script>
  // Disk space's note (Downloads): how much room downloads take, its chips (Everything, Same file kept twice, From more
  // than one store, Not in any Unity project, Archived: each by its data-space), what it couldn't check, and, under From
  // more than one store, which copy of each product to keep (its radio buttons' data-stack, the store for every one,
  // and the button that removes the others).
  let { m, tr } = $props();
</script>

<p>{m.said + " "}<span>To free up space, choose them (tick their boxes or right-click), then move them to another library folder, archive them or delete their files.</span></p
><div class="chips">{@render chip("", "Everything", null)}{#if m.copies == null}<span class="muted">Looking for copies…</span
  >{:else}{@render chip("copies", "Same file kept twice", m.copies)}{/if}{@render chip("dupes", "From more than one store", m.dupes)}{@render
  chip("unused", "Not in any Unity project", m.unused)}{@render chip("archived", "Archived", m.archived)}</div
>{#each m.notes as n, i (i)}<p class="muted">{n.text + (n.check ? " " : "")}{#if n.check}<button class="linkish" data-checknow>Check now</button>{/if}</p>{/each
}{#if m.panel}{#if m.panel.none}<p class="muted">{tr("Nothing here is downloaded from more than one store.")}</p
  >{:else}<div class="dupes"><p>{m.panel.count + " " + tr("Choose the copy to keep. The others are removed from your library, so a sync won't download them again, and their files are deleted. You can bring one back with Restore, under Removed in the Library.")}</p
    ><div class="row"><label for="dupeStore">{tr("Keep the copy from")}</label> <select id="dupeStore"
      >{#each m.panel.stores as s, i (i)}<option value={s.value}>{s.label}</option>{/each}</select
      ><button class="ghost sm" data-dupe="apply">{tr("In every one")}</button><button class="linkish" data-dupe="none">{tr("Keep them all")}</button></div
    ><ul class="dupelist">{#each m.panel.groups as g, i (i)}<li><span class="nm"><b translate="no">{g.name}</b> <span class="muted" translate="no">{g.by}</span></span
      ><span class="opts">{#each g.opts as o, j (j)}<label><input type="radio" name={g.radio} data-stack={g.stack} value={o.value} checked={o.on}
        >{" " + o.text + (o.size == null ? "" : " ")}{#if o.twice}<span translate="no">{o.twice}</span>{" "}{/if}{#if o.size != null}<span
        class="muted">({o.size})</span>{/if}</label>{/each}</span></li>{/each}</ul
    ><button class="primary sm danger" data-dupe="go" disabled={!m.panel.going}>{m.panel.goText}</button></div>{/if}{/if}

{#snippet chip(v, label, n)}<button class="chip" data-space={v} aria-pressed={String(m.space === v)}>{label}{#if n != null}<span class="n">{n}</span>{/if}</button>{/snippet}
