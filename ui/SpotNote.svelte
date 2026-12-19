<script>
  // A New here note (issue #244), beside what it's about (HoardUI.tour.note): what's new, and Got it (data-spot-ok,
  // answered in shared.js). In your language already.
  let { text = '', ok = 'Got it' } = $props();
</script>

<p>{text}</p><button class="ghost sm" data-spot-ok>{ok}</button>
