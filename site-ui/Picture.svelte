<script>
  // A picture from another site, as the set viewer shows one: until it has loaded and been decoded whole it's hidden
  // ("coming": a slow connection never shows half a picture), with a small throbber over what's under it (a tile's
  // letters: styles.css), and then it fades in. One that won't load is put away: drawn as an empty box of its class
  // ("none"), or with nothing at all where something's already under it (empty: true).
  let { src, alt = "", cls, empty = false } = $props();
  let state = $state("coming");   // coming, shown or failed

  // It has loaded: shown once it's decoded whole.
  function loaded(event) {
    const img = event.currentTarget, shown = () => { if (state === "coming") state = "shown"; };
    (img.decode ? img.decode() : Promise.resolve()).then(shown, shown);
  }
</script>

{#if state !== "failed"}
  <img {src} {alt} loading="lazy" decoding="async" referrerpolicy="no-referrer" class={cls} class:coming={state === "coming"}
       onload={loaded} onerror={() => (state = "failed")}>
{:else if !empty}
  <span class="{cls} none" aria-hidden="true"></span>
{/if}
