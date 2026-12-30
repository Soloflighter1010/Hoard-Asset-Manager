<script>
  // Hoard run (mascot.js opens it after ten quick pets of the mascot): the mascot runs, jumps and ducks through the
  // heap, the download lane, the night shelf and the gold vault (ui/runnergame.js is the world; this draws it). Every
  // colour is the theme's, read from the page as it opens, so a light theme, a dark one or one of your own each has a
  // run of its own; the mascot is its own drawing (face: its markup, from mascot.js), in the theme as it is in the bar.
  // Space, Up or W jumps (held longer, higher), Down or S ducks, a tap or a click jumps and a drag down ducks; M mutes
  // the sounds (ui/runnersound.js), Esc leaves. With Reduce motion (Hoard's or the computer's) the places behind it
  // keep still and nothing shakes. Nothing of yours is read or changed: the best score is kept in this browser alone.
  import { onMount, untrack } from 'svelte';
  import { H, FLOOR, RUNNER, newGame, start, jump, release, duck, step, events, envAt, speedAt } from './runnergame.js';
  import { sounds, muted, setMuted, BEAT } from './runnersound.js';
  let { face, rect = null, tr = s => s, scheme = () => {}, onclose = () => {} } = $props();

  const BEST_KEY = 'hoard-run-best';
  const NAMES = untrack(() => ({ heap: tr('The heap'), lane: tr('The download lane'), night: tr('The night shelf'), vault: tr('The gold vault') }));
  // The mascot's drawing: its size in the world's units, and where its feet are (its shadow's line: 113 of 116).
  const ME_W = 72, ME_H = ME_W * 116 / 112, FEET = ME_H * 113 / 116;
  const readBest = () => { try { return Number(localStorage.getItem(BEST_KEY)) || 0; } catch (e) { return 0; } };
  const calm = () => document.body.classList.contains('less-motion') || document.documentElement.dataset.motion === 'less' ||
                     matchMedia('(prefers-reduced-motion: reduce)').matches;

  let dialog, stage, canvas, me;
  let g = newGame({ best: readBest() });
  let score = $state(0), best = $state(g.best), state = $state('ready'), sound = $state(!muted());
  let place = $state(NAMES.heap), banner = $state(''), said = $state(''), newBest = $state(false);
  let colours = null, scale = 1, raf = 0, last = 0, beatAt = 0, beat = 0, prevEnv = 'heap', curEnv = 'heap', bannerTimer = 0, shake = 0, overAt = 0;

  // ---------- the theme's colours (read once, as it opens)
  const probe = document.createElement('canvas').getContext('2d');
  // A colour as [r, g, b] (whatever way the theme wrote it).
  function rgb(c, fallback = '#888') {
    probe.fillStyle = fallback; probe.fillStyle = (c || '').trim() || fallback;
    const v = probe.fillStyle;
    if (v.startsWith('#')) return [1, 3, 5].map(i => parseInt(v.slice(i, i + 2), 16));
    return (v.match(/[\d.]+/g) || [128, 128, 128]).slice(0, 3).map(Number);
  }
  // a and b mixed (k of b), as a colour the canvas takes.
  const mix = (a, b, k) => `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * k)).join(',')})`;
  const css = c => `rgb(${c.join(',')})`;
  function readColours() {
    const root = getComputedStyle(document.documentElement), svg = me && me.querySelector('.hm');
    const ownSvg = svg ? getComputedStyle(svg) : root;
    const v = name => root.getPropertyValue('--' + name);
    const cave = rgb(v('cave'), '#1A1613');
    const light = (cave[0] * .299 + cave[1] * .587 + cave[2] * .114) / 255 > .5;   // (a light page, whatever it says it is)
    const c = { light, cave, ledge: rgb(v('ledge'), '#25201B'), stone: rgb(v('stone'), '#332C25'),
      seam: rgb(v('seam'), '#4A4037'), bone: rgb(v('bone'), '#F4EDE3'), dust: rgb(v('dust'), '#B3A695'), gold: rgb(v('gold'), '#F0B429'),
      line: rgb(ownSvg.getPropertyValue('--hm-line'), light ? '#211C18' : '#1A1613'),
      alert: rgb(ownSvg.getPropertyValue('--hm-alert'), '#E5484D'), body: rgb(ownSvg.getPropertyValue('--hm-body'), '#F0B429'),
      stores: ['booth', 'itch', 'payhip', 'gumroad', 'local'].map((s, i) => rgb(v(s), ['#FF6259', '#7ED67A', '#95A0FF', '#FF8AD8', '#EDE4D3'][i])) };
    // each place's sky (top and bottom) and what stands behind it, from the theme's own colours
    const dark = light ? [40, 36, 60] : [6, 8, 22];
    c.env = {
      heap: { sky: [mix(c.cave, c.ledge, .2), mix(c.cave, c.ledge, .9)], far: mix(c.cave, c.stone, .55), near: mix(c.cave, c.seam, .7) },
      lane: { sky: [mix(c.cave, c.stores[2], .14), mix(c.cave, c.stores[2], .04)], far: mix(c.cave, c.stores[2], .28), near: mix(c.cave, c.gold, .5) },
      night: { sky: [mix(c.cave, dark, light ? .45 : .6), mix(c.cave, c.stores[2], .12)], far: mix(c.cave, dark, light ? .3 : .45), near: mix(c.ledge, dark, .35) },
      vault: { sky: [mix(c.cave, c.gold, .2), mix(c.cave, c.gold, .06)], far: mix(c.cave, c.gold, .3), near: mix(c.stone, c.gold, .35) },
    };
    return c;
  }

  // ---------- drawing (in the world's units: the canvas is scaled to them)
  const SPARK = new Path2D('M0-3.7L1.02-1.02L3.7 0L1.02 1.02L0 3.7L-1.02 1.02L-3.7 0L-1.02-1.02Z');
  // A rounded rectangle's path (a browser without roundRect gets a plain one).
  function rr(ctx, x, y, w, h, r) { if (ctx.roundRect) ctx.roundRect(x, y, w, h, r); else ctx.rect(x, y, w, h); }
  // A rounded box, filled and outlined (as the heap's boxes are).
  function crate(ctx, x, y, s, fill, line, lw = 2.4) {
    ctx.beginPath(); rr(ctx, x + lw / 2, y + lw / 2, s - lw, s - lw, s * .26);
    ctx.fillStyle = fill; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = line; ctx.stroke();
  }
  // A repeating pattern across the world, tile wide, moved by how far it has run times depth (0: still, 1: the floor).
  function across(width, tile, depth, fn) {
    const off = calm() ? 0 : (g.distance * depth) % tile;
    for (let x = -off - tile, i = Math.floor((g.distance * depth) / tile) - 1; x < width + tile; x += tile, i++) fn(x, i);
  }
  // A number from 0 to 1 for i (the same i, the same number), for things set out along the way.
  const hash = i => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

  // One place, behind the runner: its sky, what's far off and what's nearer, and its floor.
  function drawPlace(ctx, id, width, t) {
    const e = colours.env[id], c = colours;
    const sky = ctx.createLinearGradient(0, 0, 0, FLOOR);
    sky.addColorStop(0, e.sky[0]); sky.addColorStop(1, e.sky[1]);
    ctx.fillStyle = sky; ctx.fillRect(0, 0, width, H);
    if (id === 'heap') {   // heaps of boxes far off, and nearer ones
      across(width, 150, .12, (x, i) => { ctx.fillStyle = e.far; heapAt(ctx, x, FLOOR, 20 + hash(i) * 14, 2 + Math.floor(hash(i + 9) * 3)); });
      across(width, 230, .35, (x, i) => { ctx.fillStyle = e.near; heapAt(ctx, x + 40, FLOOR, 16 + hash(i + 3) * 10, 1 + Math.floor(hash(i + 5) * 3)); });
    } else if (id === 'lane') {   // what's downloading streams past, over tall racks with their lights
      across(width, 120, .25, (x, i) => {
        ctx.fillStyle = e.far; ctx.fillRect(x + 10, FLOOR - 120 - hash(i) * 40, 46, 200);
        for (let k = 0; k < 5; k++) {
          ctx.fillStyle = css(c.stores[(i + k) % 5]);
          ctx.globalAlpha = .35 + .5 * Math.abs(Math.sin(t * 2 + i + k));
          ctx.fillRect(x + 18, FLOOR - 104 - hash(i) * 40 + k * 18, 6, 4);
          ctx.globalAlpha = 1;
        }
      });
      ctx.strokeStyle = e.near; ctx.lineWidth = 2;
      across(width, 90, 1.6, (x, i) => {
        const y = 22 + hash(i) * 110;
        ctx.globalAlpha = .35; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 30 + hash(i + 1) * 40, y); ctx.stroke(); ctx.globalAlpha = 1;
      });
    } else if (id === 'night') {   // stars, the moon, and shelves of boxes against the sky
      for (let i = 0; i < 40; i++) {
        ctx.globalAlpha = calm() ? .7 : .35 + .55 * Math.abs(Math.sin(t * .8 + i * 1.7));
        ctx.fillStyle = css(c.bone); ctx.fillRect(hash(i) * width, hash(i + 50) * (FLOOR - 70), 1.6, 1.6);
      }
      ctx.globalAlpha = 1;
      ctx.fillStyle = mix(c.bone, c.gold, .2); ctx.beginPath(); ctx.arc(width - 90, 46, 18, 0, 7); ctx.fill();
      ctx.fillStyle = e.sky[0]; ctx.beginPath(); ctx.arc(width - 82, 41, 15, 0, 7); ctx.fill();
      across(width, 260, .3, (x, i) => {
        ctx.fillStyle = e.far;
        const top = FLOOR - 70 - hash(i) * 30;
        ctx.fillRect(x, top, 150, 5); ctx.fillRect(x + 6, top, 4, FLOOR - top); ctx.fillRect(x + 140, top, 4, FLOOR - top);
        for (let k = 0; k < 4; k++) if (hash(i * 4 + k) > .3) { ctx.fillStyle = e.near; ctx.fillRect(x + 16 + k * 32, top - 18, 18, 18); }
      });
    } else if (id === 'vault') {   // columns, piles of coins, and a glint now and then
      across(width, 180, .2, (x, i) => {
        ctx.fillStyle = e.far; ctx.fillRect(x + 20, 30, 26, FLOOR - 30); ctx.fillRect(x + 14, 26, 38, 8); ctx.fillRect(x + 14, FLOOR - 8, 38, 8);
      });
      across(width, 140, .45, (x, i) => {
        ctx.fillStyle = e.near;
        const w = 50 + hash(i) * 30, h = 10 + hash(i + 2) * 16;
        ctx.beginPath(); ctx.ellipse(x + 40, FLOOR, w / 2, h, 0, Math.PI, 0); ctx.fill();
        if (!calm() && Math.sin(t * 3 + i * 2) > .92) {
          ctx.save(); ctx.translate(x + 40 + (hash(i + 4) - .5) * w * .6, FLOOR - h * .7); ctx.scale(2.6, 2.6);
          ctx.fillStyle = css(c.bone); ctx.fill(SPARK); ctx.restore();
        }
      });
    }
    // the floor, and its seams going by
    ctx.fillStyle = mix(c.cave, c.ledge, id === 'night' ? .4 : .8); ctx.fillRect(0, FLOOR, width, H - FLOOR);
    ctx.fillStyle = css(c.seam); ctx.fillRect(0, FLOOR, width, 2);
    across(width, 46, 1, (x, i) => { ctx.fillStyle = css(c.seam); ctx.fillRect(x, FLOOR + 10 + (i % 3) * 8, 8 + hash(i) * 14, 2); });
  }
  // A heap of box shapes (in the fill already chosen) standing on the floor at x: n high, each s across.
  function heapAt(ctx, x, floor, s, n) {
    for (let row = 0; row < n; row++)
      for (let k = 0; k < n - row; k++) { ctx.beginPath(); rr(ctx, x + k * s + row * s / 2, floor - (row + 1) * s, s - 2, s - 2, s * .26); ctx.fill(); }
  }
  // What's in the way, and the sparks.
  function drawThings(ctx, id, t) {
    const c = colours;
    for (const th of g.things) {
      if (th.kind === 'crates') {
        const s = 22;
        for (let k = 0; k < th.wide * (th.h / s); k++) {
          const col = k % th.wide, row = Math.floor(k / th.wide);
          const store = id === 'vault' ? c.body : id === 'lane' ? mix(c.stores[2], c.gold, (th.stores[k] % 3) / 3) : css(c.stores[th.stores[k] || 0]);
          crate(ctx, th.x + col * s, FLOOR - (row + 1) * s, s, typeof store === 'string' ? store : css(store), css(c.line));
          if (id === 'lane') {   // a download's arrow on each
            ctx.strokeStyle = css(c.line); ctx.lineWidth = 2;
            const cx = th.x + col * s + s / 2, cy = FLOOR - (row + 1) * s + s / 2;
            ctx.beginPath(); ctx.moveTo(cx, cy - 5); ctx.lineTo(cx, cy + 4); ctx.moveTo(cx - 4, cy); ctx.lineTo(cx, cy + 4); ctx.lineTo(cx + 4, cy); ctx.stroke();
          }
        }
      } else if (th.kind === 'alert') {   // the "!" the mascot wears when something went wrong, flying at it
        ctx.beginPath(); ctx.arc(th.x, th.y, th.r, 0, 7); ctx.fillStyle = css(c.alert); ctx.fill();
        ctx.lineWidth = 2.4; ctx.strokeStyle = css(c.line); ctx.stroke();
        ctx.fillStyle = '#FFF8E6';
        ctx.beginPath(); rr(ctx, th.x - 1.9, th.y - 7, 3.8, 9, 1.9); ctx.fill();
        ctx.beginPath(); ctx.arc(th.x, th.y + 5.4, 2.1, 0, 7); ctx.fill();
        if (!calm()) {   // its wings beating
          const flap = Math.sin(t * 18 + th.wobble) * 4;
          ctx.fillStyle = mix(c.alert, c.bone, .35);
          ctx.beginPath(); ctx.ellipse(th.x + th.r + 3, th.y - 3 + flap, 6, 3, -.5, 0, 7); ctx.fill();
          ctx.beginPath(); ctx.ellipse(th.x + th.r + 2, th.y + 2 - flap, 5, 2.4, .4, 0, 7); ctx.fill();
        }
      } else if (th.kind === 'spark') {
        ctx.save(); ctx.translate(th.x, th.y); ctx.scale(2.8, 2.8);
        if (!calm()) ctx.rotate(Math.sin(t * 4 + th.x) * .3);
        ctx.fillStyle = css(c.gold); ctx.fill(SPARK); ctx.lineWidth = .5; ctx.strokeStyle = css(c.line); ctx.stroke(SPARK); ctx.restore();
      }
    }
  }

  // The world as it is now: the place (fading into the next when it changes), what's in the way, and the runner's shadow.
  function draw() {
    if (!canvas || !colours) return;
    const ctx = canvas.getContext('2d'), width = canvas.width / scale / devicePixelRatio, t = performance.now() / 1000;
    ctx.setTransform(scale * devicePixelRatio, 0, 0, scale * devicePixelRatio, 0, 0);
    ctx.save();
    if (shake > 0 && !calm()) ctx.translate((Math.random() - .5) * shake, (Math.random() - .5) * shake);
    const fade = Math.min(1, (g.time - g.changedAt) / 1.2);
    if (fade < 1 && prevEnv !== g.env) drawPlace(ctx, prevEnv, width, t);
    ctx.globalAlpha = fade < 1 && prevEnv !== g.env ? fade : 1;
    drawPlace(ctx, g.env, width, t);
    ctx.globalAlpha = 1;
    drawThings(ctx, g.env, t);
    const lift = Math.min(1, g.y / 140);
    ctx.fillStyle = css(colours.seam); ctx.globalAlpha = .55 * (1 - lift * .6);
    ctx.beginPath(); ctx.ellipse(RUNNER.x + ME_W / 2, FLOOR + 1, 15 * (1 - lift * .4), 2.6, 0, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
    ctx.restore();
    // the mascot itself, over the canvas
    if (me) {
      const ducked = g.ducking && g.y < 1;
      me.style.transform = `translate(${(RUNNER.x) * scale}px, ${(FLOOR - FEET - g.y) * scale}px)` + (ducked ? ' scaleY(.62)' : '');
      me.classList.toggle('hr-air', g.y > 0.5);
    }
  }

  // ---------- the loop
  function pose(p) { const svg = me && me.querySelector('.hm'); if (svg && svg.dataset.pose !== p) svg.dataset.pose = p; }
  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = last ? (now - last) / 1000 : 0;
    last = now;
    if (document.visibilityState === 'hidden') return;
    if (state === 'running') {
      step(g, dt);
      beatAt -= dt;
      if (beatAt <= 0) { beatAt += BEAT[g.env] || .8; sounds.ambient(g.env, beat++); }
    }
    shake = Math.max(0, shake - dt * 30);
    for (const e of events(g)) happened(e);
    if (score !== g.score) score = g.score;
    draw();
  }
  // What the world says happened: its sound, and what shows.
  function happened(e) {
    if (e === 'start') { state = 'running'; newBest = false; said = ''; prevEnv = curEnv = 'heap'; place = NAMES.heap; beatAt = 0; beat = 0; pose('run'); sounds.start(); }
    else if (e === 'jump') sounds.jump();
    else if (e === 'duck') sounds.duck();
    else if (e === 'spark') sounds.spark();
    else if (e === 'milestone') sounds.milestone();
    else if (e === 'env') {
      prevEnv = curEnv; curEnv = g.env;
      place = NAMES[g.env];
      banner = place;
      clearTimeout(bannerTimer);
      bannerTimer = setTimeout(() => { banner = ''; }, 2200);
      sounds.env(g.env);
      const svg = me && me.querySelector('.hm');
      if (svg) { svg.dataset.face = 'stars'; setTimeout(() => delete svg.dataset.face, 1200); }
    } else if (e === 'crash') {
      state = 'over';
      overAt = performance.now();
      shake = 10;
      pose('error');
      sounds.crash();
      best = g.best;
      newBest = g.newBest;
      if (g.newBest) { try { localStorage.setItem(BEST_KEY, String(g.best)); } catch (err) { /* this page only */ } }
      said = g.newBest ? tr('A new best: {0}! Press Space or tap to run again.', g.score.toLocaleString())
                       : tr('You ran {0}. Press Space or tap to run again.', g.score.toLocaleString());
    }
  }

  // ---------- size: the stage fills the window's width, the world as wide as that makes it
  function fit() {
    if (!stage || !canvas) return;
    const w = stage.clientWidth, h = stage.clientHeight;
    scale = h / H;
    canvas.width = Math.round(w * devicePixelRatio); canvas.height = Math.round(h * devicePixelRatio);
    canvas.style.width = w + 'px'; canvas.style.height = h + 'px';
    g.width = w / scale;
    if (me) { me.style.width = ME_W * scale + 'px'; me.style.height = ME_H * scale + 'px'; }
    draw();
  }

  // ---------- keys, taps and clicks
  const JUMPS = ['Space', 'ArrowUp', 'KeyW'], DUCKS = ['ArrowDown', 'KeyS'];
  // A jump, or a start (not straight after a crash: a jump pressed as it crashed doesn't start it again at once).
  function go() { if (state === 'over' && performance.now() - overAt < 450) return; jump(g); }
  function keydown(e) {
    if (e.target && e.target.closest && e.target.closest('button') && (e.code === 'Space' || e.code === 'Enter')) return;   // (its own buttons)
    if (JUMPS.includes(e.code) || (e.code === 'Enter' && state !== 'running')) { e.preventDefault(); if (!e.repeat) go(); }
    else if (DUCKS.includes(e.code)) { e.preventDefault(); duck(g, true); }
    else if (e.code === 'KeyM') toggleSound();
  }
  function keyup(e) {
    if (JUMPS.includes(e.code)) release(g);
    else if (DUCKS.includes(e.code)) duck(g, false);
  }
  let downY = null;
  function pointerdown(e) {
    if (e.button > 0) return;
    downY = e.clientY;
    stage.setPointerCapture?.(e.pointerId);
    go();
  }
  function pointermove(e) {
    if (downY !== null && e.clientY - downY > 24) { release(g); duck(g, true); }
  }
  function pointerup() { downY = null; release(g); duck(g, false); }
  function toggleSound() { sound = !sound; setMuted(!sound); }

  // Close the game: what mascot.js gave to call then puts the library back.
  function leave() { if (dialog && dialog.open) dialog.close(); }

  onMount(() => {
    dialog.showModal();
    scheme(me);
    colours = readColours();
    pose('idle');
    fit();
    stage.focus();
    raf = requestAnimationFrame(frame);
    const sized = new ResizeObserver(fit);
    sized.observe(stage);
    return () => { cancelAnimationFrame(raf); sized.disconnect(); clearTimeout(bannerTimer); };
  });
  // the window's place: over the library it emptied, or the middle of the window when that's too small
  const at = $derived(rect && rect.width >= 520 && rect.height >= 330
    ? `left:${rect.left}px;top:${rect.top}px;width:${rect.width}px;height:${rect.height}px` : '');
  const speed = $derived(Math.round(speedAt(score) / speedAt(0) * 10) / 10);
  export function game() { return g; }
  export function palette() { return colours; }
  export function element() { return dialog; }
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<dialog class="hr-win" class:hr-placed={!!at} style={at} aria-labelledby="hrTitle" aria-describedby="hrHow" bind:this={dialog}
        onclose={() => onclose()} onkeydown={keydown} onkeyup={keyup}>
  <div class="hr-top">
    <h2 id="hrTitle">{tr('Hoard run')}</h2>
    <span class="hr-place" data-runplace>{place}</span>
    <span class="hr-score" data-runscore>{tr('Score {0}', score.toLocaleString())}</span>
    <span class="hr-best" data-runbest>{tr('Best {0}', best.toLocaleString())}</span>
    <button type="button" class="hr-btn" data-runsound aria-pressed={!sound} aria-label={tr('Mute')} title={tr('Mute')} onclick={toggleSound}>
      <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"
           stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M11 5 6 9H3v6h3l5 4Z"/>
        {#if sound}<path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/>{:else}<path d="m16 9 6 6M22 9l-6 6"/>{/if}
      </svg>
    </button>
    <button type="button" class="hr-btn" data-runclose aria-label={tr('Close')} title={tr('Close')} onclick={leave}>
      <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2"
           stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>
    </button>
  </div>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <div class="hr-stage" bind:this={stage} tabindex="0" role="img" aria-label={tr('The mascot running through {0}', place)}
       onpointerdown={pointerdown} onpointermove={pointermove} onpointerup={pointerup} onpointercancel={pointerup}>
    <canvas bind:this={canvas}></canvas>
    <div class="hr-me" bind:this={me} aria-hidden="true">{@html face}</div>
    {#if state !== 'running'}
      <p class="hr-msg" class:hr-best-now={newBest}>{state === 'ready' ? tr('Press Space or tap to start.') : said}</p>
    {/if}
    {#if banner}<p class="hr-banner" aria-hidden="true">{banner}</p>{/if}
  </div>
  <p class="hr-how" id="hrHow">{tr('Space or Up jumps (hold it to jump higher), Down ducks, M mutes and Esc leaves. A tap jumps, and a drag down ducks.')}
    {#if state === 'running' && speed > 1}<span class="hr-speed">{tr('Speed ×{0}', speed.toLocaleString())}</span>{/if}</p>
  <p class="hr-said" role="status">{state === 'over' ? said : ''}</p>
</dialog>

<style>
  /* A window in the theme's colours, over the library it emptied (hr-placed) or in the middle of the window. */
  .hr-win { width: min(960px, calc(100vw - 32px)); max-width: none; max-height: none; padding: 12px 14px 10px; border: 0; border-radius: 16px;
    background: var(--ledge); color: var(--bone); box-shadow: inset 0 0 0 1px var(--seam), 0 18px 48px rgb(0 0 0 / .35);
    display: flex; flex-direction: column; gap: 8px; overflow: hidden; }
  .hr-win:not([open]) { display: none; }
  .hr-win.hr-placed { position: fixed; margin: 0; box-sizing: border-box; }
  .hr-win::backdrop { background: color-mix(in srgb, var(--cave) 35%, transparent); }
  .hr-top { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .hr-top h2 { margin: 0; font: 800 17px/1.2 var(--body); color: var(--gold-text, var(--gold)); }
  .hr-place { color: var(--dust); font-size: 13px; }
  .hr-score, .hr-best { margin-left: auto; font: 700 14px/1 var(--body); font-variant-numeric: tabular-nums; }
  .hr-best { margin-left: 0; color: var(--dust); }
  .hr-btn { flex: none; width: 32px; height: 32px; border: 0; border-radius: 8px; display: grid; place-items: center;
    background: var(--stone); color: var(--bone); cursor: pointer; }
  .hr-btn[aria-pressed="true"] { color: var(--dust); }
  .hr-btn:focus-visible, .hr-stage:focus-visible { outline: 3px solid var(--gold); outline-offset: 2px; }
  .hr-stage { position: relative; flex: 1 1 auto; height: clamp(220px, 40vh, 360px); min-height: 200px; border-radius: 12px; overflow: hidden;
    background: var(--cave); touch-action: none; user-select: none; cursor: pointer; box-shadow: inset 0 0 0 1px var(--seam); }
  .hr-placed .hr-stage { height: auto; }
  .hr-stage canvas { position: absolute; inset: 0; display: block; }
  .hr-me { position: absolute; left: 0; top: 0; transform-origin: 50% 97.4%; pointer-events: none; will-change: transform; }
  .hr-me :global(.hm) { width: 100%; height: 100%; }
  .hr-me :global(.hm-shadow) { display: none; }
  .hr-me:global(.hr-air) :global(.hm *) { animation-play-state: paused; }
  .hr-msg, .hr-banner { position: absolute; left: 50%; transform: translateX(-50%); margin: 0; padding: 7px 14px; border-radius: 10px;
    background: color-mix(in srgb, var(--cave) 82%, transparent); color: var(--bone); font: 700 14px/1.35 var(--body); text-align: center;
    box-shadow: inset 0 0 0 1px var(--seam); pointer-events: none; max-width: 86%; }
  .hr-msg { top: 30%; }
  .hr-msg.hr-best-now { color: var(--gold-ink, var(--cave)); background: var(--gold); }
  .hr-banner { top: 10%; color: var(--gold-text, var(--gold)); font-size: 16px; letter-spacing: .02em; animation: hr-banner 2.2s ease both; }
  @keyframes hr-banner { 0% { opacity: 0; transform: translate(-50%, -6px); } 12%, 80% { opacity: 1; transform: translate(-50%, 0); } 100% { opacity: 0; } }
  .hr-how { margin: 0; color: var(--dust); font-size: 12.5px; display: flex; gap: 12px; flex-wrap: wrap; }
  .hr-speed { margin-left: auto; font-variant-numeric: tabular-nums; }
  .hr-said { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); margin: 0; }
  @media (prefers-reduced-motion: reduce) { .hr-banner { animation: none; } }
  :global(body.less-motion) .hr-banner { animation: none; }
</style>
