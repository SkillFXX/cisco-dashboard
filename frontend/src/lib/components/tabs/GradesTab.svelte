<script lang="ts">
	import { onMount } from "svelte";
	import { api } from "$lib/api";
	import { formatGrade, smoothPath, subjectColor } from "$lib/utils";
	import { ChevronDown, Search, RefreshCw } from "$lib/icons";
	import Skeleton from "../Skeleton.svelte";
	import EvaluationDetailModal from "../EvaluationDetailModal.svelte";
	import GradeHistoryChart from "../GradeHistoryChart.svelte";
	import PromoPosition from "../PromoPosition.svelte";
	import Modal from "../Modal.svelte";

	let gradesData = $state<any>(null);
	let history = $state<any[]>([]);
	let historyMetric = $state<"moyenne" | "rang" | null>(null);
	let historyOpen = $state(false);
	let historyTab = $state<"evolution" | "promo">("evolution");
	let isLoading = $state(true);
	let error = $state("");
	let query = $state("");
	let expanded = $state<Set<string>>(new Set());

	// Détail d'une note
	let selectedEvaluation = $state<any>(null);
	let detailModalOpen = $state(false);

	function openHistory(metric: "moyenne" | "rang") {
		historyMetric = metric;
		historyTab = "evolution";
		historyOpen = true;
	}

	function openEvaluation(mat: any, ev: any) {
		selectedEvaluation = { ...ev, code_matiere: mat.code, titre_matiere: mat.titre };
		detailModalOpen = true;
	}

	function toggle(code: string) {
		const next = new Set(expanded);
		if (next.has(code)) next.delete(code);
		else next.add(code);
		expanded = next;
	}

	async function loadGrades(forceRefresh = false) {
		isLoading = true;
		error = "";
		try {
			gradesData = await api.getGrades(forceRefresh);
			history = await api.getGradeHistory().catch(() => []);
		} catch (err: any) {
			error = err.message || "Erreur de chargement des notes";
		} finally {
			isLoading = false;
		}
	}

	onMount(() => {
		void loadGrades();
	});

	const norm = (t: string) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
	const dateFr = (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleDateString("fr-FR", { day: "numeric", month: "short" }) : "");

	let stats = $derived(gradesData?.stats ?? null);
	let ectsTotal = $derived(stats?.ects_total || 30);
	let ectsAcquis = $derived(stats?.ects_acquis ?? 0);
	let ues = $derived<any[]>((gradesData?.ues ?? []).filter((u: any) => u.moyenne != null));
	// Matières notées d'abord, puis celles sans note ; la recherche porte sur la matière et sur ses notes
	let matieres = $derived.by(() => {
		const q = norm(query.trim());
		return ((gradesData?.matieres ?? []) as any[])
			.filter((m) => !q || norm(`${m.code} ${m.titre}`).includes(q) || (m.evaluations ?? []).some((e: any) => norm(e.description || "").includes(q)))
			.sort((a, b) => (b.moyenne != null ? 1 : 0) - (a.moyenne != null ? 1 : 0) || String(a.code).localeCompare(String(b.code)));
	});

	// Dernières notes : classées par date d'apparition dans ScoDoc (sinon par date de l'évaluation)
	let latest = $derived.by(() => {
		const all: any[] = [];
		for (const m of (gradesData?.matieres ?? []) as any[])
			for (const ev of m.evaluations ?? []) if (ev.note != null) all.push({ m, ev, at: String(ev.seen_at ?? ev.date ?? "").slice(0, 10) });
		return all.sort((a, b) => b.at.localeCompare(a.at)).slice(0, 5);
	});

	// Courbe de la moyenne (un point par jour de connexion)
	const W = 320;
	const H = 96;
	let curve = $derived.by(() => {
		const vals = history.filter((p) => p.moyenne != null).map((p) => p.moyenne as number);
		if (vals.length < 2) return null;
		const lo = Math.min(...vals);
		const hi = Math.max(...vals);
		const span = hi - lo || 1;
		const pts = vals.map((v, i) => ({ x: (i / (vals.length - 1)) * W, y: 8 + (1 - (v - lo) / span) * (H - 22) }));
		const line = smoothPath(pts);
		return { line, area: `${line} L${W},${H} L0,${H} Z`, delta: Math.round((vals[vals.length - 1] - vals[0]) * 100) / 100, from: history.find((p) => p.moyenne != null)?.day };
	});
</script>

