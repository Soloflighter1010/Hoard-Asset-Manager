<script>
  // Hoard's tabs (issue #465): shadcn-svelte's Tabs, adapted. The same four parts (Root, List, Trigger, Content)
  // and data-slot names, on Bits UI's Tabs, which does what tabs must: the arrow keys move between them (Home and
  // End to the ends), the one chosen is a tab with aria-selected, and its panel is labelled by it. Styled with the
  // theme's colours (--ledge, --gold...) in place of shadcn-svelte's Tailwind classes, so every theme, mode and
  // style draws them; ui/kit/README.md says which colour each state takes.
  import { Tabs } from 'bits-ui';
  let { value = $bindable(), class: className = '', children, ...rest } = $props();
</script>

<Tabs.Root bind:value data-slot="tabs" class={'hk-tabs ' + className} {...rest}>{@render children?.()}</Tabs.Root>

<style>
  :global(.hk-tabs) { display: flex; flex-direction: column; gap: 12px; }
</style>
