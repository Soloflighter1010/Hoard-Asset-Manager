<script>
  // A set's or product's picture on Sets and Wishlists: the one chosen (src), up to four of its products' (pics: a
  // collage), or its letters (ph: {h, t}, a hue and initials). A picture that isn't there (any more) is put right by
  // shared.js (wireSets): the letters instead, or, in a collage, nothing. While a picture loads, its letters show under
  // it (ph is given with a picture too), with a small throbber, and the picture fades in over them once it's there.
  let { src = '', pics = [], ph = null } = $props();
  let coming = $state(0);   // how many of its pictures are still loading

  // A picture to wait for (an action on each <img>): counted until it has loaded or failed, and hidden meanwhile (its
  // letters show through); one already there isn't waited for.
  function waitFor(img) {
    let waiting = false;
    // It has loaded, or failed (wireSets puts its letters in): no longer waited for.
    const done = () => {
      if (!waiting) return;
      waiting = false;
      coming = Math.max(0, coming - 1);
      img.classList.remove('coming');
    };
    if (!img.complete) {
      waiting = true;
      coming++;
      img.classList.add('coming');
      img.addEventListener('load', done);
      img.addEventListener('error', done);
    }
    return { destroy() { done(); img.removeEventListener('load', done); img.removeEventListener('error', done); } };
  }
</script>

{#snippet letters(under)}<span class={under ? 'ph under' : 'ph'} style="--h:{ph.h}" translate="no" aria-hidden={under ? 'true' : undefined}><b>{ph.t}</b></span>{/snippet}
{#if src}{#if ph}{@render letters(true)}{/if}<img {src} alt="" loading="lazy" decoding="async" use:waitFor>{:else if pics.length}{#if ph}{@render letters(true)}{/if}<span class="collage n{pics.length}">{#each pics as p, i (i)}<img src={p} alt="" loading="lazy" decoding="async" use:waitFor>{/each}</span>{:else if ph}{@render letters(false)}{/if}{#if coming}<i class="pic-throbber" aria-hidden="true"></i>{/if}
