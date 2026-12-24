<script>
  // Mix and match's slot machine (ui/MixMatch.svelte's other way to show its picks): a reel for the avatar and one for
  // each kind that goes with it, which spin past products you own and land on what's picked (ui/mix.js's roll, made
  // when the lever's pulled, so Make a set of them takes what the reels land on). Each reel has Hold (the list's
  // Keep); keys 1 to 4 do the same. The lights chase while it spins and flash for a prize (ui/mix.js's prize: two,
  // three or all by one creator, or a lucky fit), and it plays its own sounds (ui/slotsound.js), with a button to mute
  // them. With Reduce motion (Hoard's setting, or the computer's own) the reels don't run: each shows where it landed.
  import { untrack, tick } from 'svelte';
  import { strip, prize, withLetters, pictureOrLetters } from './mix.js';
  import { sounds, muted, setMuted } from './slotsound.js';
  let { pools, picks, held, fit, art, letters = null, label, tr, next, onhold } = $props();

  const BULBS = Array.from({ length: 16 }, (_, n) => n);
  // Where a reel's picks come from, by its slot.
  const poolOf = slot => slot === 'avatar' ? pools.avatars : (pools.slots.find(s => s.type === slot) || { items: [] }).items;
  // The product picked for a slot (null when there was nothing left to pick).
  const itemOf = (list, slot) => (list.find(p => p.slot === slot) || {}).item || null;
  // One of a pool at random, not this one where there's another: what shows above and below the line.
  function peek(pool, not) {
    const others = pool.filter(a => a !== not);
    const from = others.length ? others : pool;
    return from.length ? from[Math.floor(Math.random() * from.length)] : null;
  }
  // Whether the reels should keep still: Hoard's Reduce motion, or the computer's own setting for less motion.
  const calm = () => document.body.classList.contains('less-motion') || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const wait = ms => new Promise(done => setTimeout(done, ms));

  // What the plates under the reels say: the picks the reels last landed on.
  let shown = $state(untrack(() => picks));
  // Each reel: its slot, and the products on its strip; the one on the line is cells[1].
  let reels = $state(untrack(() => ['avatar', ...pools.slots.map(s => s.type)].map(slot => {
    const item = itemOf(picks, slot), pool = poolOf(slot);
    return { slot, cells: [peek(pool, item), item, peek(pool, item)], flash: false };
  })));
  let spinning = $state(false), pulled = $state(false), sound = $state(!muted());
  let win = $state({ kind: '' }), spins = $state(0), wins = $state(0), said = $state('');
  let message = $state(untrack(() => tr("Pull the lever, or press Spin.")));
  const strips = [];

  // What a prize says.
  function words(p) {
    if (p.kind === 'jackpot') return tr("Jackpot! Everything is by {0}.", p.creator);
    if (p.kind === 'three') return tr("Three by {0}!", p.creator);
    if (p.kind === 'fit') return tr("Lucky fit! Everything shares a tag with the avatar.");
    if (p.kind === 'pair') return tr("A pair by {0}!", p.creator);
    return tr("Here's your outfit.");
  }

  // Hold a reel, or let it go (the same as Keep in the list).
  function hold(slot) {
    const on = !held.includes(slot);
    onhold(slot, on);
    sounds.hold(on);
  }

  // Run reel i's strip from the line's product to the last but one, in dur ms: fast, then slowing, a little past
  // where it stops and back. A tick as each product passes; a clunk as it stops.
  function run(i, dur) {
    return new Promise(done => {
      const el = strips[i], far = reels[i].cells.length - 2;
      const h = el?.firstElementChild?.offsetHeight || 84;
      const start = performance.now();
      let passed = 1, was = 1;
      const frame = now => {
        if (!el || !el.isConnected) { done(); return; }   // (the window was closed while it ran)
        const t = Math.min(1, (now - start) / dur);
        let at = 1 + (far - 1) * (1 - Math.pow(1 - t, 3.2));
        if (t > 0.86) at += 0.16 * Math.sin(Math.PI * (t - 0.86) / 0.14);
        const speed = Math.abs(at - was);
        was = at;
        el.style.transform = `translateY(${(1 - at) * h}px)`;
        el.style.filter = speed > 0.2 ? `blur(${Math.min(3, speed * 5).toFixed(1)}px)` : '';
        if (Math.floor(at) !== passed) { passed = Math.floor(at); sounds.tick(); }
        if (t < 1) { requestAnimationFrame(frame); return; }
        el.style.filter = '';
        land(i);
        done();
      };
      requestAnimationFrame(frame);
    });
  }
  // A reel stopped: its clunk, and its window lights up for a moment.
  function land(i) {
    sounds.stop(i);
    reels[i].flash = true;
    setTimeout(() => { if (reels[i]) reels[i].flash = false; }, 450);
  }

  // Pull the lever: the picks not held are picked again (next(), Mix and match's own), and the reels not held spin to
  // them, one stopping after another. Says what it won when the last one stops.
  export async function spin() {
    if (spinning) return;
    const before = shown, now = next(), still = calm();
    spinning = true; win = { kind: '' }; said = ''; message = tr("Spinning…");
    pulled = true;
    setTimeout(() => { pulled = false; }, 420);
    sounds.lever();
    let order = 0;
    const goes = reels.map(r => !held.includes(r.slot));   // (a held reel stays where it is)
    reels = reels.map((r, i) => {
      const to = itemOf(now.picks, r.slot), pool = poolOf(r.slot);
      if (!goes[i]) return { ...r, cells: [r.cells[0], to, r.cells[2]] };
      if (still) return { ...r, cells: [peek(pool, to), to, peek(pool, to)] };
      const path = strip(pool, itemOf(before, r.slot), to, 14 + 5 * order++);
      if (path.length > 3) path[1] = r.cells[2];   // (what showed under the line comes up first)
      return { ...r, cells: [r.cells[0], ...path, peek(pool, to)] };
    });
    await tick();
    await wait(still ? 120 : 280);
    const runs = [];
    let n = 0;
    reels.forEach((r, i) => {
      if (!goes[i]) return;
      const at = n++;
      runs.push(still ? wait(220 * at).then(() => land(i)) : run(i, 950 + 430 * at));
    });
    await Promise.all(runs);
    // the strips come back to three products each: what's above the line, on it, and below it
    reels = reels.map(r => ({ ...r, cells: r.cells.length > 3 ? r.cells.slice(-3) : r.cells }));
    await tick();
    for (const el of strips) if (el) el.style.transform = '';
    shown = now.picks;
    spins++;
    win = prize(now.picks, { fit });
    if (win.kind) wins++;
    message = words(win);
    said = now.picks.map(p => `${label(p.slot)}: ${p.item.name}`).join(', ') + '. ' + message;
    spinning = false;
    sounds.win(win.kind);
  }

  // Sound on or off (remembered in this browser).
  function toggleSound() {
    sound = !sound;
    setMuted(!sound);
    if (sound) sounds.hold(true);
  }

  // Keys 1 to 4 (as many as there are reels) hold a reel, from anywhere in the machine.
  function keys(node) {
    const press = e => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest('input, textarea')) return;
      const n = Number(e.key);
      if (Number.isInteger(n) && n >= 1 && n <= reels.length) { e.preventDefault(); hold(reels[n - 1].slot); }
    };
    node.addEventListener('keydown', press);
    return { destroy: () => node.removeEventListener('keydown', press) };
  }
  // A product's picture on a strip, loaded at once (the page's are lazy, which a reel running past wouldn't wait for).
  const picture = item => withLetters(String(art(item)).replace(/\sloading="lazy"/g, ''), item, letters);
