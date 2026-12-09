// Hoard's tabs, as shadcn-svelte names their parts: import * as Tabs from './kit/tabs/index.js', then <Tabs.Root>,
// <Tabs.List>, <Tabs.Trigger value> and <Tabs.Content value>.
export { default as Root } from './Tabs.svelte';
export { default as List } from './TabsList.svelte';
export { default as Trigger } from './TabsTrigger.svelte';
export { default as Content } from './TabsContent.svelte';
