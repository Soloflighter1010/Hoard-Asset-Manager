<script>
  // A project's details (issues #246 and #444), beside the list as a product's are beside the Library: its picture
  // (ui/ProjectPicture.svelte), what it is and where, what's new, what to do, its folder and tags (changed right there),
  // and what /api/vpm/about reads once it's open: its size on disk, its packages, what Hoard put in it, and its backups.
  // shared.js's pjDetail makes the model; about(data, error) gives it what /api/vpm/about read (pjLoadAbout), so the
  // rest of the panel (a tag being typed, the folder menu) stays as it is. Its buttons keep what Projects' clicks read
  // (data-pj, and the panel's data-path), and its ids and classes.
  import ProjectPicture from './ProjectPicture.svelte';
  import ProjectChips from './ProjectChips.svelte';
  let { path, name, hue, kind, unity = '', exists = true, last = false, favorite = false, report = '', updated = 0,
        packages = 0, products = 0, folder = '', folders = [], tags = [], tag = '', opened = '', made = '', picture,
        about: read = null, aboutError = false, fmt, tr = s => s } = $props();
  // what /api/vpm/about read, once it has (or that it couldn't be read): as the panel was drawn, or as about() says since
  let got = $state(null);
  const a = $derived(got ? got.data : read), failed = $derived(got ? got.error : aboutError);
  export function about(data, error) { got = { data, error: !!error }; }

  const reading = $derived(tr('Reading...'));
  const facts = $derived([
    ['Size on disk', !a ? reading : a.size.complete ? fmt.size(a.size.total) : tr('over {0}', fmt.size(a.size.total))],
    ['Opened', opened || '—'], ['Made', made || '—'],
    ['Packages', a ? String(a.packages.length + a.own_packages) : reading], ['Backups', a ? String(a.backups.count) : reading],
    ['Source control', a ? fmt.git(a.git) : reading]]);
  // what takes its room, its packages (those with newer versions first), and what Hoard put in it from your library
  const sizes = $derived(a ? [['Assets', a.size.assets], ['Packages', a.size.packages], ["Unity's cache", a.size.cache],
                                ['Everything else', a.size.other]] : []);
  const most = $derived(a ? Math.max(1, a.size.assets, a.size.packages, a.size.cache, a.size.other) : 1);
  const shown = $derived(a ? [...a.packages.filter(x => x.latest), ...a.packages.filter(x => !x.latest)].slice(0, 12) : []);
  const put = $derived(a ? [...new Map(a.preloaded.filter(x => x.name).map(x => [x.tag_key || x.name, x])).values()].reverse() : []);
</script>

