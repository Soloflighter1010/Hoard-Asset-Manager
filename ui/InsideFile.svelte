<script>
  // One file in Look inside's list: its tick, its picture (press it to see it larger), its name, code mark and size; and
  // for a prefab, what it's made of, read when it's asked for (InsideParts).
  import InsidePicture from "./InsidePicture.svelte";
  import InsideParts from "./InsideParts.svelte";
  let { it, look, tr, pick, code } = $props();
  let picture = $state(""), large = $state(false), parts = $state(false);
</script>

<li class="f">{@render pick(it.pick)}{#if !it.src && !it.ask}<span class="pv" aria-hidden="true">{it.ext}</span
  >{:else}<button type="button" class="pvb" disabled={!picture} aria-expanded={large} aria-label={tr("{0}, larger", it.name)} title={picture ? tr("Show it larger") : undefined}
    onclick={() => { large = !large; }}><InsidePicture src={it.src} ask={it.ask} ext={it.ext} {look} onpicture={url => { picture = url; }} /></button
  >{/if}<span class="nm"><span translate="no">{it.name}</span>{#if it.code}{" "}{@render code(it.code)}{/if}{#if it.prefab}{" "}<button type="button" class="linkish partsb"
    aria-expanded={parts} onclick={() => { parts = !parts; }}>{tr("What's in it")}</button>{/if}{#if it.where}<small translate="no">{it.where}</small>{/if}</span
  ><span class="sz">{it.size}</span>
  {#if large && picture}<div class="larger"><InsidePicture src={it.real ? "" : picture} ask={it.real} until={picture} {look} /></div>{/if}
  {#if parts}<InsideParts of={it.prefab} {look} {tr} />{/if}</li
>
