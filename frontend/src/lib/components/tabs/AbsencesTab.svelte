<script lang="ts">
	import { onMount } from "svelte";
	import Card from "../Card.svelte";
	import Skeleton from "../Skeleton.svelte";
	import { api } from "$lib/api";
	import { formatDateFr } from "$lib/utils";
	import {
		Clock,
		RefreshCw,
		X,
		Calendar,
		User as UserIcon,
		CheckCircle2,
		AlertCircle
	} from "lucide-svelte";

	let absencesData = $state<any>(null);
	let isLoading = $state(true);
	let error = $state("");
	let filterStatus = $state<string>("ALL"); // ALL, JUSTIFIED, UNJUSTIFIED, RETARD

	// Volet latéral de détail
	let selectedAbsence = $state<any>(null);

	function formatDuration(hours: number | null | undefined): string {
		if (hours === null || hours === undefined) return "--";
		const h = Math.floor(hours);
		const m = Math.round((hours - h) * 60);
		if (m === 0) return `${h}h`;
		return `${h}h${m.toString().padStart(2, "0")}`;
	}

	function formatFullDate(dateStr: string): string {
		if (!dateStr) return "--";
		try {
			const d = new Date(dateStr);
			return d.toLocaleDateString("fr-FR", {
				weekday: "long",
				day: "numeric",
				month: "long",
				year: "numeric"
			});
		} catch {
			return dateStr;
		}
	}

	async function loadAbsences(forceRefresh = false) {
		isLoading = true;
		error = "";
		try {
			absencesData = await api.getAbsences(forceRefresh);
		} catch (err: any) {
			error = err.message || "Erreur lors du chargement du bilan d'assiduité.";
		} finally {
			isLoading = false;
		}
	}

	onMount(() => {
		loadAbsences();

		const handleKeyDown = (e: KeyboardEvent) => {
			if (e.key === "Escape") {
				selectedAbsence = null;
			}
		};
		window.addEventListener("keydown", handleKeyDown);
		return () => window.removeEventListener("keydown", handleKeyDown);
	});

	let creneauxList = $derived(() => {
		const list = absencesData?.creneaux || [];
		if (filterStatus === "JUSTIFIED") {
			return list.filter((c: any) => c.justifie && c.type !== "retard");
		}
		if (filterStatus === "UNJUSTIFIED") {
			return list.filter((c: any) => !c.justifie && c.type !== "retard");
		}
		if (filterStatus === "RETARD") {
			return list.filter((c: any) => c.type === "retard" || c.statut === "Retard");
		}
		return list;
	});
</script>

