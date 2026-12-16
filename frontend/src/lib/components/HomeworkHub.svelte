<script lang="ts">
	import TasksTab from "./tabs/TasksTab.svelte";
	import ResourcesTab from "./tabs/ResourcesTab.svelte";
	import { cn } from "$lib/utils";

	// « Devoirs » regroupe ce qu'il y a a faire et les documents des cours Moodle : un seul endroit pour le travail.
	let {
		tasksRefreshTrigger = 0,
		onOpenAddTask,
		onNavigate,
		segment = $bindable<"todo" | "resources">("todo")
	}: {
		tasksRefreshTrigger?: number;
		onOpenAddTask?: () => void;
		onNavigate?: (tab: string) => void;
		segment?: "todo" | "resources";
	} = $props();

	let seen = $state<Set<string>>(new Set([segment]));
	$effect(() => {
		if (!seen.has(segment)) seen = new Set([...seen, segment]);
	});
</script>

<div class="space-y-5 min-w-0">
	<div class="inline-flex p-1 rounded-xl bg-app-card border border-app-border" role="tablist" aria-label="Devoirs">
		{#each [["todo", "À faire"], ["resources", "Ressources"]] as [id, label]}
			<button
				type="button"
				role="tab"
				aria-selected={segment === id}
				onclick={() => (segment = id as "todo" | "resources")}
				class={cn("px-4 py-1.5 rounded-lg text-sm font-medium cursor-pointer transition-colors", segment === id ? "bg-cyan-600/12 text-cyan-400" : "text-muted hover:text-fg")}
			>{label}</button>
		{/each}
	</div>

	{#if seen.has("todo")}
		<div class="min-w-0" class:hidden={segment !== "todo"}><TasksTab {tasksRefreshTrigger} {onOpenAddTask} /></div>
	{/if}
	{#if seen.has("resources")}
		<div class="min-w-0" class:hidden={segment !== "resources"}><ResourcesTab {onNavigate} /></div>
	{/if}
</div>
