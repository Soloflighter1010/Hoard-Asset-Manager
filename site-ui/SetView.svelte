<script>
  // A shared set, shown (set.html): its name, note, the sharer's photos (with what's marked on them), each product with
  // where to get it, and the ways to use it in Hoard. Every value from the set is shown as text, never as markup.
  import { onMount } from "svelte";
  import { STORES, hue, initials, storesSaid, shareMessage, hoardLink, keepAge } from "./set-core.js";
  import { copyText } from "./copy.js";
  import { LOCALE, demo, shareable, tr } from "./say.js";
  import Picture from "./Picture.svelte";

  let { set, expires = 0, given } = $props();

  const link = shareable(location.href), open = $derived(hoardLink(given));
  let copied = $state(""), codeBox;
  // Show product tags (issue #469): each product's creator's tags, or the list without them (remembered here)
  let withTags = $state((() => { try { return localStorage.getItem("hoard-set-tags") === "1"; } catch (e) { return false; } })());
  const anyTags = $derived(set.items.some(i => i.tags.length));
  const until = $derived(expires ? new Date(expires * 1000).toLocaleDateString(LOCALE, { year: "numeric", month: "long", day: "numeric" }) : "");

  onMount(() => { document.title = tr("{0} · a set shared from Hoard", set.name); });

  // The tags shown, or not, as the box says, and remembered.
  function tagsChanged() {
    try { localStorage.setItem("hoard-set-tags", withTags ? "1" : "0"); } catch (e) { /* this time only */ }
  }
  // Answer the age question again: the answer forgotten, and the page read again.
  function askAgain() { keepAge(""); location.reload(); }
  // Copy the link.
  async function copyLink() { copied = await copyText(link, codeBox) ? "Copied." : "Copy it from the box."; }
  // A message to paste in a chat (issue #467): a link pasted there can't show the set's name (its key never leaves
  // this browser), so the message says it, and when a short link stops working.
  async function copyMessage(discord) {
    copied = await copyText(shareMessage(set.name, set.items.length, link, expires, discord), codeBox)
      ? (discord ? "Copied a message for Discord." : "Copied a message.") : "Copy the link from the box.";
  }
</script>

