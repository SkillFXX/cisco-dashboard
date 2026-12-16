<script lang="ts">
	import { onMount } from "svelte";
	import { WifiOff } from "lucide-svelte";
	import { sync } from "$lib/stores/sync.svelte";

	let offline = $state(false);

	onMount(() => {
		offline = !navigator.onLine;
		const update = () => (offline = !navigator.onLine);
		window.addEventListener("online", update);
		window.addEventListener("offline", update);
		return () => {
			window.removeEventListener("online", update);
			window.removeEventListener("offline", update);
		};
	});
</script>

{#if offline}
	<div
		role="status"
		class="fixed bottom-20 md:bottom-4 left-1/2 -translate-x-1/2 z-[70] flex items-center gap-2 rounded-full border border-amber-500/30 bg-app-card px-3.5 py-1.5 text-xs font-medium text-amber-400 shadow-lg"
	>
		<WifiOff class="w-3.5 h-3.5 shrink-0" />
		Hors connexion{sync.at ? ` · ${sync.label.replace("Mis à jour", "mis à jour")}` : ""}
	</div>
{/if}
