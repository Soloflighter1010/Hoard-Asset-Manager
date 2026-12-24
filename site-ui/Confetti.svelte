<script>
  // The heap's boxes falling (issue #279): every store's colour, and the gold, each at its own place, speed and spin.
  // It's shown only when motion isn't reduced (site.js), and taken away when they've fallen.
  import { untrack } from "svelte";
  let { n = 90 } = $props();
  const colours = ["booth", "gumroad", "jinxxy", "payhip", "itch"].map(s => `var(--${s})`).concat("#F0B429");
  const pieces = untrack(() => Array.from({ length: n }, (_, i) => ({ left: Math.random() * 100, colour: colours[i % colours.length],
    duration: 1.6 + Math.random() * 1.6, delay: Math.random() * 0.9, spin: Math.round(Math.random() * 1080 - 540) })));   // (once: they fall where they started)
</script>

<div class="confetti heap-confetti" aria-hidden="true">
  {#each pieces as p}<i style="left:{p.left}vw;background:{p.colour};animation-duration:{p.duration}s;animation-delay:{p.delay}s;--spin:{p.spin}deg"></i>{/each}
</div>
