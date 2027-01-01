<script>
  // The mascot going along with you: it stands beside the page, on the side your pointer is on, runs across when you go to the
  // other, and runs along as you scroll (what it does about the page itself: mind.svelte.js). It's never in the way: where
  // there's no room beside the page it's small and peeks up from the window's edge, it steps aside for what the keyboard is
  // on, a click beside its box goes to the page, and a button sends it away for good (the footer has it back).
  import { onMount, tick, untrack } from "svelte";
  import Mascot from "./Mascot.svelte";
  import Bubble from "./Bubble.svelte";
  import { ACTS, goal, places } from "./mascot-core.js";
  import { pointer, watch } from "./pointer.js";
  import { arrive, doing, feel, mind, pet, say, setAway } from "./mind.svelte.js";
  const SIDE = "hoard-site-mascot-side", RUNS = 560, RESTS = 9000;   // which side it was on, for the next page; how fast it runs,
  // px a second; how long it stays on a side at least, so it isn't running over what you're reading time and again
  let side = "right", there = null, followTimer, runTimer, restTimer, gone = 0, last = 0, lift = 0, speed = 0, crossed = 0;
  let wide = $state(0);   // the window's width
  let here = $state(false), x = $state(0), ms = $state(0), size = $state(96), peek = $state(false), floor = $state(0);
  let running = $state(false), scrolling = $state(false), left = $state(false), ducked = $state(false), leaving = $state(false), falling = $state(false);
  let hopX = $state(), hopY = $state(), body = $state();
  const now = $derived(running || scrolling ? { pose: "run" } : doing());

  // Where the page's words are, for it to keep beside them.
  const page = () => (document.querySelector(".docs") || document.getElementById("main") || document.body).getBoundingClientRect();
  // Work out where there's room, for the window as it is.
  function measure() {
    wide = document.documentElement.clientWidth;
    const r = page();
    there = places(wide, r.left, r.right);
    size = there.size;
    peek = there.peek;
    stand();
  }
  // Stand on the footer when that's under it, never on its links.
  function stand() {
    const foot = document.querySelector(".foot"), r = foot && foot.getBoundingClientRect();
    floor = peek && r ? Math.max(0, Math.min(innerHeight - r.top, innerHeight * .6)) : 0;
  }
  // Where it should be: by the pointer, or on the side it's on while it rests from the last crossing.
  function should() {
    const to = goal(there, side, pointer.x, wide);
    return to.side !== side && Date.now() - crossed < RESTS ? goal(there, side, null, 0) : to;
  }
  // Go there, running (or it's there at once).
  function settle(run = true) {
    const to = should(), far = Math.abs(to.x - x);
    if (to.side !== side) crossed = Date.now();
    side = to.side;
    try { sessionStorage.setItem(SIDE, side); } catch (e) { /* (the next page has it on the right) */ }
    clearTimeout(runTimer);
    if (!run || far < 2) { ms = 0; x = to.x; running = false; return; }
    left = to.x < x;
    ms = Math.max(320, far / RUNS * 1000);
    running = true;
    x = to.x;
    runTimer = setTimeout(() => { running = false; }, ms);
  }
  // The pointer moved: when that leaves it on the wrong side, or a way off, it follows after a moment.
  function follow() {
    if (!here || running || leaving || mind.asleep || falling || pointer.x === null) return;
    const far = Math.abs(should().x - x);
    if (far < size) { clearTimeout(followTimer); followTimer = 0; return; }
    if (!followTimer) followTimer = setTimeout(() => { followTimer = 0; if (here && !leaving) settle(); }, 650);
  }
  // It floats up a little as the page goes down past it, and comes down when that stops.
  function float() {
    speed = (speed - lift * .09) * .8;
    lift = Math.max(-34, Math.min(0, lift + speed));
    if (hopY) hopY.style.setProperty("--lift", `${lift.toFixed(1)}px`);
    if (Math.abs(lift) > .3 || Math.abs(speed) > .3) requestAnimationFrame(float); else { floating = false; lift = 0; }
  }
  let floating = false;
  // The page scrolls: it runs along, stands on the footer, and when that stops does something about where it is.
  function scrolled() {
    const by = scrollY - last;
    last = scrollY;
    gone += Math.abs(by);
    stand();
    if (!here || leaving) return;
    if (gone > 60) scrolling = true;
    if (by > 0) { speed = Math.max(-12, speed - by * .06); if (!floating) { floating = true; requestAnimationFrame(float); } }
    clearTimeout(restTimer);
    restTimer = setTimeout(() => {   // (the page has stopped)
      scrolling = false;
      if (gone > 7000) feel({ pose: "problems", say: "Phew!" }, 1700); else arrive();
      gone = 0;
    }, 180);
  }
  // Something has the keyboard where it's standing: it goes to the other side, or ducks out of the way.
  function make_way(e) {
    ducked = false;
    if (!here || !body || hopY.contains(e.target)) return;   // (its own buttons)
    const a = e.target.getBoundingClientRect(), b = body.getBoundingClientRect();
    if (a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom) {
      ducked = peek && e.target.matches("input, textarea, select");   // (a phone's keyboard leaves no room)
      return;
    }
    const other = side === "left" ? "right" : "left";
    if (there[other]) { side = other; const to = goal(there, side, null, innerWidth); ms = 0; x = to.x; } else ducked = true;
  }
  // Jump from the heap to where it goes along (from: where it was on the heap), or back up to it.
  async function jump(from, back) {
    falling = true;
    await tick();
    const r = body.getBoundingClientRect(), dx = from.left + from.width / 2 - (r.left + r.width / 2), dy = Math.max(from.bottom, -30) - r.bottom, by = from.width / r.width;   // (from the window's top, when that's out of it)
    const time = back ? 520 : 900, way = back ? "reverse" : "normal";
    feel({ pose: "catch" }, time);
    hopX.animate([{ transform: `translateX(${dx}px)` }, { transform: "none" }], { duration: time, easing: "cubic-bezier(.3,.1,.6,1)", direction: way });
    const fall = hopY.animate([{ transform: `translateY(${dy}px) scale(${by})`, easing: "cubic-bezier(.2,.8,.5,1)" },
      { transform: `translateY(${dy - 46}px) scale(${(by * 2 + 1) / 3})`, offset: .28, easing: "cubic-bezier(.5,0,.8,.6)" },
      { transform: "none" }], { duration: time, direction: way });
    await fall.finished.catch(() => {});
    falling = false;
  }
  // Come: down from the heap, or running in from the edge of the window.
  async function come(from) {
    measure();
    last = scrollY;
    if (from) {
      settle(false);
      here = true;
      await jump(from);
      if (here) { feel({ pose: "idle", act: "land" }, ACTS.land); say("I'll come along!"); }
      return;
    }
    const to = should();
    ms = 0;
    x = to.side === "left" ? -size - 20 : wide + 20;
    here = true;
    await tick();
    body.getBoundingClientRect();   // (there first, then running)
    settle();
    setTimeout(arrive, ms);
  }
  // Go: back up on the heap, or out of the window when it's sent away.
  async function go() {
    leaving = true;
    feel({ pose: "idle", act: "wave", say: "Bye!", once: false }, 900);
    await new Promise(r => setTimeout(r, 900));
    left = side === "left";
    ms = 700;
    running = true;
    x = left ? -size - 20 : wide + 20;
    await new Promise(r => setTimeout(r, 720));
    running = leaving = here = false;
    setAway(true);
  }
  // With the heap or without it, sent away or had back: come or go.
  $effect(() => {
    const wanted = mind.comes && !mind.away && mind.heap !== "on";
    if (wanted && !here) { const from = mind.from; mind.from = null; untrack(() => come(from)); }
    else if (!wanted && here && !leaving) {
      clearTimeout(followTimer);
      followTimer = 0;
      const up = mind.heap === "on" && document.querySelector(".heap-mascot");
      if (!up) { here = false; return; }
      running = scrolling = false;
      jump(up.getBoundingClientRect(), true).then(() => { here = false; feel({ pose: "success" }, 1400); });
    }
  });
  onMount(() => {
    try { if (sessionStorage.getItem(SIDE) === "left") side = "left"; } catch (e) { /* (on the right) */ }
    const stop = watch(follow);
    // The window's another size: stand where there's room now.
    const resized = () => { if (here) { measure(); settle(false); } };
    addEventListener("scroll", scrolled, { passive: true });
    addEventListener("resize", resized);
    document.addEventListener("focusin", make_way);
    return () => {
      stop();
      removeEventListener("scroll", scrolled);
      removeEventListener("resize", resized);
      document.removeEventListener("focusin", make_way);
      for (const t of [followTimer, runTimer, restTimer]) clearTimeout(t);
    };
  });
</script>

{#if here}
  <div class="follower" class:peek={peek && floor < 8} class:ducked={ducked || (peek && scrolling)} class:moving={running || leaving || falling}
    class:by-left={x < 60} class:by-right={x > wide - size - 60}
    style="--x:{x}px;--ms:{ms}ms;--size:{size}px;--floor:{floor}px">
    <div class="follower-hop" bind:this={hopX}>
      <div class="follower-hop follower-stand" bind:this={hopY}>
        <Bubble words={mind.words} />
        <button type="button" class="follower-body" class:left={running && left} aria-label="Pet Hoard's mascot" bind:this={body} onclick={pet}>
          <Mascot doing={now} />
        </button>
        <button type="button" class="follower-away" title="Send it away" aria-label="Send the mascot away" onclick={go}>×</button>
      </div>
    </div>
  </div>
{/if}
