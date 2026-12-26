<script>
  // A project's picture, at the top of its details: one of your choosing for its tile, or its initials in its kind's
  // colour (the details' own, .pj-detail.k-*) without one. Choose it to pick one, drop one on it, or paste one while
  // its details are open (Ctrl+V, or Cmd+V on a Mac: anywhere in Projects but a box you type in, as a Mac's web view
  // never focuses a button that's clicked); Take the picture off goes back to its initials. pick(file or null) keeps
  // it: shared.js's pjPicture, which makes it smaller, sends it in its turn (one after another: none is dropped), and
  // draws Projects again. Nothing is written in the project: Hoard keeps the picture in its own folder
  // (hoard/vpm/listing.py). say: a word to you (a toast), when what's dropped isn't a picture.
  // Without one of your own, src may be its scene as you last saw it in Unity (scene: issue #775), blurred when a product in
  // it is for adults (adult); chosen: you've chosen one, which may be gone (and can be taken off).
  let { name, initials, favorite = false, src = '', chosen = false, scene = false, adult = false, pick, say = () => {}, tr = s => s } = $props();
  let failed = $state(''), over = $state(false), busy = $state(0);
  const shown = $derived(src && failed !== src ? src : '');

  // the first picture among what's dropped or pasted, or null: an image's type, or none with a picture's name (some
  // systems give a .webp or .jfif no type); whether it is one is the picture's own to say, when it's read (pictureData)
  const pictureIn = files => [...(files || [])].find(f => f.type.startsWith('image/') ||
    (!f.type && /\.(png|jpe?g|jfif|webp|gif)$/i.test(f.name))) || null;
  async function keep(file) {
    busy++;
    try { await pick(file); } finally { busy--; }
  }
  function choose() {
    const input = Object.assign(document.createElement('input'), { type: 'file', accept: 'image/png,image/jpeg,image/webp,image/gif' });
    input.addEventListener('change', () => { if (input.files[0]) keep(input.files[0]); }, { once: true });
    input.click();
  }
  // (a file dragged in from outside the window: never a product or project dragged in Hoard, which carry no files)
  const files = e => e.dataTransfer && [...e.dataTransfer.types].includes('Files');
  function dragover(e) {
    if (!files(e)) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = 'copy';
    over = true;
  }
  function drop(e) {
    over = false;
    if (!files(e)) return;
    e.preventDefault();   // (taken here: the page's own drop, for Local or an import, lets it be: library.js, downloads.js)
    const file = pictureIn(e.dataTransfer.files);
    if (file) keep(file);
    else say(tr("Choose a PNG, JPEG or WebP picture."));
  }
  // A picture pasted while its details are open (Projects shown): never what's pasted into a box you type in, or
  // what isn't a picture (it goes where it was going).
  $effect(() => {
    function paste(e) {
      const at = e.target && e.target.closest ? e.target : document.activeElement;
      if (e.defaultPrevented || (at && at.closest && at.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"])'))) return;
      const win = document.getElementById('projectsWin');
      if (!win || win.hidden || (at && at !== document.body && at !== document.documentElement && !win.contains(at))) return;   // (in another window)
      const file = pictureIn(e.clipboardData && e.clipboardData.files);
      if (!file) return;
      e.preventDefault();
      keep(file);
    }
    document.addEventListener('paste', paste);
    return () => document.removeEventListener('paste', paste);
  });
</script>

<!-- the picture is a button: chosen, it asks for one; it takes one dropped on it (and one pasted: above) -->
<button class="pj-d-art" class:has-pic={shown} class:adult class:over class:busy aria-label={tr(shown ? "Change its picture..." : "Choose a picture...")}
        aria-busy={busy > 0} onclick={choose} ondragover={dragover} ondragleave={() => (over = false)} ondrop={drop}>
  {#if favorite}<i class="pj-fav" aria-label={tr("Favourite")}>★</i>{/if}
  {#if shown}
    <!-- (never dragged on its own: an image dragged out of the window is a file) -->
    <img src={shown} alt="" draggable="false" onerror={() => (failed = shown)} />
  {:else}
    <b translate="no">{initials}</b>
  {/if}
  <span class="pic-hint" aria-hidden="true">{tr(over ? "Drop it here for its picture" : shown ? "Change its picture..." : "Choose a picture...")}</span>
</button>
<div class="pic-acts">
  <!-- (offered while it has one noted, though it couldn't be shown this time: the way to take it off) -->
  {#if chosen}<button class="ghost sm" onclick={() => keep(null)} disabled={busy > 0}>{tr("Take the picture off")}</button>{/if}
  <span class="or">{#if shown && scene}{tr("Its scene, as you last saw it in Unity.")}{" "}{/if}{tr("Choose its picture, or drop or paste one on it.")}</span>
</div>

<style>
  /* (.pj-d-art's own look is looks.css's: its kind's colour, and its initials) */
  .pj-d-art { width: 100%; padding: 0; border: 0; overflow: hidden; color: inherit; font: inherit; cursor: pointer; }
  .pj-d-art:focus-visible { outline: 3px solid var(--gold); outline-offset: 2px; }
  img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  /* a picture keeps its kind's colour along its foot, as its initials do */
  .has-pic::after { content: ""; position: absolute; inset: auto 0 0; height: 6px; background: var(--c, var(--seam)); }
  .pj-fav { z-index: 1; text-shadow: 0 1px 3px rgb(0 0 0 / .6); }
  .over { outline: 3px dashed var(--gold); outline-offset: 2px; }
  .busy { opacity: .6; cursor: progress; }
  /* what choosing it does, over it while it's pointed at or focused, and while a picture is dragged over it */
  .pic-hint { position: absolute; inset: 0; z-index: 2; display: grid; place-items: center; padding: 12px; text-align: center;
    font: 700 15px var(--body); color: #F4EDE3; background: rgb(20 16 12 / .6); opacity: 0; transition: opacity .12s; }
  .pj-d-art:hover .pic-hint, .pj-d-art:focus-visible .pic-hint, .over .pic-hint { opacity: 1; }
  :global(body.less-motion) .pic-hint { transition: none; }
  .pic-acts { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; margin: 10px 0 0; }
  .or { font-size: 12.5px; color: var(--dust); }
</style>
