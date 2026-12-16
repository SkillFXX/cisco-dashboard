<script lang="ts">
	import { auth } from "$lib/stores/auth.svelte";
	import { sync } from "$lib/stores/sync.svelte";
	import { LogOut } from "lucide-svelte";
	import { navItems } from "$lib/nav";

	let {
		activeTab = $bindable("dashboard")
	}: {
		activeTab: string;
	} = $props();

	let items = $derived(navItems.filter((i) => !i.adminOnly || auth.user?.is_admin));
	let main = $derived(items.filter((i) => i.primary));
	let more = $derived(items.filter((i) => !i.primary));
</script>

{#snippet link(item: (typeof navItems)[number])}
	{@const Icon = item.icon}
	{@const isActive = activeTab === item.id}
	<button
		onclick={() => (activeTab = item.id)}
		aria-current={isActive ? "page" : undefined}
		class="w-full flex items-center gap-3 rounded-[10px] px-3 py-2.5 text-sm font-medium transition-colors cursor-pointer {isActive
			? 'bg-cyan-600/12 text-cyan-400 font-semibold'
			: 'text-muted hover:text-fg hover:bg-app-hover'}"
	>
		<Icon class="w-[18px] h-[18px] shrink-0" />
		<span class="whitespace-nowrap">{item.label}</span>
	</button>
{/snippet}

<aside class="hidden md:flex shrink-0 w-56 bg-app-card border-r border-app-border flex-col select-none sticky top-0 h-screen self-start z-20 overflow-y-auto px-3 py-5">
	<div class="flex items-center gap-2.5 px-3 pb-6">
		<img src="/icon.png" alt="" class="w-7 h-7 rounded-lg object-contain" />
		<span class="font-bold text-[15px] tracking-tight text-fg">Cisco Dashboard</span>
	</div>

	<nav class="space-y-1" aria-label="Navigation principale">
		{#each main as item}{@render link(item)}{/each}
	</nav>

	<div class="px-3 pt-6 pb-1.5 text-xs font-medium text-subtle">Plus</div>
	<nav class="space-y-1" aria-label="Autres sections">
		{#each more as item}{@render link(item)}{/each}
	</nav>

	<div class="mt-auto px-3 pt-6 space-y-3">
		{#if sync.label}<p class="text-xs text-subtle">{sync.label}</p>{/if}
		{#if auth.user}
			<button onclick={() => auth.logout()} class="flex items-center gap-2 text-xs font-medium text-muted hover:text-fg transition-colors cursor-pointer">
				<LogOut class="w-3.5 h-3.5" /> Se déconnecter
			</button>
		{/if}
	</div>
</aside>
