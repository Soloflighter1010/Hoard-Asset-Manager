<script>
  // Projects' tabs along its top (Projects, Repositories, Backups, Unity and folders, Logs), the one shown marked.
  // tabs: [{view, label}] (label: in English, as tr takes it); current: the view shown.
  let { tabs = [], current = '', tr = s => s } = $props();
</script>

<nav class="pj-tabs" aria-label={tr('Projects')}>{#each tabs as t (t.view)}<button class="pj-tab t-{t.view}" data-pj={t.view === 'list' ? 'back' : t.view} aria-current={current === t.view ? 'page' : undefined}><span class="dot" aria-hidden="true"></span>{tr(t.label)}</button>{/each}</nav>
