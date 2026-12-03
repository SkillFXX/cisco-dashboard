<script lang="ts">
	import { onMount } from "svelte";
	import Card from "../Card.svelte";
	import Badge from "../Badge.svelte";
	import Button from "../Button.svelte";
	import Modal from "../Modal.svelte";
	import Skeleton from "../Skeleton.svelte";
	import { api } from "$lib/api";
	import { formatGrade } from "$lib/utils";
	import { Eye, EyeOff, Users } from "lucide-svelte";

	let { onNavigate }: { onNavigate?: (tab: string) => void } = $props();

	type Me = { enabled: boolean; display_name: string | null; default_name: string; scodoc_ready: boolean };

	let me = $state<Me | null>(null);
	let loading = $state(true);
	let error = $state("");

	let nameDraft = $state("");
	let saving = $state(false);
	let saved = $state(false);

	let listing = $state<any>(null);
	let loadingList = $state(false);
	let listError = $state("");

	let detailOpen = $state(false);
	let detail = $state<any>(null);
	let detailError = $state("");
	let loadingDetail = $state(false);

	let others = $derived((listing?.students ?? []).filter((s: any) => !s.is_me));

	async function loadMe() {
		loading = true;
		error = "";
		try {
			me = await api.getPublicMe();
			nameDraft = me.display_name ?? "";
			if (me.enabled) await loadList();
		} catch (e: any) {
			error = e.message || "Impossible de charger le mode public.";
		} finally {
			loading = false;
		}
	}

	async function loadList() {
		loadingList = true;
		listError = "";
		try {
			listing = await api.getPublicStudents();
		} catch (e: any) {
			listError = e.message || "Impossible de charger la liste.";
		} finally {
			loadingList = false;
		}
	}

	async function save(enabled: boolean) {
		saving = true;
		error = "";
		saved = false;
		try {
			me = await api.setPublicMe({ enabled, display_name: nameDraft.trim() || null });
			saved = true;
			if (me.enabled) await loadList();
			else listing = null;
		} catch (e: any) {
			error = e.message || "Enregistrement impossible.";
		} finally {
			saving = false;
		}
	}

	async function openDetail(student: any) {
		detail = null;
		detailError = "";
		detailOpen = true;
		loadingDetail = true;
		try {
			detail = await api.getPublicStudent(student.id);
		} catch (e: any) {
			detailError = e.message || "Impossible de charger les notes.";
		} finally {
			loadingDetail = false;
		}
	}

	function formatDate(iso: string | null | undefined): string {
		if (!iso) return "";
		const d = new Date(iso);
		return isNaN(d.getTime()) ? "" : d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
	}

	onMount(() => {
		void loadMe();
	});
</script>