</script>

<div use:pictureOrLetters class="sm-cab" class:sm-spinning={spinning} class:sm-won={!spinning && !!win.kind} class:sm-jackpot={!spinning && win.kind === 'jackpot'}
     data-slotstate={spinning ? 'spinning' : 'idle'} data-prize={spinning ? '' : win.kind}
     role="group" aria-label={tr("Slot machine")} use:keys>
  <div class="sm-bulbs" aria-hidden="true">{#each BULBS as n}<i style="--n:{n}"></i>{/each}</div>
  <div class="sm-top">
    <p class="sm-led" data-slotsay>{message}</p>
    <button type="button" class="sm-mute" data-slotsound aria-pressed={!sound} aria-label={tr("Mute")} title={tr("Mute")}
            onclick={toggleSound}>
      <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"
           stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M11 5 6 9H3v6h3l5 4Z"/>
        {#if sound}<path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/>{:else}<path d="m16 9 6 6M22 9l-6 6"/>{/if}
      </svg>
    </button>
  </div>
  <div class="sm-body" style="--reels:{reels.length}">
    <div class="sm-reels">
      {#each reels as r, i (r.slot)}
        {@const item = itemOf(shown, r.slot)}
        <div class="sm-col">
          <div class="sm-window" class:sm-held={held.includes(r.slot)} class:sm-flash={r.flash}>
            <div class="sm-strip" bind:this={strips[i]}>
              {#each r.cells as c, j (j)}
                <div class="sm-cell">{#if c}<span class="sm-art">{@html picture(c)}</span>{:else}<span class="sm-none">?</span>{/if}</div>
              {/each}
            </div>
          </div>
          <div class="sm-plate"><small>{label(r.slot)}</small>
            <b translate="no" title={item ? item.name : ""}>{item ? item.name : tr("Nothing to pick")}</b>
            <span translate="no">{item && item.creator || ""}</span></div>
          <button type="button" class="sm-hold" data-slothold={r.slot} aria-pressed={held.includes(r.slot)}
                  aria-label={tr("Hold {0}", label(r.slot))} onclick={() => hold(r.slot)}>{tr("Hold")}</button>
        </div>
      {/each}
    </div>
    <button type="button" class="sm-lever" class:sm-pulled={pulled} tabindex="-1" aria-label={tr("Pull the lever")} disabled={spinning}
            onclick={spin}><i></i><b></b></button>
  </div>
  <div class="sm-base">
    <span class="sm-count">{tr("Spins: {0}", spins)} · {tr("Wins: {0}", wins)}</span>
    <button type="button" class="sm-spin" data-slotspin disabled={spinning} onclick={spin}>{tr("Spin")}</button>
  </div>
  <div class="sm-bulbs sm-low" aria-hidden="true">{#each BULBS as n}<i style="--n:{n}"></i>{/each}</div>
  <p class="sm-keys">{tr("Keys 1 to {0} hold a reel.", reels.length)}</p>
  <p class="sm-sr" aria-live="polite">{said}</p>
</div>

<style>
  /* A cabinet in the theme's own colours: its ledge for the body, the gold for the lights, the cave behind the reels. */
  /* Its reels' cells (--cell) grow with the room it has (a beta tester: too small on a large screen): the cabinet is a
     container, and each cell is most of its reel's width, but never so tall the machine won't fit the window. */
  .sm-cab { --cell: 78px; container-type: inline-size; position: relative; margin: 12px 0 10px; padding: 10px 12px 8px; border-radius: 16px;
    background: linear-gradient(180deg, color-mix(in srgb, var(--gold) 16%, var(--ledge)), var(--ledge) 40%, var(--cave));
    box-shadow: inset 0 0 0 1px var(--seam), inset 0 2px 0 color-mix(in srgb, var(--gold) 30%, transparent), 0 8px 24px rgb(0 0 0 / .25); }
  .sm-bulbs { display: flex; justify-content: space-between; padding: 0 4px; }
  .sm-bulbs i { width: 8px; height: 8px; border-radius: 50%; background: color-mix(in srgb, var(--gold) 45%, var(--stone));
    box-shadow: 0 0 0 1px rgb(0 0 0 / .25); animation: twinkle 2.6s ease-in-out infinite alternate; animation-delay: calc(var(--n) * -.33s); }
  .sm-bulbs.sm-low { margin-top: 8px; }
  .sm-bulbs.sm-low i { animation-delay: calc(var(--n) * -.33s - 1.3s); }
  .sm-spinning .sm-bulbs i { animation: chase .7s linear infinite; animation-delay: calc(var(--n) * .044s); }
  .sm-spinning .sm-bulbs.sm-low i { animation-delay: calc(.7s - var(--n) * .044s); }
  .sm-won .sm-bulbs i { animation: flash .32s steps(1) 7; animation-delay: calc(var(--n) % 2 * .16s); background: var(--gold);
    box-shadow: 0 0 10px var(--gold); }
  .sm-jackpot .sm-bulbs i { animation: party .5s linear 6; animation-delay: calc(var(--n) * -.06s); }
  @keyframes twinkle { from { opacity: .45; } to { opacity: 1; background: var(--gold); box-shadow: 0 0 6px color-mix(in srgb, var(--gold) 60%, transparent); } }
  @keyframes chase { 0%, 30% { background: var(--gold); box-shadow: 0 0 10px var(--gold); } 31%, 100% { opacity: .4; } }
  @keyframes flash { 0% { opacity: 1; } 50% { opacity: .25; } }
  @keyframes party { 0% { background: var(--gold); box-shadow: 0 0 12px var(--gold); }
    33% { background: var(--bone); box-shadow: 0 0 12px var(--bone); } 66% { background: var(--warn, var(--gold)); box-shadow: 0 0 12px var(--warn, var(--gold)); } }

  .sm-top { display: flex; align-items: center; gap: 8px; margin: 8px 0; }
  /* (p, with .sm-cab before it: the pop-up's own rule for a p in a window would win otherwise) */
  .sm-cab p.sm-led { flex: 1; min-width: 0; margin: 0; padding: 6px 10px; border-radius: 8px; background: var(--cave); color: var(--gold-text, var(--gold));
    font: 700 13px/1.35 var(--body); text-align: center; box-shadow: inset 0 0 0 1px var(--seam), inset 0 2px 6px rgb(0 0 0 / .35);
    min-height: 1.35em; overflow-wrap: anywhere; }
  .sm-won p.sm-led { color: var(--gold-ink, var(--cave)); background: var(--gold); box-shadow: 0 0 16px color-mix(in srgb, var(--gold) 55%, transparent); }
  .sm-mute { flex: none; width: 32px; height: 32px; border: 0; border-radius: 8px; display: grid; place-items: center;
    background: var(--stone); color: var(--bone); cursor: pointer; }
  .sm-mute[aria-pressed="true"] { color: var(--dust); }

  .sm-body { display: flex; gap: 8px; align-items: flex-start; }
  @supports (width: 1cqi) {
    .sm-body { --cell: clamp(78px, min(calc((100cqi - 34px - var(--reels) * 6px) / var(--reels) * .82),
                                       calc((var(--vh, 100vh) - 440px) / 1.5)), 200px); }
    .sm-cab p.sm-led { font-size: clamp(13px, 1.7cqi, 17px); }
    .sm-body .sm-plate { font-size: clamp(12px, calc(var(--cell) * .13), 15px); }   /* (over .sm-plate's own, below) */
    .sm-body .sm-plate small { font-size: clamp(11px, calc(var(--cell) * .115), 13px); }
  }
  .sm-reels { flex: 1; min-width: 0; display: grid; grid-template-columns: repeat(var(--reels), minmax(0, 1fr)); gap: 6px;
    padding: 8px; border-radius: 12px; background: var(--cave); box-shadow: inset 0 0 0 1px var(--seam), inset 0 3px 10px rgb(0 0 0 / .4); }
  .sm-col { display: flex; flex-direction: column; align-items: stretch; gap: 5px; min-width: 0; }
  .sm-window { position: relative; height: calc(var(--cell) * 1.5); overflow: hidden; border-radius: 9px; background: var(--stone);
    box-shadow: inset 0 0 0 1px var(--seam); transition: box-shadow .2s; }
  /* the curve of the drum: darker above and below the line, and the line itself */
  .sm-window::after { content: ""; position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(180deg, rgb(0 0 0 / .55), transparent 28%, transparent 72%, rgb(0 0 0 / .55)); }
  .sm-window::before { content: ""; position: absolute; left: 0; right: 0; top: 50%; height: 2px; margin-top: -1px; z-index: 1;
    background: color-mix(in srgb, var(--gold) 55%, transparent); pointer-events: none; opacity: .5; }
  .sm-window.sm-held { box-shadow: inset 0 0 0 2px var(--gold), 0 0 10px color-mix(in srgb, var(--gold) 40%, transparent); }
  .sm-window.sm-flash { animation: landed .45s ease-out; }
  @keyframes landed { from { box-shadow: inset 0 0 0 2px var(--gold), 0 0 18px var(--gold); } }
  .sm-strip { position: absolute; left: 0; right: 0; top: calc(var(--cell) * -.75); will-change: transform; }
  .sm-cell { height: var(--cell); display: grid; place-items: center; padding: 5px; box-sizing: border-box; }
  .sm-art, .sm-none { width: 100%; height: 100%; border-radius: 7px; overflow: hidden; display: grid; place-items: center; background: var(--ledge); }
  .sm-art { position: relative; }
  .sm-art :global(img), .sm-art :global(canvas) { position: relative; width: 100%; height: 100%; object-fit: cover; }
  .sm-art :global(.ph) { position: absolute; inset: 0; width: 100%; height: 100%; }
  .sm-art :global(img[hidden]) { display: none; }
  .sm-art :global(b) { font: 400 22px var(--display, var(--body)); color: var(--bone); }
  .sm-none { color: var(--dust); font: 700 24px var(--body); }

  .sm-plate { display: flex; flex-direction: column; gap: 1px; min-height: 52px; text-align: center; font-size: 12px; line-height: 1.25; }
  .sm-plate small { color: var(--dust); font-size: 11px; font-weight: 700; }
  .sm-plate b { display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
  .sm-plate span { color: var(--dust); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sm-hold { height: 28px; border: 0; border-radius: 7px; font: 700 12px var(--body); letter-spacing: .04em; cursor: pointer;
    color: var(--bone); background: var(--stone); box-shadow: inset 0 -2px 0 rgb(0 0 0 / .3); }
  .sm-hold[aria-pressed="true"] { color: var(--gold-ink, var(--cave)); background: var(--gold); box-shadow: 0 0 10px color-mix(in srgb, var(--gold) 50%, transparent); }

  /* the lever: a stick with a ball on it, pulled down when it spins */
  .sm-lever { position: relative; flex: none; width: 26px; height: calc(var(--cell) * 1.5 + 16px); padding: 0; border: 0; background: none; cursor: pointer; }
  .sm-lever i { position: absolute; left: 10px; bottom: 6px; width: 6px; height: 72%; border-radius: 3px; transform-origin: 50% 100%;
    background: linear-gradient(90deg, var(--dust), var(--bone), var(--dust)); transition: transform .18s ease-in; }
  .sm-lever b { position: absolute; left: 3px; width: 20px; height: 20px; border-radius: 50%; bottom: calc(72% + 2px);
    background: radial-gradient(circle at 35% 35%, color-mix(in srgb, var(--warn, var(--gold)) 50%, white), var(--warn, var(--gold)) 60%);
    box-shadow: 0 2px 4px rgb(0 0 0 / .4); transition: bottom .18s ease-in; }
  .sm-lever::after { content: ""; position: absolute; left: 6px; bottom: 0; width: 14px; height: 10px; border-radius: 4px; background: var(--stone); }
  .sm-lever.sm-pulled i { transform: scaleY(-.35); transition-timing-function: ease-out; }
  .sm-lever.sm-pulled b { bottom: calc(72% * -.35 + 10px); }
  .sm-lever:disabled { cursor: default; opacity: 1; }

  .sm-base { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 10px; }
  .sm-count { color: var(--dust); font-size: 12px; font-variant-numeric: tabular-nums; }
  .sm-spin { min-width: 120px; height: 40px; padding: 0 22px; border: 0; border-radius: 999px; cursor: pointer;
    font: 800 15px var(--body); letter-spacing: .08em; text-transform: uppercase; color: var(--gold-ink, var(--cave));
    background: linear-gradient(180deg, color-mix(in srgb, var(--gold) 70%, white), var(--gold));
    box-shadow: 0 3px 0 color-mix(in srgb, var(--gold) 55%, black), 0 0 14px color-mix(in srgb, var(--gold) 35%, transparent); }
  .sm-spin:active:not(:disabled) { transform: translateY(2px); box-shadow: 0 1px 0 color-mix(in srgb, var(--gold) 55%, black); }
  .sm-spin:disabled { opacity: .6; cursor: default; }
  .sm-cab p.sm-keys { margin: 6px 0 0; color: var(--dust); font-size: 11.5px; text-align: center; }
  .sm-cab p.sm-sr { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }

  @media (prefers-reduced-motion: reduce) {
    .sm-bulbs i, .sm-spinning .sm-bulbs i, .sm-won .sm-bulbs i, .sm-jackpot .sm-bulbs i { animation: none; }
    .sm-won .sm-bulbs i { background: var(--gold); }
    .sm-window.sm-flash { animation: none; box-shadow: inset 0 0 0 2px var(--gold); }
    .sm-lever i, .sm-lever b { transition: none; }
  }
  /* OpenDyslexic (Settings, Accessibility) is wider and taller: a product's name gets three lines, not two, and the
     plate the room for them (a beta tester's screenshot cut most names short) */
  :global(html[data-font="dyslexic"]) .sm-plate { min-height: 72px; line-height: 1.2; }
  :global(html[data-font="dyslexic"]) .sm-plate b { -webkit-line-clamp: 3; line-clamp: 3; overflow-wrap: break-word; }
  :global(html[data-font="dyslexic"]) .sm-cab p.sm-led { line-height: 1.25; }
  :global(html[data-font="dyslexic"]) .sm-hold { letter-spacing: 0; }
  :global(body.less-motion) .sm-bulbs i { animation: none; }
  :global(body.less-motion) .sm-won .sm-bulbs i { background: var(--gold); }
  :global(body.less-motion) .sm-window.sm-flash { animation: none; }
  :global(body.less-motion) .sm-lever i, :global(body.less-motion) .sm-lever b { transition: none; }
</style>
