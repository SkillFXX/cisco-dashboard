<script lang="ts">
	import { cn } from "$lib/utils";

	// Photo de profil en miniature (mode public) ; initiale si l'étudiant n'a pas de photo ou la masque.
	let { photo = null, name = "", size = 24, me = false, class: className = "" }: { photo?: string | null; name?: string; size?: number; me?: boolean; class?: string } = $props();
</script>

<span
	class={cn("inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-app-raised text-muted font-semibold ring-2", me ? "ring-cyan-500" : "ring-app-border", className)}
	style="width:{size}px;height:{size}px;font-size:{Math.round(size * 0.42)}px"
	aria-hidden="true"
>
	{#if photo}
		<img src={photo} alt="" class="w-full h-full object-cover" />
	{:else}
		{(name || "?").trim().charAt(0).toUpperCase()}
	{/if}
</span>