<div class="space-y-5 max-w-3xl">
	{#if loading}
		<Skeleton class="h-48 w-full" />
	{:else if error && !me}
		<p class="text-xs text-red-400 bg-red-600/15 rounded-lg p-3">{error}</p>
	{:else if me && !me.enabled}
		<!-- Mode public désactivé : explications et consentement -->
		<Card class="space-y-5">
			<div class="flex items-center gap-3">
				<div class="w-10 h-10 rounded-xl bg-app-raised text-muted flex items-center justify-center shrink-0"><Users class="w-5 h-5" /></div>
				<div>
					<h2 class="text-base font-bold text-fg">Mode public</h2>
					<p class="text-xs text-muted">Comparez-vous aux autres étudiants de votre promo, de façon réciproque.</p>
				</div>
			</div>

			<div class="grid sm:grid-cols-2 gap-3 text-xs leading-relaxed">
				<div class="rounded-lg border border-app-border bg-app-surface p-3.5 space-y-1.5">
					<p class="font-semibold text-fg">Partagé avec les étudiants qui l'ont activé</p>
					<ul class="list-disc pl-4 text-muted space-y-0.5">
						<li>votre nom affiché (par défaut « {me.default_name} »)</li>
						<li>vos notes, par matière</li>
						<li>vos moyennes (UE et générale)</li>
						<li>votre rang dans la promo</li>
					</ul>
				</div>
				<div class="rounded-lg border border-app-border bg-app-surface p-3.5 space-y-1.5">
					<p class="font-semibold text-fg">Jamais partagé</p>
					<ul class="list-disc pl-4 text-muted space-y-0.5">
						<li>vos absences et retards</li>
						<li>votre e-mail, votre photo, votre numéro étudiant</li>
						<li>vos identifiants et vos devoirs</li>
					</ul>
				</div>
			</div>

			<p class="text-xs text-muted leading-relaxed">
				C'est réciproque : vous ne voyez les notes des autres que si vous activez le mode, et seuls ceux qui l'ont activé voient les vôtres. Vous pouvez le désactiver à tout moment, vos données disparaissent alors immédiatement de leur vue.
			</p>

			<div>
				<label for="public-name" class="block text-xs font-medium text-fg mb-1">Nom affiché aux autres (facultatif)</label>
				<input
					id="public-name"
					type="text"
					bind:value={nameDraft}
					maxlength="40"
					placeholder={me.default_name}
					class="w-full sm:max-w-xs rounded-lg border border-app-border bg-app-surface px-3 py-2 text-sm text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none"
				/>
			</div>

			{#if error}<p class="text-xs text-red-400 bg-red-600/15 rounded-lg p-3" role="alert">{error}</p>{/if}

			{#if !me.scodoc_ready}
				<p class="text-xs text-amber-400 bg-amber-600/15 rounded-lg p-3">
					Connectez d'abord ScoDoc pour avoir des notes à partager.
					<button type="button" onclick={() => onNavigate?.("settings")} class="underline cursor-pointer">Ouvrir les paramètres</button>
				</p>
			{/if}

			<Button variant="cisco" onclick={() => save(true)} disabled={saving || !me.scodoc_ready}>
				<Eye class="w-4 h-4 mr-1.5" />
				{saving ? "Activation..." : "Activer le mode public"}
			</Button>
		</Card>
	{:else if me}
		<!-- Mode public activé -->
		<Card class="space-y-4">
			<div class="flex items-start justify-between gap-3 flex-wrap">
				<div class="flex items-center gap-2.5">
					<Badge variant="success">Mode public activé</Badge>
					{#if listing?.promo}
						<span class="text-xs text-muted">
							{[listing.promo.formation, listing.promo.annee, listing.promo.semestre ? `Semestre ${listing.promo.semestre}` : ""].filter(Boolean).join(" · ")}
						</span>
					{/if}
				</div>
				<button
					type="button"
					onclick={() => save(false)}
					disabled={saving}
					class="flex items-center gap-1.5 text-xs font-medium text-muted hover:text-fg disabled:opacity-50 cursor-pointer"
				>
					<EyeOff class="w-3.5 h-3.5" /> Désactiver
				</button>
			</div>

			<form
				class="flex items-end gap-2 flex-wrap"
				onsubmit={(e) => {
					e.preventDefault();
					void save(true);
				}}
			>
				<div class="flex-1 min-w-48">
					<label for="public-name-edit" class="block text-xs font-medium text-fg mb-1">Nom affiché aux autres</label>
					<input
						id="public-name-edit"
						type="text"
						bind:value={nameDraft}
						maxlength="40"
						placeholder={me.default_name}
						class="w-full rounded-lg border border-app-border bg-app-surface px-3 py-2 text-sm text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none"
					/>
				</div>
				<Button type="submit" variant="secondary" disabled={saving}>{saved && !saving ? "Enregistré" : "Enregistrer"}</Button>
			</form>
			{#if error}<p class="text-xs text-red-400" role="alert">{error}</p>{/if}
		</Card>

		<Card class="space-y-3">
			<div class="flex items-center justify-between">
				<h2 class="text-sm font-bold text-fg">Classement de la promo</h2>
				<span class="text-[11px] text-subtle">{listing?.students?.length ?? 0} étudiant(s) en mode public</span>
			</div>

			{#if loadingList && !listing}
				<div class="space-y-2">{#each Array(3) as _}<Skeleton class="h-12 w-full" />{/each}</div>
			{:else if listError}
				<p class="text-xs text-red-400 bg-red-600/15 rounded-lg p-3">{listError}</p>
			{:else if listing}
				<ul class="divide-y divide-app-border">
					{#each listing.students as s (s.id)}
						<li>
							<button type="button" onclick={() => openDetail(s)} class="w-full flex items-center gap-3 py-3 px-1 text-left hover:bg-app-raised/50 rounded-lg cursor-pointer">
								<span class="w-12 text-sm font-bold text-fg tabular-nums">
									{s.rang ? `#${s.rang}` : "–"}<span class="text-[10px] text-subtle font-medium">{s.total_promo ? `/${s.total_promo}` : ""}</span>
								</span>
								<span class="flex-1 min-w-0 flex items-center gap-2">
									<span class="text-sm font-medium text-fg truncate">{s.name}</span>
									{#if s.is_me}<Badge variant="cisco">Vous</Badge>{/if}
								</span>
								<span class="text-sm font-bold text-fg tabular-nums">{formatGrade(s.moyenne_generale)}<span class="text-[10px] text-subtle font-medium"> /20</span></span>
							</button>
						</li>
					{/each}
				</ul>
				{#if !others.length}
					<p class="text-xs text-muted bg-app-surface border border-app-border rounded-lg p-3">
						Vous êtes pour l'instant le seul de votre promo à avoir activé le mode public. Les autres apparaîtront ici dès qu'ils l'activeront.
					</p>
				{/if}
			{/if}
		</Card>
	{/if}
</div>

<Modal bind:open={detailOpen} title={detail?.name ?? "Notes"} description="Notes et moyennes partagées en mode public." class="max-w-2xl">
	{#if loadingDetail}
		<div class="space-y-2">{#each Array(4) as _}<Skeleton class="h-10 w-full" />{/each}</div>
	{:else if detailError}
		<p class="text-xs text-red-400 bg-red-600/15 rounded-lg p-3">{detailError}</p>
	{:else if detail}
		<div class="space-y-5">
			<div class="grid grid-cols-3 gap-3 text-center">
				{#each [["Moyenne", formatGrade(detail.stats.moyenne_generale)], ["Rang", detail.stats.rang ? `${detail.stats.rang}/${detail.stats.total_promo ?? "?"}` : "–"], ["Moy. promo", formatGrade(detail.stats.moy_promo)]] as [label, value]}
					<div class="rounded-lg border border-app-border bg-app-surface py-2.5">
						<div class="text-base font-bold text-fg">{value}</div>
						<div class="text-[10px] text-subtle">{label}</div>
					</div>
				{/each}
			</div>

			{#if detail.ues.length}
				<div class="space-y-1.5">
					<h3 class="text-xs font-semibold text-muted uppercase tracking-wider">Unités d'enseignement</h3>
					{#each detail.ues as ue}
						<div class="flex items-center gap-3 text-sm">
							<Badge variant="secondary">{ue.code}</Badge>
							<span class="flex-1 min-w-0 truncate text-fg">{ue.titre}</span>
							<span class="text-[11px] text-subtle">{ue.rang ? `#${ue.rang}` : ""}</span>
							<span class="font-bold text-fg tabular-nums w-12 text-right">{formatGrade(ue.moyenne)}</span>
						</div>
					{/each}
				</div>
			{/if}

			<div class="space-y-3">
				<h3 class="text-xs font-semibold text-muted uppercase tracking-wider">Notes par matière</h3>
				{#each detail.matieres.filter((m: any) => m.evaluations.length) as m}
					<div class="rounded-lg border border-app-border">
						<div class="flex items-center gap-3 px-3 py-2 bg-app-surface rounded-t-lg">
							<Badge variant="secondary">{m.code}</Badge>
							<span class="flex-1 min-w-0 truncate text-sm font-medium text-fg">{m.titre}</span>
							<span class="text-sm font-bold text-fg tabular-nums">{formatGrade(m.moyenne)}</span>
						</div>
						<ul class="divide-y divide-app-border">
							{#each m.evaluations as ev}
								<li class="flex items-center gap-3 px-3 py-2 text-xs">
									<span class="flex-1 min-w-0 truncate text-fg">{ev.description || "Évaluation"}</span>
									<span class="text-subtle">{formatDate(ev.date)}</span>
									<span class="text-subtle w-20 text-right">promo {formatGrade(ev.moy_promo)}</span>
									<span class="font-bold text-fg tabular-nums w-10 text-right">{formatGrade(ev.note)}</span>
								</li>
							{/each}
						</ul>
					</div>
				{:else}
					<p class="text-xs text-subtle">Aucune note pour le moment.</p>
				{/each}
			</div>
		</div>
	{/if}
</Modal>
