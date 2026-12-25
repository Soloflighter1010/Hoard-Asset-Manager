<script>
  // A product's details (issue #444), the same frame in the Library and Downloads: its picture (a node of products.js's
  // own, kept between redraws: issue #406), name, creator and store, what its creator's asset-manifest.json says, what's
  // wrong with it and what to do, its facts, and whether it's for adults; then the page's own part (Part, with m).
  // products.js's renderProductDetail makes the frame's model, f; its buttons keep what the pages answer (data-act,
  // data-store-link, data-adult-mark). Names, notes and paths are drawn as text.
  import InOwnHoard from './InOwnHoard.svelte';
  let { f, Part, m, tr = s => s } = $props();
  // Put the picture products.js made (or kept) in the art.
  const picture = art => { if (f.picture) art.append(f.picture); };
  // "by {0}" in the page's own word order, with the creator's name (or link) where it goes.
  const by = $derived(tr('by {0}', '\u0001').split('\u0001'));
</script>

<button class="x" data-act="close" aria-label={tr('Close details')}>×</button><div class="d-art {f.store}{f.adult ? ' adult' : ''}" title={f.blurred ? tr('Blurred: for adults. Click to show it.') : undefined} {@attach picture}></div>
<h2 class="d-name" translate="no">{f.name}</h2>
<p class="d-by" translate="no">{by[0]}{#if f.creatorUrl}<a href={f.creatorUrl} target="_blank" rel="noopener noreferrer">{f.creator}</a>{:else}{f.creator}{/if}{by.slice(1).join('')}{f.extra ? tr(', {0}', f.extra) : ''}</p>
<p class="d-store"><span class="dot {f.store}"></span>{f.storeName}{#if f.storeUrl}{' '}<a href={f.storeUrl} target="_blank" rel="noopener noreferrer" title={f.storeUrl}>{tr('Open on {0}', f.pageName)}</a>{/if}{#if f.copyUrl}{' '}<button class="linkish" type="button" data-store-link={f.copyUrl}>{tr('Copy store link')}</button>{/if}</p>
{#if f.itself}<InOwnHoard {tr} />{/if}{#if f.ready}<div class="d-ready"><p><span class="ready-chip" translate="no">Hoard ready</span> {f.ready.said}</p>{#if f.ready.needs.length}<ul class="d-needs">{#each f.ready.needs as n, i (i)}<li><span translate="no">{n.name}</span>{' '}{#if n.have === null}{:else if n.have}<span class="has">{tr('in your downloads ({0})', n.have.stores)}{' '}<button class="linkish" data-act="goto" data-id={n.have.id}>{tr('View')}</button></span>{:else}<span class="muted">{tr('not in your downloads')}</span>{/if}</li>{/each}</ul>{/if}</div>{/if}
{#if f.problems.length}<ul class="d-problems{f.changedOnly ? ' changed-only' : ''}">{#each f.problems as p, i (i)}<li><span class="problem-mark{p.changed ? ' change-mark' : ''}" aria-hidden="true"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d={p.changed ? 'M10.6 2.8 13.2 5.4 6 12.6 2.8 13.2 3.4 10zM9.2 4.2 11.8 6.8' : 'M8 2.2 14.3 13.3H1.7zM8 6.4v3.4M8 11.6v.1'}></path></svg></span>{p.advice}</li>{/each}</ul>{/if}
<div class="d-stats">{#each f.facts as [k, v], i (i)}<span><small>{tr(k)}</small><b>{v}</b></span>{/each}</div>
<p class="d-adult">{#if f.adult}<span class="adult-chip" translate="no">18+</span>{' '}{f.adult}{' '}{/if}{#if f.key}<button class="linkish" type="button" data-adult-mark={f.adult ? 'not_adult' : 'adult'} data-key={f.key}>{tr(f.adult ? "It isn't for adults" : 'Mark as 18+')}</button>{/if}</p>
<Part {m} {tr} />
