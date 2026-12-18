<script>
  // The selection bar's buttons (#bulkActs): the page's main actions (data-main, the first in gold), a button for
  // each group of the rest (data-group, which opens its menu), each off while nothing is selected; and Cancel
  // (data-pickcancel) while choosing products for a project.
  let { m, tr } = $props();
</script>

{#each m.main as b, i (i)}<button class={(b.primary ? "primary" : "ghost") + " sm"} data-main={i} disabled={m.none}>{b.label}</button>{/each
}{#each m.groups as g, i (i)}<button class="ghost sm menu-btn" data-group={g.name} aria-haspopup="menu" aria-expanded="false"
  disabled={m.none}>{g.label}</button>{/each}{#if m.cancel}<button class="ghost sm" data-pickcancel>{tr("Cancel")}</button>{/if}
