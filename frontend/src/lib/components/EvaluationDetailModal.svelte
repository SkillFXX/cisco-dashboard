<script lang="ts">
	import Modal from "./Modal.svelte";
	import { api } from "$lib/api";
	import { formatDateFr, cn } from "$lib/utils";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";
	import Avatar from "./Avatar.svelte";
	import AvatarMark from "./AvatarMark.svelte";
	import { RefreshCw } from "lucide-svelte";

	let {
		open = $bindable(false),
		evaluation = null,
		totalPromo = 65
	}: {
		open: boolean;
		evaluation: any | null;
		totalPromo?: number;
	} = $props();

	let isLoading = $state(false);
	let distData = $state<any>(null);
	let error = $state("");
	let hovered = $state<number | null>(null);

	// Mode public : notes des autres étudiants de la promo (points sous le graphique, vue liste)
	let view = $state<"chart" | "list">("chart");
	let hoveredPeer = $state<number | null>(null);
	let peers = $derived(publicOverview.notesFor(evaluation?.id));
	let others = $derived(peers.filter((p) => !p.is_me));

	function toNum(v: any): number | null {
		if (v === null || v === undefined) return null;
		const n = typeof v === "number" ? v : parseFloat(v);
		return Number.isFinite(n) ? n : null;
	}
	const fmt = (v: number | null) => (v === null ? "--" : v.toFixed(2).replace(".", ","));

	let userNote = $derived(toNum(evaluation?.note));

	// Toutes les notes de la promo, de la meilleure à la plus basse (une barre par étudiant)
	let sorted = $derived<number[]>([...(distData?.distribution ?? [])].sort((a, b) => b - a));
	let stats = $derived({
		min: toNum(evaluation?.min_promo ?? distData?.min_promo),
		moy: toNum(evaluation?.moy_promo ?? distData?.moy_promo),
		max: toNum(evaluation?.max_promo ?? distData?.max_promo)
	});
	let userRank = $derived(userNote === null || sorted.length === 0 || distData?.estimated ? null : 1 + sorted.filter((n) => n > userNote + 1e-9).length);
	// Répartition par note : un intervalle d'un point (0–1, 1–2, … 19–20 ; le 20 est compté dans le dernier)
	const BINS = 20;
	let bins = $derived.by(() => {
		const counts = Array<number>(BINS).fill(0);
		for (const n of sorted) counts[Math.min(BINS - 1, Math.max(0, Math.floor(n)))]++;
		return counts;
	});
	let maxCount = $derived(Math.max(1, ...bins));
	// Une évaluation à notes négatives (bonus / malus) ne se représente pas sur une échelle de 0 à 20
	let hasNegative = $derived(sorted.some((n) => n < 0) || [stats.min, stats.moy].some((v) => v !== null && v < 0));
	let userBin = $derived(userNote === null ? null : Math.min(BINS - 1, Math.max(0, Math.floor(userNote))));

	// Géométrie du graphique
	const W = 640;
	const PLOT_H = 178;
	const PAD = { top: 28, right: 12, bottom: 24, left: 28 };
	const plotW = W - PAD.left - PAD.right;
	const plotH = PLOT_H;
	const STRIP_ROWS = 3;
	const AV_R = 10;
	const ROW_H = 23;
	const STRIP_H = 14 + STRIP_ROWS * ROW_H;
	let stripH = $derived(peers.length ? STRIP_H : 0);
	let H = $derived(PAD.top + plotH + stripH + PAD.bottom);
	const slot = plotW / BINS;
	const barW = slot * 0.78;
	const xNote = (v: number) => PAD.left + (Math.min(Math.max(v, 0), 20) / 20) * plotW;
	const yCount = (c: number) => PAD.top + plotH * (1 - c / maxCount);
	// Un point par étudiant à l'abscisse exacte de sa note ; les points proches passent sur une rangée voisine
	let dots = $derived.by(() => {
		const rowsEnd: number[][] = Array.from({ length: STRIP_ROWS }, () => []);
		return [...peers]
			.sort((a, b) => a.note - b.note)
			.map((p) => {
				const x = xNote(p.note);
				let row = rowsEnd.findIndex((xs) => xs.every((px) => Math.abs(px - x) > AV_R * 2 + 2));
				if (row < 0) row = STRIP_ROWS - 1;
				rowsEnd[row].push(x);
				return { ...p, x, y: PAD.top + plotH + 8 + AV_R + row * ROW_H };
			});
	});
	let hoveredDot = $derived(dots.find((d) => d.id === hoveredPeer) ?? null);
	let yTicks = $derived(Array.from(new Set([0, Math.ceil(maxCount / 2), maxCount])));

	$effect(() => {
		if (open && evaluation?.id) {
			load(evaluation);
		} else if (!open) {
			distData = null;
			error = "";
			hovered = null;
			hoveredPeer = null;
			view = "chart";
		}
		if (open) void publicOverview.load();
	});

	async function load(ev: any) {
		isLoading = true;
		error = "";
		try {
			distData = await api.getEvaluationDistribution(ev.id, {
				min_promo: ev.min_promo,
				moy_promo: ev.moy_promo,
				max_promo: ev.max_promo,
				total_promo: totalPromo
			});
		} catch (e: any) {
			error = e.message || "Impossible de charger la répartition.";
		} finally {
			isLoading = false;
		}
	}

	let tip = $derived(hovered === null ? null : { from: hovered, count: bins[hovered] });
