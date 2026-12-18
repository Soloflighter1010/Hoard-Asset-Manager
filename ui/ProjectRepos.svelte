<script>
  // Projects' Repositories: adding one by its address (with headers for a private one), and those it has, each with
  // how many packages it holds (or what went wrong reading it), and Refresh them all. shared.js's pjRepos makes the
  // model; its buttons are shared.js's, by their data attributes. repos: [{label, url, path, error, loaded, packages, builtin}]
  import ProjectTabs from './ProjectTabs.svelte';
  let { tabs, repos = [], tr = s => s } = $props();
</script>

<ProjectTabs {...tabs} {tr} /><h4>{tr('Add a repository')}</h4><div class="pj-field"><label for="pjRepoUrl">{tr('Its address')}</label><input id="pjRepoUrl" placeholder="https://" translate="no"><button class="primary sm" data-pj="addrepo">{tr('Add')}</button></div><details class="pj-more"><summary>{tr('For a private repository')}</summary><p class="hint">{tr("Headers it asks for, one a line (Name: value). They're sent to its own address only.")}</p><textarea id="pjRepoHeaders" rows="3" translate="no"></textarea></details><h4>{tr(repos.length === 1 ? '{0} repository' : '{0} repositories', repos.length)}</h4><ul class="pj-list">{#each repos as r, i (i)}<li class="pj-row"><span class="pj-main"><b translate="no">{r.label}</b><span class="meta" translate="no">{r.url || r.path}</span>{#if r.error}<span class="pj-warn">{r.error}</span>{/if}</span><span class="pj-what">{r.loaded ? tr(r.packages === 1 ? '{0} package' : '{0} packages', r.packages) : tr('Not fetched yet')}</span><span class="pj-acts">{#if r.builtin}<span class="muted">{tr("VRChat's")}</span>{:else}<button class="ghost sm" data-pj="unrepo" data-path={r.path}>{tr('Remove')}</button>{/if}</span></li>{/each}</ul><div class="row"><button class="ghost sm" data-pj="refresh">{tr('Refresh them all')}</button></div>