<div class="max-w-5xl space-y-8 min-w-0">
	<header class="hidden md:flex items-end justify-between">
		<div>
			<h1 class="text-3xl font-bold tracking-tight text-fg">Notes</h1>
			<p class="text-sm text-muted mt-1">{gradesData?.annee_universitaire ? `Année ${gradesData.annee_universitaire}` : "Semestre en cours"}</p>
		</div>
		<button type="button" onclick={() => loadGrades(true)} disabled={isLoading} class="p-2 rounded-xl bg-app-card border border-app-border text-muted hover:text-fg cursor-pointer" aria-label="Actualiser les notes">
			<RefreshCw class="w-4 h-4 {isLoading ? 'animate-spin text-cyan-400' : ''}" />
		</button>
	</header>

	{#if isLoading && !gradesData}
		<div class="space-y-4">
			<Skeleton class="h-48 w-full rounded-2xl" />
			<Skeleton class="h-12 w-full rounded-xl" />
			<Skeleton class="h-64 w-full rounded-2xl" />
		</div>
	{:else if error && !gradesData}
		<div class="rounded-xl border border-app-border bg-app-card p-5 space-y-3">
			<p class="text-sm text-fg">{error}</p>
			<button type="button" onclick={() => loadGrades()} class="text-sm font-semibold text-cyan-400 cursor-pointer">Réessayer</button>
		</div>
	{:else if gradesData && !gradesData.configured}
		<p class="rounded-xl border border-app-border bg-app-card p-5 text-sm text-muted">ScoDoc n'est pas encore connecté. Ajoutez-le dans les Paramètres pour voir vos notes.</p>
	{:else if gradesData}
		<div class="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] items-start">
			<div class="space-y-4 min-w-0 lg:sticky lg:top-20">
				<div class="rounded-2xl border border-app-border bg-app-card overflow-hidden">
				<button
					type="button"
					onclick={() => openHistory("moyenne")}
					class="block w-full text-left p-5 pb-3 cursor-pointer hover:bg-app-hover transition-colors"
					aria-label="Voir l'évolution de la moyenne"
				>
					<span class="block text-sm text-muted">Moyenne générale</span>
					<span class="flex items-baseline gap-1.5 mt-0.5">
						<b class="text-5xl leading-none tracking-tight tabular-nums text-fg">{formatGrade(stats?.moyenne_generale)}</b>
						<span class="text-base text-muted">/20</span>
					</span>
					{#if curve && curve.delta !== 0}
						<span class="block text-[13px] text-muted mt-2"><b class="font-semibold {curve.delta > 0 ? 'text-emerald-400' : 'text-red-400'}">{curve.delta > 0 ? "▲" : "▼"} {String(Math.abs(curve.delta)).replace(".", ",")}</b>{#if curve.from}&nbsp;depuis le {dateFr(curve.from)}{/if}</span>
					{/if}
					{#if curve}
						<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" class="block w-full h-24 mt-3" aria-hidden="true">
							<defs>
								<linearGradient id="avg-fill" x1="0" x2="0" y1="0" y2="1">
									<stop offset="0" stop-color="#2f6fed" stop-opacity="0.22" />
									<stop offset="1" stop-color="#2f6fed" stop-opacity="0" />
								</linearGradient>
							</defs>
							<path d={curve.area} fill="url(#avg-fill)" stroke="none" />
							<path d={curve.line} fill="none" stroke="#2f6fed" stroke-width="2.5" stroke-linecap="round" vector-effect="non-scaling-stroke" />
						</svg>
					{/if}
				</button>
				<button
					type="button"
					onclick={() => openHistory("rang")}
					class="w-full flex items-center justify-between gap-4 px-5 py-3 text-[13px] text-muted border-t border-app-border cursor-pointer hover:bg-app-hover transition-colors"
					aria-label="Voir le classement dans la promo"
				>
					<span class="flex gap-5">
						{#if stats?.moy_promo != null}<span>Promo <b class="font-semibold text-fg">{formatGrade(stats.moy_promo)}</b></span>{/if}
						{#if stats?.rang}<span>Rang <b class="font-semibold text-fg">{stats.rang} / {stats.total_promo ?? "?"}</b></span>{/if}
					</span>
					<span class="text-cyan-400 font-medium">Comparer</span>
				</button>
				</div>

				{#if latest.length}
					<section class="space-y-2">
						<h2 class="text-[13px] font-semibold text-muted">Dernières notes</h2>
						<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
							{#each latest as { m, ev } (ev.id)}
								<button type="button" onclick={() => openEvaluation(m, ev)} class="w-full flex items-center gap-3 py-3 text-left cursor-pointer">
									<span class="w-[3px] self-stretch rounded-full" style="background:{subjectColor(m.code)}"></span>
									<span class="min-w-0 flex-1">
										<span class="block text-sm font-semibold text-fg truncate">{ev.description || "Évaluation"}</span>
										<span class="block text-[13px] text-muted truncate">{m.code} {m.titre} · {ev.seen_at ? `ajoutée le ${dateFr(ev.seen_at)}` : dateFr(ev.date)}</span>
									</span>
									<span class="text-right">
										<span class="block font-bold tabular-nums text-fg">{formatGrade(ev.note)}</span>
										{#if ev.moy_promo != null}<span class="block text-[12px] text-subtle tabular-nums">promo {formatGrade(ev.moy_promo)}</span>{/if}
									</span>
								</button>
							{/each}
						</div>
					</section>
				{/if}

				{#if ues.length}
					<section class="space-y-2">
						<div class="flex items-baseline justify-between">
							<h2 class="text-[13px] font-semibold text-muted">Unités d'enseignement</h2>
							<span class="text-[13px] text-muted">Crédits <b class="font-semibold text-fg">{ectsAcquis} / {ectsTotal}</b> ECTS</span>
						</div>
						<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
							{#each ues as ue (ue.code)}
								<div class="flex items-center gap-3 py-3">
									<span class="min-w-0 flex-1">
										<span class="block text-sm font-semibold text-fg truncate">{ue.code} · {ue.titre}</span>
										{#if ue.rang}<span class="block text-[13px] text-muted">Rang {ue.rang} / {ue.total_promo ?? "?"}</span>{/if}
									</span>
									<span class="font-bold tabular-nums text-fg">{formatGrade(ue.moyenne)}</span>
								</div>
							{/each}
						</div>
					</section>
				{/if}
			</div>

			<section class="space-y-3 min-w-0">
				<div class="flex items-center gap-2 rounded-xl border border-app-border bg-app-card px-3.5 h-11 text-subtle focus-within:border-cyan-500">
					<Search class="w-4 h-4 shrink-0" />
					<input type="search" bind:value={query} placeholder="Rechercher une matière ou une note" aria-label="Rechercher une matière ou une note" class="flex-1 min-w-0 bg-transparent text-sm text-fg placeholder:text-subtle focus:outline-none" />
				</div>

				<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
					{#each matieres as m (m.code)}
						{@const open = expanded.has(m.code) || !!query.trim()}
						{@const evals = (m.evaluations ?? []).filter((e: any) => e.note != null)}
						<div>
							<button type="button" onclick={() => toggle(m.code)} class="w-full flex items-center gap-3 py-3.5 text-left cursor-pointer" aria-expanded={open}>
								<span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:{subjectColor(m.code)}"></span>
								<span class="min-w-0 flex-1 text-[15px] font-semibold text-fg truncate">{m.code} {m.titre}</span>
								<span class="font-bold tabular-nums text-fg">{m.moyenne != null ? formatGrade(m.moyenne) : "–"}</span>
								<ChevronDown class="w-[18px] h-[18px] text-subtle shrink-0 transition-transform {open ? 'rotate-180' : ''}" />
							</button>
							{#if open}
								<div class="pb-2">
									{#each evals as ev (ev.id)}
										<button type="button" onclick={() => openEvaluation(m, ev)} class="w-full flex items-center gap-3 py-2.5 pl-[22px] text-left cursor-pointer border-t border-dashed border-app-border">
											<span class="min-w-0 flex-1">
												<span class="block text-sm text-fg truncate">{ev.description || "Évaluation"}</span>
												<span class="block text-[13px] text-muted">{dateFr(ev.date)}{ev.moy_promo != null ? ` · promo ${formatGrade(ev.moy_promo)}` : ""}</span>
											</span>
											<span class="font-bold tabular-nums text-fg">{formatGrade(ev.note)}</span>
										</button>
									{:else}
										<p class="pl-[22px] py-2 text-[13px] text-muted">Pas encore de note.</p>
									{/each}
								</div>
							{/if}
						</div>
					{:else}
						<p class="py-6 text-sm text-muted">Aucune matière ne correspond.</p>
					{/each}
				</div>
			</section>
		</div>
	{/if}
</div>

<!-- Évolution détaillée de la moyenne ou du rang, et position dans la promo (mode public) -->
<Modal
	bind:open={historyOpen}
	title={historyMetric === "rang" ? "Classement" : "Moyenne générale"}
	description={historyTab === "evolution"
		? historyMetric === "rang"
			? "Un point par jour de connexion. Survolez la courbe pour voir chaque relevé."
			: "Un point par jour de connexion ; les pointillés montrent la moyenne de la promo. Survolez la courbe pour voir chaque relevé."
		: "Où se situent les étudiants de votre promo qui ont activé le mode public."}
	class="max-w-2xl"
>
	{#if historyMetric}
		<div class="space-y-4">
			<div class="flex p-0.5 rounded-lg bg-app-surface border border-app-border w-fit" role="tablist" aria-label="Affichage">
				{#each [["evolution", "Évolution"], ["promo", "Dans la promo"]] as [id, label]}
					<button
						type="button"
						role="tab"
						aria-selected={historyTab === id}
						onclick={() => (historyTab = id as "evolution" | "promo")}
						class="px-3 py-1 rounded-md text-xs font-medium cursor-pointer transition-colors {historyTab === id ? 'bg-app-raised text-fg' : 'text-muted hover:text-fg'}"
					>{label}</button>
				{/each}
			</div>
			{#if historyTab === "evolution"}
				<GradeHistoryChart data={history} metric={historyMetric} />
			{:else}
				<PromoPosition metric={historyMetric} promoAverage={gradesData?.stats?.moy_promo ?? null} />
			{/if}
		</div>
	{/if}
</Modal>

<!-- Modal d'analyse et diagramme de repartition de la note -->
<EvaluationDetailModal
	bind:open={detailModalOpen}
	evaluation={selectedEvaluation}
	totalPromo={gradesData?.stats?.total_promo || 65}
/>
