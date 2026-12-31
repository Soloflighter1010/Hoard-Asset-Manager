<script>
  // Hoard's mascot on the website: the app's own drawing (hoard:mascot, taken from hoard/web/mascot.js), doing what it's told
  // (doing: a pose, one of its moments, a face, the cat; pet) and looking at the pointer, or at a video that's playing. The
  // drawing is made once; what it does is its data-*, as in the app.
  import { onMount } from "svelte";
  import { mascotMarkup, mascotHat } from "hoard:mascot";
  import { ACTS, gaze } from "./mascot-core.js";
  import { pointer, watch } from "./pointer.js";
  import { feel, mind } from "./mind.svelte.js";
  import { motionOk } from "./confetti.js";
  let { doing } = $props();
  let box = $state(), startled = 0;
  const drawing = mascotMarkup("idle");   // (Hoard's own drawing: nothing from the page or its address is in it)

  // What it's doing, on the drawing.
  $effect(() => {
    const svg = box.firstElementChild, now = { pose: doing.pose || "idle", act: doing.act, face: doing.face, cat: doing.cat, pet: mind.pet };
    for (const [k, v] of Object.entries(now)) { if (v) svg.dataset[k] = v; else delete svg.dataset[k]; }
  });
  // Look at the pointer, or the video: its eyes and face that way, and a lean. Near, it peeks out from under its lid; something
  // rushing past makes it jump.
  function look() {
    const svg = box && box.firstElementChild;
    if (!svg || !svg.getClientRects().length) return;
    const r = svg.getBoundingClientRect(), v = mind.watching && mind.watching.getBoundingClientRect();
    const x = v ? v.left + v.width / 2 : pointer.x, y = v ? v.top + v.height / 2 : pointer.y;
    if (x === null) {   // (it's gone: look ahead)
      for (const k of ["--look-x", "--look-y", "--lean"]) svg.style.removeProperty(k);
      delete svg.dataset.near;
      return;
    }
    const dx = x - (r.left + r.width / 2), dy = y - (r.top + r.height * .6), to = gaze(dx, dy), far = Math.hypot(dx, dy);
    svg.style.setProperty("--look-x", `${to.x.toFixed(2)}px`);
    svg.style.setProperty("--look-y", `${to.y.toFixed(2)}px`);
    svg.style.setProperty("--lean", `${to.lean.toFixed(2)}deg`);
    if (!v && far < r.width * 1.5) svg.dataset.near = ""; else delete svg.dataset.near;
    if (!v && far < r.width * 1.7 && pointer.speed > 3 && !mind.mood && !mind.asleep && Date.now() - startled > 6000) {
      startled = Date.now();
      feel({ pose: "idle", act: "startle" }, ACTS.startle);
    }
  }
  $effect(() => { if (mind.watching) look(); });
  onMount(() => {
    const svg = box.firstElementChild, scheme = matchMedia("(prefers-color-scheme: light)");
    // In a light page it's the logo's yellow, never the light theme's darker gold, as in the app (mascotScheme).
    const light = () => svg.classList.toggle("hm-light", getComputedStyle(document.documentElement).colorScheme.includes("light"));
    light();
    mascotHat(svg);
    scheme.addEventListener("change", light);
    const stop = motionOk() ? watch(look) : () => {};
    return () => { stop(); scheme.removeEventListener("change", light); };
  });
</script>

<span class="mascot-drawn" bind:this={box}>{@html drawing}</span>
