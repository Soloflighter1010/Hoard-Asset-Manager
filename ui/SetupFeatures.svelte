<script>
  // The setup assistant's step for the parts of Hoard you'll use (issue #439): a preset that chooses them for you, each
  // saying what it turns on, or each part's own switch, as Settings' Features has them (ui/settings.js's FEATURES).
  // Products for adults is a choice of its own, below them: a preset doesn't change it. Nothing is saved here: the page
  // keeps what's chosen (change) and saves it as the step is left, so Settings' Features shows the same after.
  import { untrack } from 'svelte';

  let { features = [], on: initial = {}, change = () => {}, tr = s => s } = $props();
  let on = $state(untrack(() => ({ ...initial })));   // a part's key: false when it's turned off

  // The presets: the parts each turns on (the others, but Products for adults, off), in the page's language.
  const presets = () => [
    { key: 'avatar', title: tr('Avatar creator'), on: ['sets', 'wishlists', 'prices', 'projects', 'notifications'],
      about: tr('Sets and wishlists for the bases, outfits and hair you put together, with their prices, and your Unity projects.') },
    { key: 'world', title: tr('World creator'), on: ['local', 'sets', 'projects', 'notifications'],
      about: tr('Your own textures, materials and packages in Local alongside what you bought, plus sets and your Unity projects.') },
    { key: 'library', title: tr('Just my library'), on: ['notifications'],
      about: tr('Your library and downloads, with notifications. Local, sets, wishlists and Projects are off.') },
    { key: 'everything', title: tr('Everything'), on: ['local', 'sets', 'wishlists', 'prices', 'projects', 'notifications'],
      about: tr('Every part of Hoard on.') },
  ];
  // The parts a preset chooses: all but Products for adults.
  const chosen = $derived(features.filter(f => f.key !== 'adult'));
  const adult = $derived(features.find(f => f.key === 'adult'));

  // Whether a part of Hoard is on: it, and the part it's in (a feature's needs). '' (not a part's): always.
  const isOn = key => !key || (on[key] !== false && isOn(needsOf(key)));
  const needsOf = key => (features.find(f => f.key === key) || {}).needs || '';
  // Whether the parts are as a preset turns them on (so it shows as chosen).
  const matches = p => chosen.every(f => (on[f.key] !== false) === p.on.includes(f.key));

  function flip(key, value) {
    on = { ...on, [key]: value };
    change({ ...on });
  }
  function choose(p) {
    on = { ...on, ...Object.fromEntries(chosen.map(f => [f.key, p.on.includes(f.key)])) };
    change({ ...on });
  }
</script>

<div class="closepick presetpick" role="radiogroup" aria-label={tr('Presets')}>
  {#each presets() as p (p.key)}
    <label data-preset={p.key}><input type="radio" name="setupPreset" value={p.key} checked={matches(p)} onchange={() => choose(p)}>
      <span><strong>{p.title}</strong> <span class="muted">{p.about}</span></span></label>
  {/each}
</div>
<h3 class="feat-head">{tr('Or turn each part on or off')}</h3>
<div class="feat-switches" role="group" aria-label={tr('The parts of Hoard')}>
  {#each chosen as f (f.key)}
    <label class="feat-switch" class:needs={!isOn(f.needs)} data-setup-feature={f.key}>
      <span class="feat-words"><b>{tr(f.title)}</b><small>{tr(f.about)}</small></span>
      <input type="checkbox" role="switch" checked={isOn(f.key)} disabled={!isOn(f.needs)} onchange={e => flip(f.key, e.currentTarget.checked)}>
    </label>
  {/each}
</div>
{#if adult}
  <h3 class="feat-head">{tr(adult.title)}</h3>
  <div class="feat-switches">
    <label class="feat-switch" data-setup-feature="adult">
      <span class="feat-words"><b>{tr('Show products marked 18+')}</b><small>{tr(adult.about)} {tr("This is a separate choice. Presets don't change it.")}</small></span>
      <input type="checkbox" role="switch" checked={isOn('adult')} onchange={e => flip('adult', e.currentTarget.checked)}>
    </label>
  </div>
{/if}

<style>
  .presetpick label > span { display: grid; gap: 2px; }
  .feat-head { margin: 18px 0 4px; font: 700 13px var(--body); color: var(--dust); text-transform: uppercase; letter-spacing: .04em; }
  .feat-switches { display: grid; }
  .feat-switch { display: flex; align-items: center; justify-content: space-between; gap: 18px; padding: 10px 0;
    border-top: 1px solid var(--seam); cursor: pointer; }
  .feat-switch:first-child { border-top: 0; }
  .feat-words { display: grid; gap: 2px; min-width: 0; }
  .feat-words b { font: 700 14px var(--body); color: var(--bone); }
  .feat-words small { font-size: 13px; color: var(--dust); line-height: 1.45; }
  .feat-switch input { appearance: none; -webkit-appearance: none; flex: none; position: relative; width: 42px; height: 24px; margin: 0;
    border-radius: 999px; background: var(--seam); cursor: pointer; transition: background .15s; }
  .feat-switch input::after { content: ""; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%;
    background: var(--bone); transition: transform .15s; }
  .feat-switch input:checked { background: var(--gold); }
  .feat-switch input:checked::after { transform: translateX(18px); background: var(--gold-ink); }
  .feat-switch input:focus-visible { outline: 2px solid var(--gold); outline-offset: 2px; }
  .feat-switch.needs { cursor: default; }
  .feat-switch.needs input { opacity: .5; cursor: default; }
  @media (prefers-reduced-motion: reduce) { .feat-switch input, .feat-switch input::after { transition: none; } }
  :global(body.less-motion) .feat-switch input, :global(body.less-motion) .feat-switch input::after { transition: none; }
</style>
