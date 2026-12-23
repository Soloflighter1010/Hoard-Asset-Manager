<script>
  // The tour's card (HoardUI.tour, issue #444): which step of how many, its title and words, Try it, and End the tour,
  // Back and Next. shared.js makes the card itself (tourBuild: its place, its role, the focus) and the step's model
  // (tourDraw), answers the buttons (data-tour) and says on #tourTry when what it asks is done. body: the step's words
  // as parts, each words, a name (strong), a link (href) or words of their own kind (cls: the demo's note on a step,
  // site/demo/demo.js), all in your language already (the card isn't translated). pose: the mascot teaching it beside
  // the words (ui/MascotTeacher.svelte, issue #634), in a pose for the step.
  import MascotTeacher from './MascotTeacher.svelte';
  let { n = '', title = '', body = [], tryText = '', tryShown = false, end = '', endHidden = false, back = '', backHidden = false,
        next = '', pose = '' } = $props();
</script>

{#if pose}<MascotTeacher {pose} />{/if}<p class="tour-n" id="tourN">{n}</p><h2 id="tourTitle">{title}</h2><p id="tourBody">{#each body as p, i (i)}{#if p.strong != null}<strong>{p.strong}</strong>{:else if p.href}<a href={p.href} target="_blank" rel="noopener noreferrer">{p.text}</a>{:else if p.cls}<span class={p.cls}>{p.text}</span>{:else}{p.text}{/if}{/each}</p><p class="tour-try" id="tourTry" hidden={!tryShown}>{tryText}</p><div class="tour-go"><button class="linkish" data-tour="end" hidden={endHidden}>{end}</button><span><button class="ghost sm" data-tour="back" hidden={backHidden}>{back}</button>{' '}<button class="primary sm" data-tour="next">{next}</button></span></div>
