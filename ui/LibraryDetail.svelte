<script>
  // What Library's details show under the frame (HoardUI.detail): its other copies, the one thing to do, where its
  // files are, its store's pages, Organise, your note, its type and tags, its sets and its files. library.js's
  // showDetail makes the model; the buttons keep the data-act the page answers.
  import ProductNote from './ProductNote.svelte';
  import ProductTags from './ProductTags.svelte';
  import ProductSets from './ProductSets.svelte';
  let { m, tr = s => s } = $props();
</script>

{#snippet outside(l)}<a class={l.primary ? 'primary' : 'ghost'} href={l.href} target="_blank" rel="noopener noreferrer">{l.text}<span class="visually-hidden">{' '}(opens in your browser)</span></a>{/snippet}

{#if m.alsoIn}<p class="note">You also own this on {m.alsoIn}. <button class="linkish" data-act="others">Show all copies</button></p>{/if}
{#if m.stack}<p class="note">{#if m.stack.apart}{tr("You said this isn't a copy of anything, so it's shown on its own.")} <button class="linkish" data-act="apart" data-on="false">{tr("Show it with its copies again")}</button>{:else}{tr("Shown with its copies, because they have {0}.", m.stack.why)} <button class="linkish" data-act="apart" data-on="true">{tr("Not a copy")}</button>{/if}</p>{/if}
<div class="actions">{#if m.main.kind === 'disk'}<a class="primary" href="/downloads#open={m.main.id}">Show in Downloads</a>{#if m.main.update}<a class="ghost" href="/downloads#view=updates&open={m.main.id}">See the update</a>{/if}{:else if m.main.kind === 'download'}<button class="primary" data-act="download">Download</button>{:else if m.main.kind === 'page'}{@render outside({ primary: true, href: m.main.href, text: 'Open on ' + m.store })}{/if}</div>
<p class="copy">{#if m.copy.kind === 'disk'}<span class="ondisk">On disk{m.copy.update ? ', with an update' : ''}</span>{:else if m.copy.kind === 'download'}<span class="muted">Not downloaded yet. When it is, Hoard keeps the copy in your downloads folder.</span>{:else if m.copy.kind === 'retired'}<span class="muted">{tr("Hoard no longer reads or downloads from {0}. Download it on {0} in your own browser, and add its files to Local.", m.store)}</span>{:else}<span class="muted">Hoard lists what you own on {m.store} but doesn't download it. Get the files from {m.store}.</span>{/if}</p>
{#if m.shop}<p class="note">{#if m.shop.added}{tr("{0} is in your Payhip shops now. Refresh Payhip to open this from here.", m.shop.host)}{:else}{tr("This is from {0}, a Payhip shop on its own address that isn't in your Payhip shops, so Hoard doesn't open its links.", m.shop.host)} <button class="linkish" data-act="add-shop">{tr("Add this shop")}</button>{/if}</p>{/if}
{#if m.links.length}<div class="actions links">{#each m.links as l, i (i)}{@render outside(l)}{/each}</div>{/if}
<h3>Organise</h3><div class="marks">{#if m.sets?.here}<button class="ghost sm" data-act="unset" data-set={m.sets.here.id} translate="no">{m.sets.here.text}</button>{/if}{#each m.marks as b, i (i)}<button class="ghost sm" data-act={b.act} data-kind={b.kind} data-on={b.on}>{b.text}</button>{/each}</div>
<ProductNote n={m.note} {tr} />
<ProductTags t={m.tags} {tr} />
{#if m.sets}<ProductSets s={m.sets} {tr} />{/if}
{#if m.files}<h3>Files</h3><ul class="files">{#each m.files as f, i (i)}<li><span class="fn">{f.name}</span><a class="ghost sm" href={f.href} target="_blank" rel="noopener noreferrer">Download</a></li>{/each}</ul>{/if}
