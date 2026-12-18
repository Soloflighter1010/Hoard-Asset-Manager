<script>
  // A product in an open set or wishlist that the page has no tile of its own for: its picture, name, creator and
  // store, whether you own it and where to buy it when you don't, its price and Target (a wishlist's, issue #457),
  // a placeholder's Replace (with a product in the set), and Remove. shared.js's setItemModel makes it: {cls, art
  // (SetArt's), notch: {cls, s, all, style} or null, adult, name, by, store, tags (or null), href, buy (whether href
  // is a store's page, opened in your browser), placeholder: {key, options: [{key, name}]} or null, price
  // (SetPrice's) or null, target: {cls, key, title, label, text} or null, what, out: {key, title, label}}. The
  // buttons are shared.js's, by data-setx.
  import SetArt from './SetArt.svelte';
  import SetIcon from './SetIcon.svelte';
  import SetPrice from './SetPrice.svelte';
  let { cls, art, notch = null, adult = false, name, by = '', store, tags = null, href = '', buy = false, placeholder = null, price = null, target = null, what, out, tr = s => s } = $props();
</script>

{#snippet inner()}<span class="art"><SetArt {...art} />{#if notch}<i class={notch.cls} data-s={notch.s} data-all={notch.all} style={notch.style}></i>{/if}{#if adult}<span class="adult-mark" translate="no" aria-hidden="true">18+</span>{/if}</span><span class="nm-t" translate="no">{name}</span><span class="cr" translate="no">{by}{store}</span>{#if tags}<span class="tile-tags" translate="no">{#each tags as t, i (i)}<span>{t}</span>{/each}</span>{/if}{/snippet}
<div class={cls}>{#if href && buy}<a class="ext-main" {href} target="_blank" rel="noopener noreferrer">{@render inner()}</a>{:else if href}<a class="ext-main" {href}>{@render inner()}</a>{:else}<span class="ext-main">{@render inner()}</span>{/if}{#if placeholder}<span class="ext-ph"><select data-placeholdertarget aria-label={tr('Replace with a product in this set')}><option value="">{tr('Choose a product')}</option>{#each placeholder.options as o, i (i)}<option value={o.key}>{o.name}</option>{/each}</select><button class="ghost sm" data-setx="resolveplaceholder" data-key={placeholder.key}>{tr('Replace placeholder')}</button></span>{/if}{#if price}<span class="ext-price"><SetPrice {...price} />{#if target}<button class={target.cls} data-setx="target" data-key={target.key} title={target.title} aria-label={target.label}><SetIcon name="target" /><span translate="no">{target.text}</span></button>{/if}</span>{/if}<span class="ext-row"><span class="ext-what">{what}{#if href && buy}<span class="visually-hidden">{' ' + tr('(opens in your browser)')}</span>{/if}</span><button class="ext-out" data-setx="out" data-key={out.key} title={out.title} aria-label={out.label}><SetIcon name="bin" /><span>{tr('Remove')}</span></button></span></div>
