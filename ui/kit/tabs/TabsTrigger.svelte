<script>
  // One tab (shadcn-svelte's TabsTrigger). Quiet text until it's chosen; chosen, it's on a panel in the text's own
  // colour, as Hoard's views are (library.html's .views). The focus ring is the page's: the accent, 2px.
  import { Tabs } from 'bits-ui';
  let { value, class: className = '', children, ...rest } = $props();
</script>

<Tabs.Trigger {value} data-slot="tabs-trigger" class={'hk-tabs-trigger ' + className} {...rest}>{@render children?.()}</Tabs.Trigger>

<style>
  :global(.hk-tabs-trigger) { display: inline-flex; align-items: center; gap: 6px; min-height: 30px; padding: 4px 12px;
    border: 0; border-radius: 7px; background: none; color: var(--dust); font: 700 13px var(--body); cursor: pointer; }
  :global(.hk-tabs-trigger:hover) { color: var(--bone); background: var(--stone); }
  :global(.hk-tabs-trigger[data-state="active"]) { color: var(--bone); background: var(--ledge);
    box-shadow: inset 0 0 0 1px var(--seam); }
  :global(.hk-tabs-trigger:focus-visible) { outline: 2px solid var(--gold); outline-offset: 2px; }
  :global(.hk-tabs-trigger[data-disabled]) { opacity: .5; cursor: default; }
  @media (forced-colors: active) {
    :global(.hk-tabs-trigger[data-state="active"]) { outline: 2px solid CanvasText; outline-offset: -2px; }
  }
</style>
