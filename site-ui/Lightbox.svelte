<script>
  // A screenshot, clicked, opens bigger over the page: its full size (in the light or dark it's shown in), its caption,
  // and the page's other screenshots before and after it (the arrow keys, or the buttons). Escape, the close button or
  // a click beside it closes it, and the keyboard goes back to the screenshot it opened from.
  import { tr } from "./say.js";
  let { shots } = $props();
  let box, closer, at = $state(0), open = $state(false), from = null;
  const img = $derived(shots[at]);

  // its full-size picture (the page shows a smaller copy): the same name without its width
  const full = i => (i.currentSrc || i.src).replace(/-(800|1200)\.webp$/, ".webp");
  // Show the nth screenshot (going round from the last to the first).
  const show = n => { at = (n + shots.length) % shots.length; };
  // The lightbox opened on the nth screenshot, the keyboard on its close button.
  function openAt(n) { from = shots[n]; show(n); open = true; box.showModal(); closer.focus(); }
  // Its caption: the page's own words for the screenshot, as they are (copied from the page, never from text).
  function caption(node, i) {
    // Put a screenshot's caption's words in the lightbox's caption.
    const fill = shot => {
      const words = shot && shot.closest("figure") && shot.closest("figure").querySelector("figcaption");
      node.replaceChildren(...(words ? [...words.childNodes].map(c => c.cloneNode(true)) : []));
    };
    fill(i);
    return { update: fill };
  }
  // Each screenshot opens it, by a click or the keyboard.
  $effect(() => {
    const off = shots.map((i, n) => {
      i.dataset.lightbox = "";
      i.tabIndex = 0;
      i.setAttribute("role", "button");
      i.setAttribute("aria-label", tr("See it bigger: {0}", i.alt));
      // Opened by a click.
      const click = () => openAt(n);
      // Opened by Enter or Space.
      const key = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openAt(n); } };
      i.addEventListener("click", click);
      i.addEventListener("keydown", key);
      return () => { i.removeEventListener("click", click); i.removeEventListener("keydown", key); };
    });
    return () => off.forEach(f => f());
  });
  // The arrow keys go to the one before and the next.
  function keys(e) {
    if (e.key === "ArrowLeft") { e.preventDefault(); show(at - 1); }
    else if (e.key === "ArrowRight") { e.preventDefault(); show(at + 1); }
  }
  // Closed: the keyboard goes back to where it was.
  function closed() { open = false; if (from) from.focus(); }
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog class="lightbox" aria-label="Screenshot" bind:this={box} onkeydown={keys} onclose={closed}
        onclick={e => { if (e.target === box || e.target.localName === "figure") box.close(); }}>
  <p class="lb-count">{at + 1} of {shots.length}</p>
  <figure>{#if open}<img src={full(img)} alt={img.alt}>{/if}<figcaption use:caption={img}></figcaption></figure>
  <button class="lb-prev" type="button" aria-label="The one before" hidden={shots.length < 2} onclick={() => show(at - 1)}>‹</button>
  <button class="lb-next" type="button" aria-label="The next one" hidden={shots.length < 2} onclick={() => show(at + 1)}>›</button>
  <button class="lb-close" type="button" aria-label="Close" bind:this={closer} onclick={() => box.close()}>×</button>
</dialog>
