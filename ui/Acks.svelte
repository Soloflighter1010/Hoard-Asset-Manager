<script>
  // Settings' Acknowledgements (issue #227; HoardUI.fields): everything Hoard uses or ships, in groups, each with its
  // license (or, for a tool Hoard works with, what it does with it), and License for those whose text Hoard has.
  // shared.js makes the groups (showAcks) and opens a license's text (data-ack).
  let { groups = [], tr = s => s } = $props();
</script>

{#each groups as g, i (i)}
  <h4>{g.title}</h4>
  <ul>
    {#each g.items as x, j (j)}
      <li><a href={x.url} target="_blank" rel="noopener noreferrer" translate="no">{x.name}</a>{#if x.about}<span class="lic">{x.about}</span>{:else}<span class="lic" translate="no">{x.license}</span>{/if}{#if x.text}<button class="linkish" data-ack={x.name}>{tr("License")}</button>{/if}</li>
    {/each}
  </ul>
{/each}
