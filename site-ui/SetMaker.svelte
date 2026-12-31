<script>
  // Make a set here, without Hoard (set.html#new, issue #379): a name, a note, and products by their store links,
  // packed as Hoard packs a set into a link whose set is after the "#" (set-core.js: madeSet, pack). Nothing is sent
  // anywhere or kept, and nothing about who made it.
  import { onMount, tick } from "svelte";
  import { STORES, MAX_CODE, MAKE_MAX, text, fromLink, pack, madeSet, hoardLink } from "./set-core.js";
  import { copyText } from "./copy.js";
  import { demo, shareable, tr } from "./say.js";

  let name = $state(""), note = $state(""), links = $state(""), said = $state("");
  let made = $state([]);   // the set being made: its products, in order
  let shared = $state(null), copied = $state("");   // its link, once shared: {link, code}
  let nameBox, linkBox = $state();   // (the link's box comes and goes with the link)
  // Share can be chosen once the set has a name and a product with one.
  const canShare = $derived(!!text(name, 60) && made.some(p => text(p.name, 300)));

  onMount(() => { document.title = tr("Make a set · Hoard"); nameBox.focus(); });

  // Anything changed: the link shown for it no longer is the set's.
  function changed() { shared = null; }
  // Add the pasted links' products, saying which links aren't products' pages.
  function addLinks() {
    const bad = [];
    let added = 0;
    for (const line of links.split(/\s+/).filter(Boolean)) {
      const p = fromLink(line);
      if (!p) { bad.push(line.slice(0, 80)); continue; }
      if (made.some(x => x.url === p.url)) continue;
      if (made.length >= MAKE_MAX) { bad.push(line.slice(0, 80) + " (a set holds " + MAKE_MAX + " here)"); continue; }
      made.push({ ...p, adult: false });
      added++;
    }
    links = bad.join("\n");
    said = (added ? (added === 1 ? "Added 1 product." : `Added ${added} products.`) : "") +
      (bad.length ? (added ? " " : "") + (bad.length === 1 ? "1 link isn't" : bad.length + " links aren't") +
        " a product's page on Booth, Gumroad, Jinxxy, Payhip or itch.io: it's left in the box." : "");
    changed();
  }
  // Pack the set into its link, and show it.
  async function share() {
    let code;
    try { code = await pack(madeSet(name, note, made)); }
    catch (e) { said = "This browser can't pack the set. Use a current Chrome, Edge, Firefox or Safari."; return; }
    if (code.length > MAX_CODE) { said = "That's too much for one link: take some products out."; return; }
    shared = { link: shareable(location.origin + location.pathname) + "#" + code, code };
    copied = "";
    await tick();
    linkBox.focus();
    linkBox.select();
  }
  // Copy the set's link.
  async function copyLink() { copied = await copyText(shared.link, linkBox) ? "Copied." : "Copy it from the box."; }
</script>

