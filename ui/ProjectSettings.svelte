<script>
  // Projects' Unity and folders: the Unity editors found (as ALCOM finds them), where new projects and backups go, and
  // whether prerelease packages are offered. shared.js's pjSettings makes the model; Save is shared.js's, reading the
  // fields by their ids. They hold their values as their defaults, so shared.js can tell what was typed and not saved
  // yet (it's put back when they're drawn again). editors: [{version, path}]
  import ProjectTabs from './ProjectTabs.svelte';
  let { tabs, editors = [], projects = '', backups = '', prerelease = false, tr = s => s } = $props();
</script>

<ProjectTabs {...tabs} {tr} /><h4>{tr('Unity editors')}</h4>{#if editors.length}<ul class="pj-pre">{#each editors as e, i (i)}<li translate="no"><b>Unity {e.version}</b>{' '}<span class="muted">{e.path}</span></li>{/each}</ul>{:else}<p class="none">{tr("No Unity found. Install Unity with Unity Hub (the VRChat SDK's own version is 2022.3.22f1).")}</p>{/if}<p class="hint">{tr('Found the same way ALCOM finds them: the ones Unity Hub installed or knows about.')}</p><h4>{tr('Folders')}</h4><div class="pj-field"><label for="pjProjectsFolder">{tr('New projects go in')}</label><input id="pjProjectsFolder" defaultValue={projects} translate="no"></div><div class="pj-field"><label for="pjBackupsFolder">{tr('Backups go in')}</label><input id="pjBackupsFolder" defaultValue={backups} translate="no"></div><label class="check"><input type="checkbox" id="pjPrerelease" defaultChecked={prerelease}>{' '}{tr('Offer prerelease versions of packages')}</label><div class="row"><button class="primary sm" data-pj="savesettings">{tr('Save')}</button></div><p class="hint">{tr("Kept in the Creator Companion's settings, so ALCOM and the Creator Companion use them too.")}</p>
