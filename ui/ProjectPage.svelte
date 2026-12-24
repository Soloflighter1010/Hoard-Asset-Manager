<script>
  // A project's own page in Projects (issue #444): its name, where it is, its kind and Unity, what to do with it, how
  // it's kept up to date, and its tabs: Packages (drawn here: each with its version, an update, where it comes from and
  // Remove), Add packages, From your library, What Hoard for Unity found and Source control. shared.js's pjProject makes
  // the model; a tab that isn't drawn here yet is drawn by shared.js into .pj-part once this is in place (part: true).
  // Its buttons and fields keep what Projects' clicks and changes read (data-pj, data-name, data-version, ids).
  import ProjectChips from './ProjectChips.svelte';
  let { name, path, hue, kind, unity = '', open = false, editor = false, editors = [], auto = 'off', packages = [],
        unity6 = null, repair = false, sub = 'packages', report = false, tr = s => s } = $props();
  const updates = $derived(packages.filter(x => x.latest).length);
  const subs = $derived([['packages', tr('Packages')], ['add', tr('Add packages')], ['library', tr('From your library')],
                         ...(report ? [['report', tr('What Hoard for Unity found')]] : []), ['git', tr('Source control')]]);
  const autos = $derived([['off', tr('Off')], ['packages', tr('Packages only')], ['assets', tr('Assets only')], ['both', tr('Assets and packages')]]);
</script>

<button class="linkish pj-back" data-pj="back">{tr('‹ All projects')}</button><h3 class="pj-h" translate="no">{name}</h3><p class="meta" translate="no">{path}</p>
<p class="pj-facts"><ProjectChips {hue} {kind} {unity} /></p>
{#if open}<p class="pj-warn">{tr("Unity has this project open. Close it before changing packages, so nothing it's using gets replaced underneath it.")}</p>{/if}
<div class="row">{#if editor}<button class="primary sm" data-pj="unity">{tr('Open in Unity')}</button>{:else}<span class="pj-warn">{tr("Unity {0} isn't installed. Install it with Unity Hub.", unity || '?')}</span>{#if editors.length}{' '}<select id="pjOther" aria-label={tr('Open in another version')}><option value="">{tr('Open in another version…')}</option>{#each editors as e (e.path)}<option value={e.path} translate="no">Unity {e.version}</option>{/each}</select>{/if}{/if}<button class="ghost sm" data-pj="folder">{tr('Open folder')}</button><button class="ghost sm" data-pj="backup">{tr('Back up')}</button><button class="ghost sm" data-pj="forget">{tr('Take off the list')}</button><button class="ghost sm danger" data-pj="delete">{tr('Delete from this computer...')}</button></div>
{#if unity6}<p class="hint pj-u6">{tr(unity6.beta ? "VRChat is moving to Unity 6. Its SDK for it is an open beta, so there's no hurry: Hoard can make a copy of this project to try it with." : 'VRChat is on Unity 6 now. Hoard can move this project to it.')}{' '}<button class="ghost sm" data-pj="unity6">{tr('Move to Unity 6...')}</button></p>{/if}
<div class="pj-field pj-auto"><label for="pjAutoUpdate">{tr('Keep this project up to date')}</label><select id="pjAutoUpdate">{#each autos as [value, label] (value)}<option {value} selected={auto === value}>{label}</option>{/each}</select></div>
<p class="hint">{tr("Hoard checks every hour while it's open, and waits until Unity is closed to make changes. Your own edits are kept. Earlier imports are tracked only if they match the package exactly. Results appear in Tasks.")}</p>
<nav class="pj-tabs pj-subs" aria-label={tr('This project')}>{#each subs as [k, label] (k)}<button class="pj-tab" data-pj="sub" data-sub={k} aria-current={sub === k ? 'page' : undefined}>{label}{#if k === 'packages'}{' '}<span class="n">{packages.length}</span>{/if}</button>{/each}</nav>
{#if sub === 'packages'}
  <div class="pj-part">
    {#if repair}<p class="pj-warn">{tr("Some packages aren't installed the way the project says.")}{' '}<button class="ghost sm" data-pj="repair">{tr('Put it right')}</button></p>{/if}
    {#if updates}<div class="row"><button class="ghost sm" data-pj="updateall">{tr(updates === 1 ? 'Update {0} package' : 'Update {0} packages', updates)}</button></div>{/if}
    {#if packages.length}
      <table class="pj-pk"><thead><tr><th scope="col">{tr('Package')}</th><th scope="col" class="v">{tr('Installed')}</th><th scope="col" class="v">{tr('Update')}</th><th scope="col">{tr('Comes from')}</th><th scope="col" class="v"><span class="visually-hidden">{tr('Remove')}</span></th></tr></thead><tbody>{#each packages as x (x.name)}<tr data-name={x.name}><td><b translate="no">{x.label}</b><br><span class="muted" translate="no">{x.name}</span>{#if x.own}{' '}<span class="pj-tag">{tr("The project's own")}</span>{/if}{#if x.missing}{' '}<span class="pj-tag warn">{tr('Not installed')}</span>{/if}</td><td class="v">{#if x.own || x.missing}<span translate="no">{x.version}</span>{:else}<button class="ghost sm pj-ver" data-pj="versions" data-version={x.version} aria-label={tr('{0}, version {1}: choose another version', x.label, x.version)}><span translate="no">{x.version}</span>{' '}<span aria-hidden="true">▾</span></button>{/if}</td><td class="v">{#if x.latest}<button class="ghost sm" data-pj="update" data-version={x.latest}>{tr('Update to {0}', x.latest)}</button>{/if}</td><td class="from" translate="no">{x.own ? '' : x.repo || ''}</td><td class="v">{#if !x.own}<button class="ghost sm" data-pj="remove">{tr('Remove')}</button>{/if}</td></tr>{/each}</tbody></table>
    {:else}
      <p class="none">{tr('No VPM packages in it yet. Add some in Add packages.')}</p>
    {/if}
  </div>
{:else}
  <div class="pj-part"></div>
{/if}
