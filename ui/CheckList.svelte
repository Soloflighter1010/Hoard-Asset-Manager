<script>
  // What the last check of the downloads found (issue #231), by product: each file changed or missing, with Download
  // again, Keep it as it is or Forget it, and Show in folder for a changed one (each by its data-check and data-i, the
  // file's place in what the check found); and how many more are in the check's log.
  let { m, tr } = $props();
</script>

{#if !m.groups.length}<p class="none">{tr("Nothing left to deal with.")}</p>{/if}{#each m.groups as g, i (i)}<h3><span class="dot {g.store}"></span><span
  translate="no">{g.name}</span></h3><ul>{#each g.files as f, j (j)}<li><span class="cf"><b translate="no">{f.path}</b><span class="warn">{f.changed
  ? tr("Changed after Hoard downloaded it") : tr("Missing")}</span></span><span class="acts"><button class="ghost sm" data-check="again" data-i={f.i}
  >{tr("Download again")}</button>{#if f.changed}<button class="ghost sm" data-check="keep" data-i={f.i}>{tr("Keep it as it is")}</button
  >{:else}<button class="ghost sm" data-check="forget" data-i={f.i}>{tr("Forget it")}</button>{/if}{#if f.changed}<button class="ghost sm"
  data-check="show" data-i={f.i}>{tr("Show in folder")}</button>{/if}</span></li>{/each}</ul>{/each}{#if m.more && m.groups.length}<p
  class="muted">{tr("The other {0} are listed in the check's log, in Tasks.", m.more)}</p>{/if}
