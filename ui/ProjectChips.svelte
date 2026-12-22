<script>
  // A project's chips (issue #198): its kind, in its kind's colour, and its Unity version.
  let { hue, kind, unity = '' } = $props();
</script>

<span class="pj-chip k-{hue}">{kind}</span>{#if unity}{' '}<span class="pj-chip unity" translate="no">Unity {unity}</span>{/if}
