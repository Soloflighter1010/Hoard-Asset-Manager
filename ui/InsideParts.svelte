<script>
  // What a prefab in Look inside is made of (hoard/prefabparts.py): the things to see in it, under what they're in, each
  // with the model it's from, whether it's hidden at first, and its materials with a picture of the first image each uses.
  import InsidePicture from "./InsidePicture.svelte";
  let { of, look, tr } = $props();
  let found = $state.raw(null);
  $effect(() => {
    let here = true;
    look.prefab(of.n, of.guid).then(r => { if (here) found = r; });
    return () => { here = false; };
  });
  // Several things in words, as this language lists them.
  const listed = list => new Intl.ListFormat(document.documentElement.lang || "en", { type: "conjunction" }).format(list);
  const seen = $derived(found && found.ok ? found.data.parts.filter(p => p.part) : []);
  // What it uses that isn't in the download, counted by what it is.
  const NEEDS = { "a model": ["1 model", "{0} models"], "a prefab": ["1 prefab", "{0} prefabs"], "a prefab or a model": ["1 model or prefab", "{0} models or prefabs"], "a material": ["1 material", "{0} materials"] };
  // The sentences above the list.
  function words(d) {
    const hidden = seen.filter(p => p.hidden).length;
    if (!seen.length) return [tr("There's nothing to see in it. Prefabs like this hold things such as settings, sounds or lights.")];
    return [d.avatar && tr("It's a whole avatar."), tr(seen.length === 1 ? "It has 1 part." : "It has {0} parts.", seen.length.toLocaleString()),
      hidden && tr(hidden === 1 ? "1 is hidden at first." : "{0} are hidden at first.", hidden.toLocaleString())].filter(Boolean);
  }
  // What's missing from the download, or couldn't be read, in a sentence each.
  function wanting(d) {
    const needs = Object.entries(d.needs).filter(([k]) => NEEDS[k]).map(([k, n]) => tr(NEEDS[k][n === 1 ? 0 : 1], n.toLocaleString()));
    return [needs.length && tr("It also uses {0} that this download doesn't have.", listed(needs)),
      d.odd.length && tr("Hoard couldn't read the parts of {0}.", listed(d.odd))].filter(Boolean);
  }
</script>

<div class="parts">
{#if !found}<p class="sum" role="status">{tr("Reading it...")}</p>
{:else if !found.ok}<p class="note">{tr((found.data && found.data.error) || "That file couldn't be read.")}</p>
{:else}
  <p class="sum" role="status">{words(found.data).join(" ")}</p>
  {#each wanting(found.data) as line, i (i)}<p class="note">{line}</p>{/each}
  {#if seen.length}
    <ul>
      {#each found.data.parts as p, i (i)}
        <li style:padding-left="{p.deep * 16}px" class:group={!p.part}>
          <span class="part-nm"><span translate="no">{p.name}</span>{#if p.particles}{" "}<span class="tag">{tr("Particles")}</span>{/if}{#if p.hidden}{" "}<span class="tag">{tr("Hidden")}</span>{/if}{#if p.of}{" "}<small translate="no">{p.of}</small>{/if}</span>
          {#each p.materials as m, j (j)}<span class="mat">{#if m.images.length}<InsidePicture ask={`p:${of.n}:${m.images[0]}`} {look} />{/if}<span translate="no">{m.name}</span></span>{/each}
        </li>
      {/each}
    </ul>
    {#if found.data.more}<p class="more">{tr("And {0} more.", found.data.more.toLocaleString())}</p>{/if}
  {/if}
{/if}
</div>
