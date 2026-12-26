<script>
  // A picture in Look inside: Unity's own of a file (src), or an image itself, asked for once it's in view (ask, by
  // ui/insidelook.js; until: what to show before it's here); a file's type when there's none. onpicture says its address.
  let { src = "", ask = "", until = "", ext = "", look, onpicture = () => {} } = $props();
  let el = $state(null), got = $state("");
  const shown = $derived(src || got || until);
  $effect(() => {
    if (!src && ask && look && el) return look.watch(el, ask, url => { got = url; });
  });
  $effect(() => { onpicture(shown); });
</script>

<span class="pv" aria-hidden="true" bind:this={el}>{#if shown}<img loading="lazy" alt="" src={shown}>{:else}{ext}{/if}</span>
