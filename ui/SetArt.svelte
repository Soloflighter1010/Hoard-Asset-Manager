<script>
  // A set's or product's picture on Sets and Wishlists: the one chosen (src), up to four of its products' (pics: a
  // collage), or its letters (ph: {h, t}, a hue and initials). A picture that isn't there (any more) is put right by
  // shared.js (wireSets): the letters instead, or, in a collage, nothing.
  let { src = '', pics = [], ph = null } = $props();
</script>

{#if src}<img {src} alt="" loading="lazy" decoding="async">{:else if pics.length}<span class="collage n{pics.length}">{#each pics as p, i (i)}<img src={p} alt="" loading="lazy" decoding="async">{/each}</span>{:else if ph}<span class="ph" style="--h:{ph.h}" translate="no"><b>{ph.t}</b></span>{/if}
