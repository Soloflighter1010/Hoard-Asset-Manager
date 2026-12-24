<script>
  // What Downloads' details show under the frame (HoardUI.detail): the projects it's used in and its other copies, its
  // folder's buttons, its files, what was left out, what's kept elsewhere too, its update, what it needs, its library
  // folder, your note, its type and tags, its sets, its previous versions and where it is. downloads.js's showDetail
  // makes the model; the buttons keep the data-act the page answers.
  import ProductNote from './ProductNote.svelte';
  import ProductTags from './ProductTags.svelte';
  import ProductSets from './ProductSets.svelte';
  let { m, tr = s => s } = $props();
</script>

{#if m.usedIn}<p class="also"><span translate="no">{m.usedIn}</span> <button class="linkish" data-act="projects">See Projects</button></p>{/if}
{#each m.others as o, i (i)}<p class="also"><span translate="no">{o.text}</span> <button class="linkish" data-act="goto" data-id={o.id}>View that copy</button></p>{/each}
<div class="actions"><button class="primary" data-act="open" data-path={m.folder}>Open folder</button><button class="ghost" data-act="copy">Copy path</button><button class="ghost" data-act="edit-copy">Make an editable copy</button>{#if m.manifest}<button class="ghost" data-act="manifest">Asset manifest…</button>{/if}{#if !m.local}<button class="ghost" data-act="delete-files">Delete downloaded files</button>{/if}{#if m.sets?.here}<button class="ghost" data-act="unset" data-set={m.sets.here.id} translate="no">{m.sets.here.text}</button>{/if}</div>
{#if m.local}
  {@const l = m.local}
  {#if l.gone}<p class="pj-warn">{tr("It isn't in your Local sync folder any more. It stays in Local, with its tags and its places in sets, until you remove it.")}</p>{/if}<p class="sub">{l.note ? tr("For {0}.", l.note) + ' ' : ''}{l.linked ? tr('Listed where it is. Hoard never changes anything in this folder.') : tr('A copy in Hoard, checked like your downloads.')}</p><div class="actions"><button class="ghost" data-act="local-edit">{tr("Edit...")}</button>{#if l.page}<button class="ghost" data-act="local-fill">{tr("Fill in from its page")}</button>{/if}{#if l.linked}<button class="ghost" data-act="local-rescan">Rescan</button>{/if}<button class="ghost" data-act="local-picture">{l.ownPicture ? tr("Change its picture...") : tr("Choose a picture...")}</button>{#if l.ownPicture}<button class="ghost" data-act="local-unpicture">{l.linked ? tr("Use one of its own pictures") : tr("Take the picture off")}</button>{/if}<button class="ghost" data-act="local-package">{tr("Make a Unity package")}</button><button class="ghost" data-act="local-remove">Remove from Local</button></div>
{:else}
  <!-- (a warning, not small print, beside the folder people open to change a file: edits there are lost, T-DL-1) -->
  <p class="edit-warn"><strong>Don't change the files here.</strong> Hoard keeps them as the store sent them: a
  check finds a file that was changed, and a sync or the creator's update can replace it. To change a texture or
  anything else, choose <b>Make an editable copy</b> and change the copy instead. It's yours, and Hoard never
  replaces it.</p>
{/if}
<h3>Files<span class="muted">{m.files.length} {m.files.length === 1 ? 'file' : 'files'}, {m.size}</span></h3>
<ul class="files">{#each m.files as f, i (i)}<li class={f.missing ? 'miss' : ''}><span class="fn">{f.path}{f.code ? ' ' : ''}{#if f.code}<span class="codemark" title={f.code}>{tr("Code")}</span>{/if}</span><span class="fs">{#if f.missing}{m.away ? 'Drive not connected' : 'Missing on disk'}{:else}{f.size}{/if}</span>{#if f.missing}<span></span>{:else}<span class="fb">{#if f.inside}<button class="ghost sm" data-act="inside" data-path={f.full}>Look inside</button>{/if}<button class="ghost sm" data-act="open" data-path={f.full}>Show in folder</button>{#if !m.local}<button class="ghost sm" data-act="delete-file" data-path={f.path}>Delete</button>{/if}</span>{/if}</li>{/each}</ul>
{#if m.leftOut}<h3>Left out<span class="muted">{m.leftOut.names.length} {m.leftOut.names.length === 1 ? 'file' : 'files'}</span></h3><p class="sub">Not downloaded, as you chose. Sync and updates leave them out.</p><ul class="files left-out">{#each m.leftOut.names as n, i (i)}<li><span class="fn" translate="no">{n}</span><span class="fs">Not downloaded</span><span class="fb">{#if m.leftOut.canDownload}<button class="ghost sm" data-act="get-file" data-file={n}>Download</button>{/if}</span></li>{/each}</ul>{/if}
{#if m.space}<div class="update"><strong>{m.space.head}</strong> <span class="muted-inline">({m.space.size})</span><ul>{#each m.space.others as o, i (i)}<li>{o.name} <span class="muted-inline">({o.where})</span> <button class="linkish" data-act="goto" data-id={o.id}>View</button></li>{/each}</ul></div>{/if}
{#if m.update}
  {@const u = m.update}
  {#if u.kind === 'retired'}<p class="sub retired-note">{tr("Hoard no longer checks {0} for updates or downloads its files. Download a newer version on {0} in your own browser, and add its files to Local.", m.storeName)}</p>{:else if u.kind === 'check'}<div class="update"><button class="ghost sm" data-act="check-one">Check for updates</button><span class="muted">Checks {m.storeName} for this product, without downloading anything.</span></div><div class="update"><button class="ghost sm" data-act="more">{tr("Download more of it...")}</button><span class="muted">{tr("Its files you haven't downloaded, to choose from.")}</span></div>{:else}<div class="update"><strong>Update available</strong><ul>{#each u.files as f, i (i)}<li>{f.file} <span class="muted-inline">({f.kind === 'changed' ? 'changed' : 'new'})</span></li>{/each}</ul><button class="primary sm" data-act="update-one">Update</button> <button class="ghost sm" data-act="check-one">Check again</button></div>{/if}
{/if}
{#if m.needs}
  {@const n = m.needs}
  <h3 id="needsHead">What it needs</h3>{#if n.wait}<p class="sub">{n.wait}</p>{:else if !n.tools.length && !n.products.length && !n.unknown}<p class="sub">{tr("Nothing from elsewhere. Everything it uses is included.")}</p>{:else}{#if n.tools.length || n.products.length}<ul class="needs">{#each n.tools as t, i (i)}<li><span class="nm"><span translate="no">{t.name}</span>{t.common ? ' ' : ''}{#if t.common}<span class="muted">{tr("(every VRChat project has it)")}</span>{/if}</span>{#if t.url}<a class="ghost sm" href={t.url} target="_blank" rel="noopener noreferrer">Get it</a>{:else}<span></span>{/if}</li>{/each}{#each n.products as o, i (i)}<li><span class="nm"><span translate="no">{o.name}</span> <span class="muted" translate="no">{tr("by {0}", o.creator)}</span></span><button class="ghost sm" data-act="goto" data-id={o.id}>View</button></li>{/each}</ul>{/if}{#if n.unknown}<p class="sub">{tr("It also uses files from other products, such as a base avatar or a shader.")}</p>{/if}{/if}
{/if}
{#if m.library}<h3>Library folder</h3><p class="sub">{m.library.here}</p>{#if m.library.others.length}<div class="field movefield"><select id="moveTo" aria-label="Move it to">{#each m.library.others as o, i (i)}<option value={o.value}>{o.label}</option>{/each}</select><button class="ghost sm" data-act="move">Move here</button></div>{:else}<p class="sub">Your other library folders' drives aren't connected.</p>{/if}{/if}
<ProductNote n={m.note} {tr} />
<ProductTags t={m.tags} {tr} />
{#if m.sets}<ProductSets s={m.sets} {tr} />{/if}
{#if m.previous}<h3>Previous versions<span class="muted">{m.previous.size}</span></h3><ul class="files">{#each m.previous.list as v, i (i)}<li><span class="fn"><span translate="no">{v.file}</span><br><span class="muted">{tr("Replaced {0}", v.when)}</span></span><span class="fs">{v.size}</span><button class="ghost sm" data-act="restore" data-stamp={v.stamp} data-file={v.file}>Restore</button></li>{/each}</ul><p class="sub">Restore puts it back and keeps the one it replaces here, so you can change your mind.</p>{/if}
<p class="path" id="absPath">{m.path}</p>
