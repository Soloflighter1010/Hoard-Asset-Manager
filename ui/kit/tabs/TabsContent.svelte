<script>
  // A tab's panel (shadcn-svelte's TabsContent): shown while its tab is chosen, labelled by it.
  import { Tabs } from 'bits-ui';
  let { value, class: className = '', children, ...rest } = $props();
</script>

<Tabs.Content {value} data-slot="tabs-content" class={'hk-tabs-content ' + className} {...rest}>{@render children?.()}</Tabs.Content>

<style>
  :global(.hk-tabs-content:focus-visible) { outline: 2px solid var(--gold); outline-offset: 4px; border-radius: 4px; }
</style>