<div class="space-y-6 relative max-w-3xl min-w-0">
	<header class="hidden md:flex items-end justify-between">
		<h1 class="text-3xl font-bold tracking-tight text-fg">Absences</h1>
		<button type="button" onclick={() => loadAbsences(true)} disabled={isLoading} class="p-2 rounded-xl bg-app-card border border-app-border text-muted hover:text-fg cursor-pointer" aria-label="Actualiser les absences">
			<RefreshCw class="w-4 h-4 {isLoading ? 'animate-spin text-cyan-400' : ''}" />
		</button>
	</header>

	{#if isLoading && !absencesData}
		<div class="space-y-3">{#each Array(3) as _}<Skeleton class="h-20 w-full rounded-2xl" />{/each}</div>
	{:else if error && !absencesData}
		<div class="rounded-xl border border-app-border bg-app-card p-5 space-y-3">
			<p class="text-sm text-fg">{error}</p>
			<button type="button" onclick={() => loadAbsences(true)} class="text-sm font-semibold text-cyan-400 cursor-pointer">Réessayer</button>
		</div>
	{:else if absencesData}
		{@const unjustified = absencesData.injustifiees_demi_journees ?? 0}
		<!-- Bilan : trois chiffres sur une ligne -->
		<div class="rounded-2xl border border-app-border bg-app-card p-5">
			<div class="grid grid-cols-3 gap-3 text-center">
				<div>
					<b class="block text-3xl font-bold tabular-nums {unjustified > 0 ? 'text-red-400' : 'text-fg'}">{unjustified}</b>
					<span class="text-[13px] text-muted">à justifier</span>
				</div>
				<div>
					<b class="block text-3xl font-bold tabular-nums text-fg">{absencesData.justifiees_demi_journees ?? 0}</b>
					<span class="text-[13px] text-muted">justifiées</span>
				</div>
				<div>
					<b class="block text-3xl font-bold tabular-nums text-fg">{absencesData.retards_nb ?? 0}</b>
					<span class="text-[13px] text-muted">retards</span>
				</div>
			</div>
			<p class="text-[13px] text-muted text-center mt-4 pt-3 border-t border-app-border">
				Demi-journées d'absence · {formatDuration(absencesData.total_heures)} manquées au total
			</p>
		</div>

		<div class="flex items-center gap-1.5 overflow-x-auto scrollbar-none" role="tablist" aria-label="Filtrer">
			{#each [
				{ id: "ALL", label: "Toutes" },
				{ id: "JUSTIFIED", label: "Justifiées" },
				{ id: "UNJUSTIFIED", label: "Non justifiées" },
				...((absencesData.retards_nb ?? 0) > 0 ? [{ id: "RETARD", label: "Retards" }] : [])
			] as f}
				<button
					type="button"
					role="tab"
					aria-selected={filterStatus === f.id}
					onclick={() => (filterStatus = f.id)}
					class="px-3.5 py-1.5 rounded-full text-sm font-medium whitespace-nowrap cursor-pointer transition-colors {filterStatus === f.id ? 'bg-cyan-600/12 text-cyan-400' : 'text-muted hover:text-fg hover:bg-app-hover'}"
				>{f.label}</button>
			{/each}
		</div>

		{#if creneauxList().length === 0}
			<p class="rounded-2xl border border-app-border bg-app-card p-6 text-sm text-muted text-center">
				{#if filterStatus === "UNJUSTIFIED"}Aucune absence non justifiée.
				{:else if filterStatus === "JUSTIFIED"}Aucune absence justifiée.
				{:else if filterStatus === "RETARD"}Aucun retard enregistré.
				{:else}Aucune absence enregistrée sur ScoDoc ce semestre.{/if}
			</p>
		{:else}
			<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
				{#each creneauxList() as c}
					{@const late = c.type === "retard" || c.statut === "Retard"}
					<button type="button" onclick={() => (selectedAbsence = c)} class="w-full flex items-center gap-3 py-3.5 text-left cursor-pointer">
						<span class="min-w-0 flex-1">
							<span class="block font-semibold text-fg truncate">{c.matiere || "Module non précisé"}</span>
							<span class="block text-[13px] text-muted truncate">{formatDateFr(c.date)} · {c.heure_debut} – {c.heure_fin}{c.enseignant ? ` · ${c.enseignant}` : ""}</span>
						</span>
						<span class="text-right shrink-0">
							<span class="block text-sm font-semibold tabular-nums text-fg">{formatDuration(c.duree_heures)}</span>
							<span class="block text-[13px] font-medium {late ? 'text-amber-400' : c.justifie ? 'text-muted' : 'text-red-400'}">{late ? "Retard" : c.justifie ? "Justifiée" : "À justifier"}</span>
						</span>
					</button>
				{/each}
			</div>
		{/if}
	{/if}

	<!-- Volet latéral de détail d'un créneau d'absence -->
	{#if selectedAbsence}
		<div class="fixed inset-0 z-50 flex justify-end">
			<!-- Backdrop sombre pour fermer -->
			<button
				type="button"
				aria-label="Fermer"
				onclick={() => (selectedAbsence = null)}
				class="fixed inset-0 bg-black/60 backdrop-blur-xs transition-opacity cursor-pointer border-none"
			></button>

			<!-- Panneau tiroir latéral droit -->
			<div
				class="relative w-full max-w-md h-full bg-app-card border-l border-app-border shadow-2xl flex flex-col z-10 overflow-y-auto"
			>
				<!-- En-tête -->
				<div class="flex items-center justify-between p-5 border-b border-app-border">
					<div>
						<h2 class="text-base font-bold text-fg">Détail de l'absence</h2>
						<p class="text-xs text-muted mt-0.5">{formatDateFr(selectedAbsence.date)}</p>
					</div>
					<button
						type="button"
						onclick={() => (selectedAbsence = null)}
						class="p-1.5 rounded-lg text-muted hover:text-fg hover:bg-fg/[0.05] transition-colors cursor-pointer"
						aria-label="Fermer"
					>
						<X class="w-5 h-5" />
					</button>
				</div>

				<!-- Corps -->
				<div class="p-6 space-y-6 flex-1">
					<!-- Badge et titre de la matière -->
					<div class="space-y-2">
						<div>
							{#if selectedAbsence.type === 'retard' || selectedAbsence.statut === 'Retard'}
								<span class="rounded-md px-2 py-0.5 text-xs font-semibold bg-amber-600/15 text-amber-400">
									Retard
								</span>
							{:else if selectedAbsence.justifie}
								<span class="rounded-md px-2 py-0.5 text-xs font-semibold bg-emerald-600/15 text-emerald-400">
									Absence Justifiée
								</span>
							{:else}
								<span class="rounded-md px-2 py-0.5 text-xs font-semibold bg-rose-600/15 text-rose-400">
									Absence Injustifiée
								</span>
							{/if}
						</div>

						<h3 class="text-lg font-bold text-fg leading-snug">
							{selectedAbsence.matiere || "Module non précisé"}
						</h3>
					</div>

					<!-- Carte Informations sur le créneau -->
					<div class="p-4 rounded-xl bg-app-surface border border-app-border space-y-3">
						<div class="flex items-center justify-between text-xs">
							<span class="text-muted flex items-center gap-1.5">
								<Calendar class="w-4 h-4 text-cyan-400" />
								<span>Date</span>
							</span>
							<span class="font-bold text-fg capitalize">
								{formatFullDate(selectedAbsence.date)}
							</span>
						</div>

						<div class="flex items-center justify-between text-xs pt-2 border-t border-app-border">
							<span class="text-muted flex items-center gap-1.5">
								<Clock class="w-4 h-4 text-cyan-400" />
								<span>Créneau horaire</span>
							</span>
							<span class="font-bold text-fg">
								{selectedAbsence.heure_debut} à {selectedAbsence.heure_fin}
							</span>
						</div>

						<div class="flex items-center justify-between text-xs pt-2 border-t border-app-border">
							<span class="text-muted">Durée décomptée</span>
							<span class="font-bold text-fg">
								{formatDuration(selectedAbsence.duree_heures)} ({selectedAbsence.duree_heures} h)
							</span>
						</div>

						<div class="flex items-center justify-between text-xs pt-2 border-t border-app-border">
							<span class="text-muted flex items-center gap-1.5">
								<UserIcon class="w-4 h-4 text-cyan-400" />
								<span>Enseignant</span>
							</span>
							<span class="font-bold text-fg">
								{selectedAbsence.enseignant || "Non renseigné"}
							</span>
						</div>
					</div>

					<!-- Démarche administrative / Statut ScoDoc -->
					<div class="p-4 rounded-xl bg-app-surface border border-app-border space-y-2">
						<div class="flex items-center gap-2">
							{#if selectedAbsence.justifie}
								<CheckCircle2 class="w-4 h-4 text-emerald-400" />
								<h4 class="text-xs font-bold text-fg uppercase tracking-wider">
									Justificatif validé
								</h4>
							{:else}
								<AlertCircle class="w-4 h-4 text-rose-400" />
								<h4 class="text-xs font-bold text-fg uppercase tracking-wider">
									Justificatif en attente ou manquant
								</h4>
							{/if}
						</div>

						<p class="text-xs text-muted leading-relaxed">
							{#if selectedAbsence.justifie}
								Ce créneau d'absence a été officiellement régularisé sur ScoDoc par l'équipe pédagogique ou le secrétariat.
							{:else}
								Cette absence est comptabilisée comme non justifiée. Pour la faire justifier, remettez votre certificat médical ou justificatif officiel au secrétariat de votre département dans le délai prévu par le règlement de votre IUT.
							{/if}
						</p>
					</div>
				</div>
			</div>
		</div>
	{/if}
</div>