<aside class="pj-detail k-{hue}" data-path={path} data-report={report || undefined} aria-label={name}>
  <button class="win-x" data-pj="undetail" aria-label={tr('Close details')}>×</button><ProjectPicture {...picture} {tr} /><h2 class="pj-d-name" translate="no">{name}</h2>{#if last}<span class="pj-last">{tr('Last opened')}</span>{/if}<p class="pj-d-path" translate="no">{path}</p>
  <p class="pj-d-kind">{#if exists}<ProjectChips {hue} {kind} {unity} />{:else}{tr("The folder isn't there")}{/if}</p>
  <dl class="pj-facts">{#each facts as [k, v] (k)}<div><dt>{tr(k)}</dt><dd>{v}</dd></div>{/each}</dl>
  {#if packages}<p class="pj-d-new"><button class="linkish pj-up-go" data-pj="manage">{tr(packages === 1 ? '1 package has a newer version' : '{0} packages have newer versions', packages)}</button></p>{/if}
  {#if products}<p class="pj-d-new"><button class="linkish pj-up-go" data-pj="report">{tr(products === 1 ? '1 product in it has an update' : '{0} products in it have updates', products)}</button></p>{/if}
  <div class="actions">{#if exists}<button class="primary" data-pj="unity">{tr('Open in Unity')}</button><button class="ghost" data-pj="manage">{tr('Manage')}</button><button class="ghost" data-pj="folder">{tr('Show in folder')}</button>{/if}</div>
  <h3>{tr('Organise')}</h3>
  <div class="marks"><button class="ghost sm" data-pj="star" aria-pressed={String(favorite)}>{tr(favorite ? 'Favourite' : 'Make it a favourite')}</button>{#if exists}<button class="ghost sm" data-pj="backup">{tr('Back up...')}</button><button class="ghost sm" data-pj="rename">{tr('Rename...')}</button>{/if}<button class="ghost sm" data-pj="forget">{tr('Take off the list')}</button></div>
  <h3><label for="pjDFolder">{tr('Folder')}</label></h3>
  <select id="pjDFolder" class="pj-d-folder">
    <option value="" selected={!folder}>{tr('Not in a folder')}</option>
    {#each folders as f (f)}<option value={f} selected={f === folder} translate="no">{f}</option>{/each}
    <option value="+" data-new="">{tr('New folder...')}</option>
  </select>
  <h3>{tr('Tags')}</h3>
  <div class="chips">{#each tags as t, i (i)}<span class="tagpill"><button class="chip" data-pj="tagpick" data-tag={t} aria-pressed={String(tag === t)} translate="no">{t}</button><button class="untag" data-pj="untag" data-tag={t} aria-label={tr('Remove the tag {0}', t)}>×</button></span>{:else}<span class="none">{tr('No tags yet')}</span>{/each}</div>
  <div class="tagadd"><input id="pjTagInput" maxlength="40" placeholder={tr('Add a tag')} aria-label={tr('Add a tag')}><button class="ghost sm" data-pj="tagadd">{tr('Add')}</button></div>
  <div class="pj-d-about">
    {#if exists && !a}
      <p class="muted">{tr(failed ? "Its size and packages couldn't be read just now." : 'Reading its size and packages...')}</p>
    {:else if exists}
      <h3>{tr('Size on disk')}</h3>
      <ul class="pj-sizes">{#each sizes as [k, n] (k)}<li><span>{tr(k)}</span><b>{fmt.size(n)}</b><i style="--w:{(100 * n / most).toFixed(1)}%" aria-hidden="true"></i></li>{/each}</ul>
      <p class="sub">{tr("Unity's cache (Library and Temp) is rebuilt when the project is opened, so it isn't backed up.")}</p>
      <h3>{tr('Packages')}</h3>
      {#if shown.length}
        <ul class="pj-d-list">{#each shown as x, i (i)}<li><span translate="no">{x.label || x.name}</span><span class="v" translate="no">{x.version}{#if x.latest}{' '}<b class="pj-up pkg">→ {x.latest}</b>{/if}</span></li>{/each}</ul>
        {#if a.packages.length > shown.length}<p class="sub"><button class="linkish" data-pj="manage">{tr('All {0} in Manage', a.packages.length)}</button></p>{/if}
      {:else}
        <p class="none">{tr('No packages from repositories')}</p>
      {/if}
      {#if a.own_packages}<p class="sub">{tr(a.own_packages === 1 ? 'and 1 package of its own' : 'and {0} packages of its own', a.own_packages)}</p>{/if}
      <h3>{tr('From your library')}</h3>
      {#if put.length}
        <ul class="pj-d-list">{#each put.slice(0, 10) as x, i (i)}<li><span translate="no">{x.name}</span><span class="v">{fmt.day(x.when)}</span></li>{/each}</ul>
      {:else}
        <p class="none">{tr('Nothing put in by Hoard yet')}</p>
      {/if}
      {#if put.length > 10}<p class="sub">{tr('and {0} more', put.length - 10)}</p>{/if}
      {#if report}<p class="sub"><button class="linkish" data-pj="report">{tr(updated ? 'What Hoard for Unity found in it, with updates' : 'What Hoard for Unity found in it')}</button></p>{/if}
      <h3>{tr('Backups')}</h3>
      <p>{a.backups.count ? tr(a.backups.count === 1 ? '1 backup, {1}, made {2}' : '{0} backups, {1}, the newest made {2}', a.backups.count, fmt.size(a.backups.size), fmt.day(a.backups.newest)) : tr('No backups yet')}{#if a.backups.moved}{' '}{tr(a.backups.moved === 1 ? '(and 1 moved to another drive)' : '(and {0} moved to another drive)', a.backups.moved)}{/if}</p>
      <div class="marks"><button class="ghost sm" data-pj="backup">{tr('Back up...')}</button><button class="ghost sm" data-pj="backups">{tr('See backups')}</button></div>
    {/if}
  </div>
</aside>
