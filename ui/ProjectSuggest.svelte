<script>
  // New project's packages that what you're putting in needs (lilToon, Modular Avatar...: shared.js, pjSuggest), each
  // to add with a click.
  let { m, tr } = $props();
</script>

<p class="hint">{tr("What you're putting in needs these:")}</p><div class="pj-chips">{#each m.found as s, i (i)}<button class="chip pj-sugg" data-pj="sugg"
  data-name={s.package} data-repo={s.repo} data-added={String(s.added)} translate="no">{s.package}</button>{/each}</div>
