<script>
  // The files dialog's files to tick, under the kind of each (shared.js, drawFiles): ticked unless you left it out.
  let { m, tr } = $props();
</script>

{#each m.kinds as k, i (i)}<p class="files-kind">{k.label}</p>{#each k.files as f, j (j)}<label class="check"
  ><input type="checkbox" data-file={f.name} checked={f.on}>{" "}<span translate="no">{f.name}</span></label
>{/each}{/each}
