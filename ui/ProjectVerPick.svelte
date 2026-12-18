<script>
  // Which version of a package ticked in Add packages (shared.js, pjPickChanged): Newest, or one of its versions (its
  // prereleases said so), as ui/ProjectAddList.svelte draws it for one ticked before the list was drawn.
  let { m, tr } = $props();
</script>

<select class="pj-pick-ver" data-name={m.name} aria-label={tr("Version of {0}", m.label)}><option value="">{tr("Newest")}</option
>{#each m.versions as v, i (i)}<option value={v.version} selected={v.version === m.picked} translate="no">{v.version + (v.pre ? " (" + tr("prerelease") + ")" : "")}</option>{/each}</select>
