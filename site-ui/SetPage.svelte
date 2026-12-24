<script>
  // The set page (set.html): the set in the page's link shown (after its age question, for an Adult set), the form
  // that makes one (#new), or why there's nothing to show.
  import { onMount } from "svelte";
  import { SHORT, unpack, check, fromServer, ageKept, keepAge, forAge } from "./set-core.js";
  import SetView from "./SetView.svelte";
  import SetMaker from "./SetMaker.svelte";

  let page = $state("reading"), why = $state(""), againToo = $state(false);   // reading, make, age, view or problem
  let shown = $state(null);   // what's shown: {set, expires, given}
  let answered;   // the age question's answer, once it's given

  // Say why the set can't be shown (and, for one that's all for adults, offer to answer the age question again).
  function problem(text, again = false) { why = text; againToo = again; page = "problem"; }
  // Ask the viewer's age, unless it's been answered: "adult" or "minor".
  function askAge() {
    const kept = ageKept();
    if (kept) return Promise.resolve(kept);
    page = "age";
    return new Promise(resolve => { answered = resolve; });
  }
  // Keep what was answered, and carry on.
  function answer(a) { keepAge(a); answered(a); }
  // Answer the age question again: the answer forgotten, and the page read again.
  function askAgain() { keepAge(""); location.reload(); }

  // Read the set from the address (or its short link), and show it.
  async function start() {
    let code = decodeURIComponent(location.hash.slice(1)).replace(/\s+/g, ""), expires = 0;
    if (code === "new") {
      if (typeof CompressionStream !== "function") problem("This browser is too old to make a set. Use a current Chrome, Edge, Firefox or Safari.");
      else page = "make";
      return;
    }
    if (!code) { problem("This page shows a set someone shared from Hoard. Open the link they sent you: the set is in it."); return; }
    if (typeof DecompressionStream !== "function" || !(window.crypto && crypto.subtle)) {
      problem("This browser is too old to read the set. Open the link in a current Chrome, Edge, Firefox or Safari."); return;
    }
    const given = code, short = code.match(SHORT);   // (what Open in Hoard gives: a short link's own code)
    if (short) {
      const got = await fromServer(short[1], short[2]);
      if (got.why) { problem(got.why); return; }
      ({ code, expires } = got);
    }
    let set;
    try { set = check(await unpack(code)); }
    catch (e) { problem("This link's set is damaged, or the link was cut short. Ask for it again, and copy all of it."); return; }
    if (set.adult) {
      set = forAge(set, await askAge());
      if (!set.items.length) {   // under 18, and everything in it is for adults
        problem("This set is for adults: all of its products are. You said you're under 18.", true);
        return;
      }
    }
    shown = { set, expires, given };
    page = "view";
  }

  onMount(() => {
    start().catch(() => problem("This link's set is damaged, or the link was cut short. Ask for it again, and copy all of it."));
  });
</script>

{#if page === "view"}
  <SetView set={shown.set} expires={shown.expires} given={shown.given} />
{:else if page === "make"}
  <SetMaker />
{:else if page === "age"}
  <section id="setAge" class="sv sv-age" aria-labelledby="ageTitle">
    <p class="eyebrow">A set shared from Hoard</p>
    <h1 id="ageTitle">This set has products for adults</h1>
    <p class="lead">Are you 18 or older?</p>
    <p class="sv-buttons"><!-- svelte-ignore a11y_autofocus --><button class="button primary" id="ageYes" type="button" autofocus
      onclick={() => answer("adult")}>I'm 18 or older</button>
      <button class="button ghost" id="ageNo" type="button" onclick={() => answer("minor")}>I'm under 18</button></p>
    <p class="small">Under 18, the set is shown without its products for adults. Your answer, and nothing else, is
      kept in a cookie in this browser: 18 or older for a year, so you aren't asked each time; under 18 until you
      close the browser. Hoard never asks for ID.
      <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/PRIVACY.md#the-set-viewers-age-question">More in the privacy policy</a>.</p>
  </section>
{:else if page === "problem"}
  <section id="setProblem" class="sv">
    <p class="eyebrow">A set shared from Hoard</p>
    <h1>No set to show</h1>
    <p class="lead" id="setProblemWhy">{why}</p>
    {#if againToo}<p><button class="button ghost" type="button" id="ageAgain" onclick={askAgain}>Change your answer</button></p>{/if}
    <p>Hoard keeps every VRChat asset you've bought, from Booth, Gumroad, Payhip and itch.io, in one place,
      and lets you share a set of them. <a href="./">See what it does</a>.</p>
    <p><a class="button primary" href="#new">Make a set here</a></p>
  </section>
{/if}
