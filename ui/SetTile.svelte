<script>
  // A set's (or wishlist's) tile on Sets and Wishlists. shared.js's setTileModel makes it: {id, name, lname (its name
  // in lower case, for Find), label, adult, art (SetArt's), link: {mark, text, cls} (how long its link still works,
  // or that it ran out) or null, text (what it has, in words)}. Opening and choosing it are shared.js's, by data-setopen.
  import SetArt from './SetArt.svelte';
  import SetIcon from './SetIcon.svelte';
  let { id, name, lname, label, adult = false, art, link = null, text } = $props();
</script>

<button class="slot settile{adult ? ' adult' : ''}" data-setopen={id} data-setname={lname} aria-label={label}><span class="art"><SetArt {...art} />{#if adult}<span class="adult-mark" translate="no" aria-hidden="true">18+</span>{/if}{#if link}<span class="link-mark{link.cls}" title={link.text}><SetIcon name="link" />{link.mark}</span>{/if}<i class="tick" aria-hidden="true"></i></span><span class="nm-t" translate="no">{name}</span><span class="cr">{text}</span></button>
