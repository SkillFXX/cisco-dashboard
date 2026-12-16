<script lang="ts">
	import { onMount } from "svelte";
	import Card from "../Card.svelte";
	import Skeleton from "../Skeleton.svelte";
	import Modal from "../Modal.svelte";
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
					{#if absencesData.injustifiees_heures}<span class="block text-xs text-subtle">{formatDuration(absencesData.injustifiees_heures)}</span>{/if}
				</div>
				<div>
					<b class="block text-3xl font-bold tabular-nums text-fg">{absencesData.justifiees_demi_journees ?? 0}</b>
					<span class="text-[13px] text-muted">justifiées</span>
					{#if absencesData.justifiees_heures}<span class="block text-xs text-subtle">{formatDuration(absencesData.justifiees_heures)}</span>{/if}
				</div>
				<div>
					<b class="block text-3xl font-bold tabular-nums text-fg">{absencesData.retards_nb ?? 0}</b>
					<span class="text-[13px] text-muted">retards</span>
					{#if absencesData.retards_heures}<span class="block text-xs text-subtle">{formatDuration(absencesData.retards_heures)}</span>{/if}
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

	<!-- Détail d'une absence -->
	<Modal bind:open={() => !!selectedAbsence, (v) => { if (!v) selectedAbsence = null; }} title="">
		{#if selectedAbsence}
			{@const a = selectedAbsence}
			{@const late = a.type === "retard" || a.statut === "Retard"}
			<div class="space-y-5">
				<div class="pr-8">
					<p class="text-sm font-semibold {late ? 'text-amber-400' : a.justifie ? 'text-muted' : 'text-red-400'}">{late ? "Retard" : a.justifie ? "Absence justifiée" : "Absence à justifier"}</p>
					<h2 class="text-xl font-bold text-fg leading-snug mt-0.5">{a.matiere || "Module non précisé"}</h2>
				</div>

				<ul class="space-y-3 text-[15px] text-fg">
					<li class="flex items-center gap-3"><Calendar class="w-[18px] h-[18px] text-subtle shrink-0" /><span class="capitalize">{formatFullDate(a.date)}</span></li>
					<li class="flex items-center gap-3"><Clock class="w-[18px] h-[18px] text-subtle shrink-0" />{a.heure_debut} – {a.heure_fin}<span class="text-muted">· {formatDuration(a.duree_heures)}</span></li>
					<li class="flex items-center gap-3"><UserIcon class="w-[18px] h-[18px] text-subtle shrink-0" />{a.enseignant || "Enseignant non renseigné"}</li>
				</ul>

				<p class="rounded-xl bg-app-surface p-4 text-sm text-muted leading-relaxed">
					{#if a.justifie}
						Ce créneau a été régularisé sur ScoDoc par l'équipe pédagogique ou le secrétariat.
					{:else}
						Cette absence est comptée comme non justifiée. Pour la faire justifier, remettez un certificat médical ou un justificatif officiel au secrétariat de votre département, dans le délai prévu par le règlement de votre IUT.
					{/if}
				</p>
			</div>
		{/if}
	</Modal>
</div>
