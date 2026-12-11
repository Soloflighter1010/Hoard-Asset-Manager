<script>
  // A folder in Hoard's gold (issue #424): its back with its tab, the first few of what's in it tucked in, and its front
  // with how many it holds. Projects' folder tiles (ui/FolderTile.svelte) and Local's (ui/LocalFolderTile.svelte) draw it
  // inside their own tile's picture; the button round it is what opens it. papers: up to three of what's inside, each
  // {initials, hue, src} (a project: the picture you chose for its tile, or its initials in its kind's colour, k-<hue>,
  // when it has none or it doesn't load), or {initials, h, src, adult} (a product: its picture, or its initials on its
  // creator's colour when it has none, or it doesn't load; an 18+ one's picture is blurred as on its own tile, by
  // looks.css, while 18+ pictures are). square: papers as square as pictures are.
  let { count, papers = [], square = false } = $props();
  const shown = $derived(papers.slice(0, 3));
  let failed = $state(new Set());
</script>

<span class="back"></span>
<span class="papers" class:square>
  {#each shown as p, i}
    {#if p.src && !failed.has(p.src)}
      <i class="pic" class:adult={p.adult} style:--at={i - (shown.length - 1) / 2}>
        <!-- (never dragged on its own: an image dragged out is a file, taken for one to add: looks.css's [draggable]) -->
        <img src={p.src} alt="" loading="lazy" decoding="async" draggable="false"
             onerror={() => (failed = new Set([...failed, p.src]))} />
      </i>
    {:else if p.h != null}
      <i class="own" style:--at={i - (shown.length - 1) / 2} style:--h={p.h} translate="no">{p.initials}</i>
    {:else}
      <i class="k-{p.hue}" style:--at={i - (shown.length - 1) / 2} translate="no">{p.initials}</i>
    {/if}
  {/each}
</span>
<span class="front"><span class="n">{count}</span></span>

<style>
  /* the folder's back, with its tab, and its front, in Hoard's gold; what's in it between them */
  .back { position: absolute; inset: 14% 5% 4%; border-radius: 10px; background: color-mix(in srgb, var(--gold) 62%, var(--cave)); }
  .back::before { content: ""; position: absolute; left: 0; top: -12%; width: 36%; height: 20%; border-radius: 8px 8px 0 0;
    background: inherit; }
  .papers { position: absolute; inset: 4% 8% 40%; display: flex; justify-content: center; align-items: flex-start; }
  .papers i { display: grid; place-items: center; width: 38%; aspect-ratio: 2 / 1; margin: 0 -2%; border-radius: 5px;
    font: 400 clamp(9px, 1vw, 13px) var(--display); font-style: normal; color: var(--bone);
    background: color-mix(in srgb, var(--c) 40%, var(--stone)); box-shadow: inset 0 -3px 0 var(--c), 0 2px 6px rgb(0 0 0 / .25);
    transform: translateY(calc(var(--at) * var(--at) * 9%)) rotate(calc(var(--at) * 7deg));
    transition: transform .15s ease-out, translate .15s ease-out; }
  .k-avatars { --c: var(--pj-avatars); } .k-worlds { --c: var(--pj-worlds); } .k-other { --c: var(--pj-other); }
  /* a product's picture (or its initials on its creator's colour), square, as its own tile's is */
  .papers.square i { width: 31%; aspect-ratio: 1 / 1; margin: 0 -3%; }
  .own { --c: hsl(var(--h) 45% 48%); }
  .pic { --c: var(--seam); overflow: hidden; }
  .pic img { width: 100%; height: 100%; object-fit: cover; }
  .front { position: absolute; inset: 38% 2% 0; border-radius: 10px; transform-origin: 50% 100%; transition: transform .15s ease-out;
    background: linear-gradient(color-mix(in srgb, var(--gold) 92%, #fff), var(--gold));
    box-shadow: 0 -1px 0 color-mix(in srgb, var(--gold) 60%, #fff) inset, 0 6px 14px -6px rgb(0 0 0 / .4); }
  .n { position: absolute; right: 12px; bottom: 8px; font: 400 26px/1 var(--display); color: var(--gold-ink); }
  /* pointed at, what's in it rises; something dragged over it, it opens */
  :global(button:hover) .papers i, :global(button:focus-visible) .papers i { translate: 0 -10%; }
  :global(button.drop-on) .front { transform: perspective(300px) rotateX(-16deg); }
  :global(button.drop-on) .papers i { translate: 0 -16%; }
  :global(body.less-motion) .papers i, :global(body.less-motion) .front { transition: none; }
  @media (prefers-reduced-motion: reduce) { .papers i, .front { transition: none; } }
  :global([data-style="treasure"]) .back, :global([data-style="treasure"]) .front { border-radius: 16px; }
  :global([data-style="workbench"]) .back, :global([data-style="workbench"]) .front { border-radius: 5px; }
  :global([data-style="workbench"]) .papers i { border-radius: 3px; }
</style>
