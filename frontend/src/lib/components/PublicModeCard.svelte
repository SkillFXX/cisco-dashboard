<script lang="ts">
	import { onMount } from "svelte";
	import { api } from "$lib/api";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";

	let { onchange }: { onchange?: (enabled: boolean) => void } = $props();

	type Me = { enabled: boolean; display_name: string | null; show_photo: boolean; default_name: string; scodoc_ready: boolean };

	let me = $state<Me | null>(null);
	let nameDraft = $state("");
	let showPhoto = $state(true);
	let saving = $state(false);
	let error = $state("");

	onMount(async () => {
		try {
			me = await api.getPublicMe();
			nameDraft = me.display_name ?? "";
			showPhoto = me.show_photo;
		} catch (e: any) {
			error = e.message || "Impossible de charger le mode public.";
		}
	});

	async function save(enabled: boolean) {
		saving = true;
		error = "";
		try {
			me = await api.setPublicMe({ enabled, display_name: nameDraft.trim() || null, show_photo: showPhoto });
			await publicOverview.load(true);
			onchange?.(me.enabled);
		} catch (e: any) {
			error = e.message || "Enregistrement impossible.";
		} finally {
			saving = false;
		}
	}
</script>

<div class="space-y-5">
	<p class="text-sm text-muted leading-relaxed">
		Partagez vos notes, vos moyennes et votre rang avec les étudiants de votre promo qui font de même, et voyez les leurs. Les absences, l'e-mail et les identifiants ne sont jamais partagés.
	</p>

	<div>
		<label for="public-name" class="block text-sm font-medium text-fg mb-1.5">Nom affiché</label>
		<input
			id="public-name"
			type="text"
			bind:value={nameDraft}
			maxlength="40"
			placeholder={me?.default_name ?? "Prénom N."}
			class="w-full rounded-xl border border-app-border bg-app-surface px-4 py-3 text-base text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none"
		/>
	</div>

	<label class="flex items-center justify-between gap-3 text-[15px] text-fg cursor-pointer">
		Afficher ma photo
		<input type="checkbox" bind:checked={showPhoto} class="w-5 h-5 accent-cyan-600" />
	</label>

	{#if error}<p class="text-sm text-red-400" role="alert">{error}</p>{/if}
	{#if me && !me.scodoc_ready && !me.enabled}
		<p class="text-sm text-amber-400">Connectez d'abord ScoDoc pour avoir des notes à partager.</p>
	{/if}

	{#if me?.enabled}
		<div class="space-y-2">
			<button type="button" onclick={() => save(true)} disabled={saving} class="w-full rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-60 text-white font-semibold py-3 cursor-pointer">Enregistrer</button>
			<button type="button" onclick={() => save(false)} disabled={saving} class="w-full rounded-xl py-3 font-medium text-red-400 cursor-pointer">Désactiver le mode public</button>
		</div>
	{:else}
		<button type="button" onclick={() => save(true)} disabled={saving || !me || !me.scodoc_ready} class="w-full rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-60 text-white font-semibold py-3 cursor-pointer">
			{saving ? "Activation…" : "Activer le mode public"}
		</button>
	{/if}
</div>
