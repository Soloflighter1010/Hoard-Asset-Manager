<script>
  // Projects' Logs: Find, a tick for each level, Follow new entries and the logs folder, then the log's table. Its rows
  // are shared.js's (pjLogRows fills #pjLogRows, and #pjLogNone, as entries come in and as you look); shared.js's
  // pjLogs makes the model. levels: [{key, label, on}] (label: in English, as tr takes it)
  import ProjectTabs from './ProjectTabs.svelte';
  let { tabs, levels = [], follow = false, tr = s => s } = $props();
</script>

<ProjectTabs {...tabs} {tr} /><div class="pj-top pj-logtop"><input type="search" id="pjLogFind" placeholder={tr('Find in the log')} aria-label={tr('Find in the log')}><span class="pj-levels">{#each levels as l (l.key)}<label class="check lv-{l.key}"><input type="checkbox" data-pjlevel={l.key} checked={l.on}>{' '}{tr(l.label)}</label>{/each}</span><button class="ghost sm" data-pj="logfollow" aria-pressed={String(follow)}>{tr('Follow new entries')}</button><button class="ghost sm" data-pj="logfolder">{tr('Open logs folder')}</button></div><p class="hint">{tr('What Hoard has done to your projects, packages and repositories since it started, and anything that went wrong, just as ALCOM and the Creator Companion each keep a log of their own. Each time Hoard starts, it also writes these to a log in the logs folder.')}</p>
<!-- the log scrolls, so it takes the keyboard's focus too, for its arrow keys -->
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div class="pj-logbox" id="pjLogBox" tabindex="0" role="region" aria-label={tr('Logs')}><table class="pj-log"><thead><tr><th>{tr('Time')}</th><th>{tr('Level')}</th><th>{tr('Message')}</th></tr></thead><tbody id="pjLogRows"></tbody></table><p class="none" id="pjLogNone" hidden></p></div>
