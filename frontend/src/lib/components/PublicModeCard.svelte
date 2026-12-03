<script lang="ts">
	import { onMount } from "svelte";
	import Card from "./Card.svelte";
	import Badge from "./Badge.svelte";
	import Button from "./Button.svelte";
	import { api } from "$lib/api";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";
	import { Users } from "lucide-svelte";

	type Me = { enabled: boolean; display_name: string | null; show_photo: boolean; default_name: string; scodoc_ready: boolean };

	let me = $state<Me | null>(null);
	let nameDraft = $state("");
	let showPhoto = $state(true);
	let saving = $state(false);
	let saved = $state(false);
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
		saved = false;
		error = "";
		try {
			me = await api.setPublicMe({ enabled, display_name: nameDraft.trim() || null, show_photo: showPhoto });
			saved = true;
			await publicOverview.load(true);
		} catch (e: any) {
			error = e.message || "Enregistrement impossible.";
		} finally {
			saving = false;
		}
	}
</script>

<section class="space-y-4">
	<div class="flex items-center gap-2 pb-1 border-b border-app-border">
		<Users class="w-4 h-4 text-cyan-400" />
		<h2 class="text-sm font-bold text-fg uppercase tracking-wider">Mode public</h2>
	</div>

	<Card class="space-y-4 p-5" id="service-public">
		<div class="flex items-start justify-between gap-3">
			<p class="text-xs text-muted leading-relaxed">
				Partagez vos notes, vos moyennes et votre rang avec les autres étudiants de votre promo qui ont fait de même, et voyez où chacun se situe sur les graphiques des notes et de la moyenne.
			</p>
			<Badge variant={me?.enabled ? "success" : "secondary"}>{me?.enabled ? "Activé" : "Désactivé"}</Badge>
		</div>

		<div class="grid sm:grid-cols-2 gap-3 text-xs leading-relaxed">
			<div class="rounded-lg border border-app-border bg-app-surface p-3.5 space-y-1.5">
				<p class="font-semibold text-fg">Visible par les étudiants qui l'ont activé</p>
				<ul class="list-disc pl-4 text-muted space-y-0.5">
					<li>votre nom affiché{me ? ` (par défaut « ${me.default_name} »)` : ""}</li>
					<li>votre photo de profil en miniature (au choix ci-dessous)</li>
					<li>vos notes, vos moyennes et votre rang</li>
				</ul>
			</div>
			<div class="rounded-lg border border-app-border bg-app-surface p-3.5 space-y-1.5">
				<p class="font-semibold text-fg">Jamais partagé</p>
				<ul class="list-disc pl-4 text-muted space-y-0.5">
					<li>vos absences et retards</li>
					<li>votre e-mail et votre numéro étudiant</li>
					<li>vos identifiants et vos devoirs</li>
				</ul>
			</div>
		</div>

		<p class="text-[11px] leading-relaxed text-subtle">
			C'est réciproque : vous ne voyez les autres que si vous l'activez, et seuls ceux qui l'ont activé voient vos données. Seuls les étudiants du même semestre et du même ScoDoc sont concernés. Désactivez-le quand vous voulez : vous disparaissez aussitôt de leur vue.
		</p>

		<div>
			<label for="public-name" class="block text-xs font-medium text-muted mb-1">Nom affiché aux autres (facultatif)</label>
			<input
				id="public-name"
				type="text"
				bind:value={nameDraft}
				maxlength="40"
				placeholder={me?.default_name ?? "Prénom N."}
				class="w-full sm:max-w-xs rounded-lg border border-app-border bg-app-surface px-3 py-2 text-sm text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none"
			/>
		</div>

		<label class="flex items-center gap-2.5 text-xs text-fg cursor-pointer w-fit">
			<input type="checkbox" bind:checked={showPhoto} class="w-4 h-4 accent-cyan-600" />
			Afficher ma photo de profil (miniature) aux autres étudiants
		</label>

		{#if error}<p class="text-xs text-red-400 bg-red-600/15 rounded-lg p-3" role="alert">{error}</p>{/if}
		{#if me && !me.scodoc_ready && !me.enabled}
			<p class="text-xs text-amber-400 bg-amber-600/15 rounded-lg p-3">Connectez d'abord ScoDoc ci-dessus : il n'y a pas encore de notes à partager.</p>
		{/if}

		<div class="flex items-center gap-3 flex-wrap">
			{#if me?.enabled}
				<Button variant="cisco" onclick={() => save(true)} disabled={saving}>{saved && !saving ? "Enregistré" : "Enregistrer"}</Button>
				<Button variant="secondary" onclick={() => save(false)} disabled={saving}>Désactiver le mode public</Button>
			{:else}
				<Button variant="cisco" onclick={() => save(true)} disabled={saving || !me || !me.scodoc_ready}>
					{saving ? "Activation..." : "Activer le mode public"}
				</Button>
			{/if}
		</div>
	</Card>
</section>
