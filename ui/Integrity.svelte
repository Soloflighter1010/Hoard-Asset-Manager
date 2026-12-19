<script>
  // When the downloads were last checked to be as Hoard downloaded them, and what that found (issue #83): See what it
  // found (data-check-open) when it lists the files, how often Hoard checks, and Check now (#checkNow) unless Disk
  // space already offers it.
  let { m, tr } = $props();
  const tail = $derived(m.every + (m.check ? " " : ""));
</script>

{#if m.warn}{m.when + " "}<strong class="warn">{m.warn.summary}</strong>{#if m.warn.listed}{" "}<button class="linkish"
  data-check-open>{tr("See what it found")}</button>{" " + tail}{:else}{" " + tr("Tasks lists which files.") + " " + tail}{/if
}{:else}{m.when + (m.summary != null ? " " + m.summary : "") + " " + tail}{/if}{#if m.check}<button class="linkish" id="checkNow">Check now</button>{/if}