</script>

<Modal bind:open title="" class="max-w-2xl">
	{#if evaluation}
		<div class="space-y-5">
			<div class="flex items-start justify-between gap-4 pr-6">
				<div class="min-w-0 space-y-0.5">
					<h2 class="text-base font-bold text-fg leading-snug">{evaluation.description || "Évaluation"}</h2>
					<p class="text-xs text-muted">
						{[evaluation.code_matiere, evaluation.titre_matiere].filter(Boolean).join(" · ")}
					</p>
					<p class="text-xs text-subtle">
						Coef. {evaluation.coefficient ?? 1}{evaluation.date ? ` · ${formatDateFr(evaluation.date)}` : ""}
					</p>
				</div>
				<div class="text-right shrink-0">
					<div class="flex items-baseline justify-end gap-1">
						<span class="text-3xl font-black text-fg tabular-nums">{fmt(userNote)}</span>
						<span class="text-xs text-subtle">/ 20</span>
					</div>
					{#if userRank !== null}
						<div class="text-xs text-muted">{userRank}<sup>{userRank === 1 ? "er" : "e"}</sup> sur {sorted.length}</div>
					{/if}
				</div>
			</div>

			{#if isLoading}
				<div class="py-14 flex flex-col items-center justify-center text-muted text-xs gap-2">
					<RefreshCw class="w-5 h-5 animate-spin text-cyan-400" />
					<span>Chargement des notes de la promotion…</span>
				</div>
			{:else if error && sorted.length === 0}
				<p class="text-xs text-rose-400">{error}</p>
			{:else if hasNegative}
				<p class="text-xs text-muted border border-dashed border-app-border rounded-lg p-4 text-center">
					Cette évaluation comporte des valeurs négatives (bonus / malus) : la répartition sur 20 n'est pas affichée.
				</p>
			{:else if sorted.length > 0}
				<div>
					<div class="flex items-center justify-between gap-3 min-h-7 text-xs mb-1">
						<span class="font-semibold text-muted">
							{view === "list" ? "Notes des étudiants en mode public" : "Répartition des notes de la promotion"}
						</span>
						{#if view === "chart" && hoveredDot}
							<span class="text-fg font-medium tabular-nums">{hoveredDot.name} · {fmt(hoveredDot.note)}</span>
						{:else if view === "chart" && tip}
							<span class="text-fg font-medium tabular-nums">{tip.from} – {tip.from + 1} : {tip.count} étudiant{tip.count > 1 ? "s" : ""}</span>
						{/if}
						{#if publicOverview.enabled}
							<div class="flex p-0.5 rounded-lg bg-app-surface border border-app-border shrink-0" role="tablist" aria-label="Affichage">
								{#each [["chart", "Graphique"], ["list", "Liste"]] as [id, label]}
									<button
										type="button"
										role="tab"
										aria-selected={view === id}
										onclick={() => (view = id as "chart" | "list")}
										class={cn("px-2.5 py-1 rounded-md text-[11px] font-medium cursor-pointer transition-colors", view === id ? "bg-app-raised text-fg" : "text-muted hover:text-fg")}
									>{label}</button>
								{/each}
							</div>
						{/if}
					</div>

					{#if view === "chart"}
					<svg viewBox="0 0 {W} {H}" class="w-full h-auto" role="img" aria-label="Nombre d'étudiants par note, par intervalle d'un point">
						{#each yTicks as t}
							<line x1={PAD.left} x2={W - PAD.right} y1={yCount(t)} y2={yCount(t)} stroke="currentColor" class="text-fg/10" />
							<text x={PAD.left - 6} y={yCount(t) + 4} text-anchor="end" class="fill-subtle" font-size="11">{t}</text>
						{/each}

						{#each bins as count, i}
							<rect
								x={PAD.left + slot * i + (slot - barW) / 2}
								y={yCount(count)}
								width={barW}
								height={Math.max(0, yCount(0) - yCount(count))}
								rx="3"
								class={i === userBin ? "fill-cyan-500" : hovered === i ? "fill-fg/45" : "fill-fg/20"}
							/>
						{/each}

						{#if stats.moy !== null}
							<line x1={xNote(stats.moy)} x2={xNote(stats.moy)} y1={PAD.top - 6} y2={yCount(0)} stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="5 4" />
							<text x={xNote(stats.moy) + 5} y={PAD.top - 10} font-size="11" fill="#f59e0b" font-weight="600">Moy. {fmt(stats.moy)}</text>
						{/if}

						{#if userBin !== null}
							<text x={PAD.left + slot * (userBin + 0.5)} y={yCount(bins[userBin]) - 7} text-anchor="middle" font-size="11" font-weight="700" class="fill-cyan-500">Vous</text>
						{/if}

						{#each bins as _, i}
							<rect
								x={PAD.left + slot * i}
								y={PAD.top}
								width={slot}
								height={plotH}
								fill="transparent"
								role="presentation"
								onpointerenter={() => (hovered = i)}
								onpointerleave={() => (hovered = null)}
							/>
						{/each}

						{#if dots.length}
							<line x1={PAD.left} x2={W - PAD.right} y1={PAD.top + plotH + 4} y2={PAD.top + plotH + 4} stroke="currentColor" class="text-fg/10" />
							{#if hoveredDot}
								<line x1={hoveredDot.x} x2={hoveredDot.x} y1={PAD.top} y2={PAD.top + plotH + stripH - 2} stroke="currentColor" class="text-fg/30" stroke-dasharray="3 3" />
							{/if}
							{#each dots as d (d.id)}
								<AvatarMark x={d.x} y={d.y} r={AV_R} photo={d.photo} name={d.name} me={d.is_me} active={hoveredPeer === d.id} onenter={() => (hoveredPeer = d.id)} onleave={() => (hoveredPeer = null)} />
							{/each}
						{/if}

						{#each [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20] as t}
							<text x={xNote(t)} y={H - 6} text-anchor="middle" font-size="11" class="fill-subtle">{t}</text>
						{/each}
					</svg>

					{#if dots.length}
						<div class="flex items-center gap-4 text-[11px] text-muted mt-1">
							<span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full ring-2 ring-cyan-500 bg-app-raised"></span>Vous</span>
							<span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full ring-2 ring-fg/30 bg-app-raised"></span>Étudiants en mode public ({others.length})</span>
						</div>
					{/if}
					{:else}
						<!-- Vue liste : notes précises des étudiants en mode public -->
						{#if peers.length}
							<div class="rounded-lg border border-app-border">
								<div class="flex items-center gap-3 px-3 py-1.5 text-[10px] uppercase tracking-wider text-subtle border-b border-app-border">
									<span class="w-7">Rang</span>
									<span class="flex-1">Étudiant</span>
									<span class="w-20 text-right" title="Écart entre la note et la moyenne de la promo">Écart moy.</span>
									<span class="w-14 text-right">Note</span>
								</div>
								<ul class="divide-y divide-app-border">
									{#each peers as p, i (p.id)}
										<li class={cn("flex items-center gap-3 px-3 py-2 text-sm", p.is_me && "bg-cyan-600/10")}>
											<span class="w-7 text-xs text-subtle tabular-nums">#{i + 1}</span>
											<span class="flex-1 min-w-0 flex items-center gap-2">
												<Avatar photo={p.photo} name={p.name} me={p.is_me} size={24} />
												<span class="truncate text-fg {p.is_me ? 'font-semibold' : ''}">{p.name}{p.is_me ? " (vous)" : ""}</span>
											</span>
											<span class="w-20 text-right text-xs tabular-nums {stats.moy === null ? 'text-subtle' : p.note >= stats.moy ? 'text-emerald-400' : 'text-rose-400'}">
												{stats.moy === null ? "" : `${p.note >= stats.moy ? "+" : ""}${fmt(p.note - stats.moy)}`}
											</span>
											<span class="w-14 text-right font-bold text-fg tabular-nums">{fmt(p.note)}</span>
										</li>
									{/each}
								</ul>
							</div>
							<p class="text-[11px] text-subtle mt-1.5">« Écart moy. » compare chaque note à la moyenne de la promo ({fmt(stats.moy)}) : + au-dessus, − en dessous. Seuls les étudiants en mode public sont listés.</p>
						{:else}
							<p class="text-xs text-muted border border-dashed border-app-border rounded-lg p-4 text-center">Personne en mode public n'a de note pour cette évaluation.</p>
						{/if}
					{/if}

					{#if publicOverview.loaded && !publicOverview.enabled}
						<p class="text-[11px] text-subtle mt-1.5">
							Voir où se situent les autres étudiants ?
							<button type="button" onclick={() => { open = false; window.dispatchEvent(new CustomEvent("cisco:goto", { detail: "settings" })); }} class="text-cyan-400 hover:underline cursor-pointer">Activer le mode public</button>
						</p>
					{:else if publicOverview.enabled && view === "chart" && !others.length}
						<p class="text-[11px] text-subtle mt-1.5">Aucun autre étudiant en mode public n'a de note pour cette évaluation.</p>
					{/if}

					{#if distData?.estimated}
						<p class="text-[11px] text-muted mt-1">
							Répartition estimée à partir du minimum, de la moyenne et du maximum : ScoDoc ne fournit pas les notes individuelles de cette évaluation.
						</p>
					{/if}
				</div>
			{/if}

			<div class="grid grid-cols-3 divide-x divide-app-border border-t border-app-border pt-3 text-center">
				{#each [["Minimum", stats.min], ["Moyenne", stats.moy], ["Maximum", stats.max]] as [label, value]}
					<div class="px-2">
						<div class="text-[11px] text-subtle">{label}</div>
						<div class="text-base font-bold text-fg tabular-nums">{fmt(value as number | null)}</div>
					</div>
				{/each}
			</div>
		</div>
	{/if}
</Modal>
