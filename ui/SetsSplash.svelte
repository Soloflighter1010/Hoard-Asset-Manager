<script>
  // Sets and Wishlists' splash (6.0 beta 4's notes): over the sets area while your sets are read, then until the
  // pictures in view have come in, so a set's tiles show whole instead of one picture at a time. The mascot reads
  // beside its words (ui/MascotTeacher.svelte), with how many of the pictures in view are in. Like the window's own
  // splash, it shows only when this takes a moment (SHOW_MS: the .splash style's short delay, and its own wait with
  // Reduce motion, which turns that delay off with the fade), and it never waits longer than MOST_MS for the pictures,
  // whatever hasn't come, nor stays longer than LONGEST_MS in all (the sets not read: Hoard busy, or an error). It
  // covers only what's below the bar and the tabs (host: where the sets area starts; its page's main column, for its
  // width), so the tabs still work. ui/sets.js puts it up and takes it down: ready() once the set or the sets are
  // drawn, close() to go at once.
  import MascotTeacher from './MascotTeacher.svelte';
  import { pageZoom } from './zoom.js';
  let { title, host, watch = [], tr = s => s, done = () => {} } = $props();
  const SHOW_MS = 350, MOST_MS = 6000, LONGEST_MS = 10000;
  let place = $state(''), total = $state(0), got = $state(0), gone = $state(false), later = $state(true);
  let drawnAt = -1, frames = 0, raf = 0, timer = 0, cap = 0, showing = 0, over = false;

  // Whether motion is kept to a minimum: Hoard's own Reduce motion (body.less-motion), or the system's.
  const still = () => document.body.classList.contains('less-motion')
    || !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const seen = new Set();   // the pictures it waits for: those in view once the sets were drawn, and any drawn since

  // Whether a picture is on screen (laid out, and within the window's height).
  function inView(img) {
    const r = img.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < window.innerHeight;
  }

  // Each frame: where it goes (below the bar, over the main column), and, once the sets are drawn, the pictures in
  // view and how many are in (a picture is in once it has loaded, failed, or been taken off the page).
  function frame() {
    if (over) return;
    frames++;
    const top = host && host.isConnected ? host.getBoundingClientRect().top : 0;
    const col = host && host.parentElement ? host.parentElement.getBoundingClientRect() : { left: 0, width: window.innerWidth };
    // (measured in the window's pixels, set in the page's: at a text size but 100%, it sat beside the sets, not over them)
    const px = n => `${(n / pageZoom()).toFixed(2)}px`;
    place = `top:${px(Math.max(0, top))};left:${px(col.left)};width:${px(col.width)}`;
    if (drawnAt >= 0 && frames - drawnAt >= 2) {   // (two frames after: the tiles near the screen are drawn by then)
      for (const box of watch) if (box && !box.hidden) for (const img of box.querySelectorAll('img')) if (!seen.has(img) && inView(img)) seen.add(img);
      total = seen.size;
      got = [...seen].filter(img => img.complete || !img.isConnected).length;
      if (got >= total) { close(); return; }
    }
    raf = requestAnimationFrame(frame);
  }

  // The set (or the sets) are drawn: wait for their pictures in view, at most MOST_MS.
  export function ready() {
    if (over || drawnAt >= 0) return;
    drawnAt = frames;
    timer = setTimeout(close, MOST_MS);
  }

  // Go: fade out (at once with Reduce motion), then tell ui/sets.js, which takes it off the page.
  export function close() {
    if (over) return;
    over = true;
    cancelAnimationFrame(raf);
    clearTimeout(timer); clearTimeout(cap); clearTimeout(showing);
    gone = true;
    setTimeout(done, still() ? 0 : 350);
  }

  $effect(() => {
    raf = requestAnimationFrame(frame);
    cap = setTimeout(close, LONGEST_MS);
    showing = setTimeout(() => { later = false; }, SHOW_MS);
    return () => { over = true; cancelAnimationFrame(raf); clearTimeout(timer); clearTimeout(cap); clearTimeout(showing); };
  });
</script>

<div class="splash sets-splash{later ? ' later' : ''}{gone ? ' gone' : ''}" style={place} role="status" aria-live="polite"><div class="splash-in"
  ><MascotTeacher pose="reading" /><p>{title}</p><div class="splash-count" hidden={!total}><div class="splash-bar"><i
  style="width:{total ? Math.round(got / total * 100) : 0}%"></i></div><span class="n">{tr('Pictures: {0} of {1}', got.toLocaleString(), total.toLocaleString())}</span></div></div></div>
