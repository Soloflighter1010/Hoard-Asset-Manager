<script>
  // The row of tabs (shadcn-svelte's TabsList): a trough in the page's colour, the chosen tab raised on a panel.
  import { Tabs } from 'bits-ui';
  let { class: className = '', children, ...rest } = $props();
</script>

<Tabs.List data-slot="tabs-list" class={'hk-tabs-list ' + className} {...rest}>{@render children?.()}</Tabs.List>

<style>
  :global(.hk-tabs-list) { display: inline-flex; align-self: flex-start; flex-wrap: wrap; gap: 2px; padding: 3px;
    border-radius: 10px; background: var(--cave); box-shadow: inset 0 0 0 1px var(--seam); }
</style>
