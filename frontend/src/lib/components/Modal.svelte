<script lang="ts">
	import { cn } from "$lib/utils";
	import { X } from "lucide-svelte";
	import type { Snippet } from "svelte";

	// Mobile : feuille qui monte du bas de l'écran. Bureau : dialogue centré.
	let {
		open = $bindable(false),
		title = "",
		description = "",
		class: className = "",
		children
	}: {
		open: boolean;
		title?: string;
		description?: string;
		class?: string;
		children?: Snippet;
	} = $props();

	function close() {
		open = false;
	}

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === "Escape" && open) close();
	}
</script>

<svelte:window onkeydown={handleKeydown} />

{#if open}
	<div class="fixed inset-0 z-50 bg-black/50 animate-in fade-in duration-150" onclick={close} role="presentation"></div>

	<div class="fixed inset-0 z-50 flex items-end md:items-center md:justify-center md:p-6 pointer-events-none">
		<div
			class={cn(
				"pointer-events-auto relative w-full md:max-w-lg max-h-[90vh] overflow-y-auto overscroll-contain bg-app-card text-fg",
				"max-md:rounded-t-3xl md:rounded-2xl md:border md:border-app-border p-5 md:p-6 pb-[calc(1.25rem+env(safe-area-inset-bottom))] md:pb-6",
				"max-md:animate-in max-md:slide-in-from-bottom md:animate-in md:fade-in md:zoom-in-95 duration-200",
				className
			)}
			role="dialog"
			aria-modal="true"
			aria-label={title || undefined}
		>
			<div class="md:hidden mx-auto -mt-1 mb-3 h-1 w-10 rounded-full bg-app-raised2" aria-hidden="true"></div>
			<button
				onclick={close}
				class="absolute right-3 top-3 md:right-4 md:top-4 rounded-full p-2 text-muted hover:bg-app-hover hover:text-fg transition-colors cursor-pointer"
				aria-label="Fermer"
			>
				<X class="w-5 h-5" />
			</button>

			{#if title}
				<div class="mb-4 pr-9">
					<h3 class="text-lg font-bold tracking-tight text-fg">{title}</h3>
					{#if description}<p class="text-sm text-muted mt-1">{description}</p>{/if}
				</div>
			{/if}

			{#if children}{@render children()}{/if}
		</div>
	</div>
{/if}