<section id="new" class="sv sv-make" aria-labelledby="makeTitle">
  <p class="eyebrow">Make a set</p>
  <h1 id="makeTitle">Make a set to share</h1>
  <p class="lead">Put VRChat assets from Booth, Gumroad, Jinxxy, Payhip and itch.io together, and share them with
    one link. You don't need Hoard to make one, or to open one.</p>
  <div class="sv-form">
    <label for="makeName">Its name</label>
    <input id="makeName" maxlength="60" autocomplete="off" spellcheck="false" placeholder="Winter outfit for Rusk"
           bind:value={name} bind:this={nameBox} oninput={changed}>
    <label for="makeNote">A note <span class="small">(if you like)</span></label>
    <textarea id="makeNote" rows="3" maxlength="1000" bind:value={note} oninput={changed}></textarea>
    <label for="makeLinks">Products' links, one a line</label>
    <textarea id="makeLinks" rows="4" spellcheck="false" placeholder="https://booth.pm/en/items/..." bind:value={links}></textarea>
    <p class="sv-buttons"><button class="button ghost" id="makeAdd" type="button" onclick={addLinks}>Add them</button>
      <span id="makeSaid" class="small" role="status">{said}</span></p>
    <p class="small">Each product starts with what its link says: type its name and creator if you like.</p>
    <ol id="makeItems" class="sv-make-items">
      {#each made as p, n (p.url)}
        <li class="sv-make-item">
          <span class="dot {p.store}" aria-hidden="true"></span>
          <span class="sv-make-fields">
            <input maxlength="300" aria-label="Name of product {n + 1}" spellcheck="false" bind:value={p.name} oninput={changed}>
            <input maxlength="200" aria-label="Creator of product {n + 1}" placeholder="Its creator" spellcheck="false"
                   bind:value={p.creator} oninput={changed}>
            <a href={p.url} target="_blank" rel="noopener noreferrer" class="small">{STORES[p.store]}: {p.url.replace(/^https:\/\//, "")}</a>
          </span>
          <label class="sv-check"><input type="checkbox" bind:checked={p.adult} onchange={changed}>18+</label>
          <button class="button ghost" type="button" aria-label="Take out product {n + 1}"
                  onclick={() => { made.splice(n, 1); changed(); }}>Take out</button>
        </li>
      {/each}
    </ol>
    <p class="small" id="makeAdultNote">Tick <strong>18+</strong> on a product for adults: whoever opens the set is
      asked their age first, and under 18 it isn't shown.</p>
    <p class="sv-buttons"><button class="button primary" id="makeShare" type="button" disabled={!canShare} onclick={share}>Share</button></p>
  </div>
  <aside class="sv-hoard" id="makeWithHoard" aria-labelledby="withHoardTitle">
    <h2 id="withHoardTitle">Hoard fills in the rest</h2>
    <p>A web page can't read the stores' own pages, since they don't let other sites read them. That's why each
      product here is only what its link says. Hoard reads them for you:</p>
    <ul>
      <li><strong>Each product's name, picture, creator and price</strong>, from your library, or from its store
        for one you don't own yet.</li>
      <li><strong>A short link</strong> of about 70 characters, easy to pass around, instead of one that holds the
        whole set.</li>
      <li><strong>What you own, marked as yours</strong>: Hoard knows your library on Booth, Gumroad, Payhip
        and itch.io, and says where to buy the rest.</li>
      <li><strong>The whole set in Unity</strong>: Hoard for Unity puts a set's products in a project
        together.</li>
    </ul>
    <p class="sv-buttons"><a class="button primary" href="./#download">Download Hoard, free</a>
      <a class="button ghost" href="./">See what it does</a></p>
    <p class="small">For Windows, macOS and Linux. Free, open source, and it runs only on your computer.</p>
  </aside>
  {#if shared}
    {@const open = hoardLink(shared.code)}
    <section id="makeShared" class="sv-get" aria-labelledby="sharedTitle">
      <h2 id="sharedTitle">Its link</h2>
      <p><input id="makeLink" readonly aria-label="The set's link" value={shared.link} bind:this={linkBox}></p>
      <p class="sv-buttons"><button class="button primary" id="makeCopy" type="button" onclick={copyLink}>Copy the link</button>
        {#if open}<a class="button ghost" id="makeHoard" href={open}>Open in Hoard</a>{/if}
        <a class="button ghost" id="makeOpen" href={"#" + shared.code}>Open it</a>
        <a class="button ghost" id="makeDemo" href={demo("#import=" + encodeURIComponent(shared.code))}>Try it in Hoard's demo</a>
        <span id="makeCopied" class="small" aria-live="polite">{copied}</span></p>
      {#if !open}
        <p class="small" id="makeHoardNote">This set's link is too long for a browser to hand to Hoard: copy it,
          and choose <strong>Add a shared set</strong> in Hoard.</p>
      {/if}
      <p class="small">The set is in the link itself, after the “#”, which your browser never sends anywhere: nothing
        is stored, and nothing about who made it. In Hoard, choose <strong>Add a shared set</strong> in
        <strong>Sets</strong> and paste the link to keep it there.</p>
      <p class="sv-nudge">A long link? <a href="./#download">Hoard</a> makes a short one, with each product's picture
        and price filled in.</p>
    </section>
  {/if}
</section>