<section id="setView" class="sv" aria-labelledby="setName">
  <p class="eyebrow">A set shared from Hoard</p>
  <h1 id="setName" translate="no">{set.name}</h1>
  <p class="lead" id="setSummary">{set.items.length === 1 ? "1 product" : set.items.length + " products"}, from {storesSaid(set.items)}.</p>
  {#if set.said}
    <!-- an Adult set: what was answered, in a box that can't be missed, and a way to answer again -->
    <p class="sv-age-note" id="setAgeNote" role="status"><span class="adult-chip">18+</span><span>{set.said}</span><button
      class="button ghost" type="button" id="ageAgain" onclick={askAgain}>Change your answer</button></p>
  {/if}
  {#if set.note || set.dependencies.length}
    <div id="setNote" class="sv-note">
      {#if set.dependencies.length}
        <h3>Set dependencies</h3>
        <ul>{#each set.dependencies as d}<li>{d}</li>{/each}</ul>
      {/if}
      {#if set.note}{#each set.note.split("\n") as line}<p>{line || " "}</p>{/each}{/if}
    </div>
  {/if}
  {#if set.photos.length}
    <section id="setPhotos" class="sv-photos" aria-label="The sharer's photos">
      <h2>Photos from the sharer</h2>
      <ul>
        {#each set.photos as u, n}
          {@const alt = tr("The sharer's photo {0} of {1}", n + 1, set.photos.length)}
          {@const marked = (set.marks && set.marks.get(u)) || []}
          {#if !marked.length}
            <li><a href={u} target="_blank" rel="noopener noreferrer"><Picture src={u} {alt} cls="photo" /></a></li>
          {:else}
            <!-- a photo with what's in it marked (issue #346): a numbered mark on each product, and the same numbers listed -->
            <li class="sv-marked"><figure>
              <div class="sv-photo-pic"><Picture src={u} {alt} cls="photo" />{#each marked as m, i}
                <svelte:element this={m.item.url ? "a" : "span"} class="sv-pmark" style="left:{m.x / 10}%;top:{m.y / 10}%"
                  aria-label="{i + 1}: {m.item.name}, on {STORES[m.item.store]}" href={m.item.url || null}
                  target={m.item.url ? "_blank" : null} rel={m.item.url ? "noopener noreferrer" : null}
                  tabindex={m.item.url ? null : 0}>{i + 1}<span class="sv-pcard" aria-hidden="true">{#if m.item.picture}<Picture
                  src={m.item.picture} cls="pic" />{/if}<b>{m.item.name}</b></span></svelte:element>{/each}</div>
              <figcaption><ol class="sv-pmarks">
                {#each marked as m, i}
                  <li><span class="sv-pnum" aria-hidden="true">{i + 1}</span>{#if m.item.picture}<Picture src={m.item.picture} cls="pic" />{:else}<span
                    class="pic none" aria-hidden="true"></span>{/if}<span class="sv-text"><b translate="no">{m.item.name}</b><span
                    class="sv-by">{STORES[m.item.store]}</span></span>{#if m.item.url}<a class="button ghost" href={m.item.url}
                    target="_blank" rel="noopener noreferrer">On {STORES[m.item.store]}</a>{/if}</li>
                {/each}
              </ol></figcaption>
            </figure></li>
          {/if}
        {/each}
      </ul>
      <p class="small">Shown from the photo sites the sharer put them on.</p>
    </section>
  {/if}
  <h2>What's in it</h2>
  <label class="sv-tagsshow" hidden={!anyTags}><input type="checkbox" id="setTagsShow" bind:checked={withTags} onchange={tagsChanged}> Show product tags</label>
  <ul id="setItems" class="sv-items" class:with-tags={withTags}>
    {#each set.items as i}
      {@const store = STORES[i.store]}
      <li class="sv-item">
        <span class="art">{#if i.picture}<span class="ph under" style="--h:{hue(i.creator || i.name)}" aria-hidden="true"><b>{initials(i.name)}</b></span><Picture
          src={i.picture} cls="pic" empty />{:else}<span class="ph" style="--h:{hue(i.creator || i.name)}" aria-hidden="true"><b>{initials(i.name)}</b></span>{/if}<i
          class="notch {i.store}" aria-hidden="true"></i>{#if i.adult}<span class="adult-mark" title="For adults (18+)">18+</span>{/if}</span>
        <span class="sv-text"><b translate="no">{i.name}</b><span class="sv-by">{i.creator ? "by " + i.creator + " · " : ""}<span
          class="dot {i.store}" aria-hidden="true"></span>{store}</span>{#if i.price}<span class="sv-price"
          title="Its price when the set was shared: its store page has today's">{i.price.amount === 0 ? "Free" : i.price.text}<small>{" when shared"}</small></span>{/if}{#if i.tags.length}<ul
          class="sv-tags" aria-label="Its creator's tags">{#each i.tags as t}<li>{t}</li>{/each}</ul>{/if}</span>
        {#if i.url}<a class="button ghost" href={i.url} target="_blank" rel="noopener noreferrer">On {store}</a>{:else}<span class="sv-none">No store link</span>{/if}
      </li>
    {/each}
  </ul>
  <p class="small">Each picture comes from the product's store, and each link opens the product there. A price here
    is what the product cost when the set was shared: its store page has today's, and what's in it.</p>
  <section class="sv-get" aria-labelledby="getTitle">
    <h2 id="getTitle">Use it in Hoard</h2>
    <p>Have <a href="./#download">Hoard</a>? <strong>Open in Hoard</strong> asks it to add the set, once you say so.
      Don't have it yet? <strong>Try it in Hoard's demo</strong> adds the set to Hoard running in your browser.
      Or open <strong>Sets</strong>, choose <strong>Add a shared set</strong>, and paste this page's link. Products
      you already own show as yours, and the rest show where to buy them. Hoard for Unity can then import the
      set's products together.</p>
    <p><input id="setCode" readonly aria-label="This set's link" value={link} bind:this={codeBox}></p>
    <p class="sv-buttons">{#if open}<a class="button primary" id="setHoard" href={open}>Open in Hoard</a>{/if}
      <!-- (too long a link for Open in Hoard: copying it is the way) -->
      <button class="button {open ? 'ghost' : 'primary'}" id="setCopy" type="button" onclick={copyLink}>Copy the link</button>
      <button class="button ghost" id="setMessageDiscord" type="button" title="The set's name, its link, and when the link stops working, for Discord"
              onclick={() => copyMessage(true)}>Copy a message for Discord</button>
      <button class="button ghost" id="setMessage" type="button" title="The set's name, its link, and when the link stops working"
              onclick={() => copyMessage(false)}>Copy a message</button>
      <!-- (Try Hoard, issue #394: added there, as in Hoard) -->
      <a class="button ghost" id="setDemo" href={demo("#import=" + encodeURIComponent(given))}>Try it in Hoard's demo</a>
      <span id="setCopied" class="small" aria-live="polite">{copied}</span></p>
    {#if open}
      <p class="small" id="setHoardNote">Nothing happens? Open in Hoard needs Hoard 5.2.0 beta 11 or later: copy the
        link, and choose <strong>Add a shared set</strong> in Hoard.</p>
    {:else}
      <p class="small" id="setHoardLong">This set's link is too long for a browser to hand to Hoard: copy it,
        and choose <strong>Add a shared set</strong> in Hoard.</p>
    {/if}
  </section>
  <p class="small"><a href="#new">Make a set of your own</a>, here, without Hoard.</p>
  {#if expires}
    <!-- (a short link; a long one, as Hoard shared sets before 5.0, says the set is in it) -->
    <p class="small" id="setWhere">This short link works until {until}. Its set is kept on Hoard's share server until then,
      locked: the key that opens it is in this page's link, after the “#”, which your browser never sends anywhere, so
      neither the server nor this site can read the set.</p>
  {:else}
    <p class="small" id="setWhere">The set is stored in this page's link, after the “#”. Your browser never sends that
      part anywhere, so this site never sees the set, and Hoard keeps no copy of it.</p>
  {/if}
</section>
