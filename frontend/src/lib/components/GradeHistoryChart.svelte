<script lang="ts">
	import { TrendingUp, TrendingDown, Minus } from "lucide-svelte";
	import { smoothPath } from "$lib/utils";

	type Point = { day: string; moyenne: number | null; rang: number | null; total_promo: number | null; moy_promo?: number | null };

	let { data = [], metric = "moyenne" }: { data: Point[]; metric?: "moyenne" | "rang" } = $props();

	const W = 600;
	const H = 190;
	const PAD = { left: 44, right: 14, top: 14, bottom: 30 };

	let hoverIndex = $state<number | null>(null);

	let points = $derived(data.filter((d) => d[metric] !== null && d[metric] !== undefined));
	let isRank = $derived(metric === "rang");
	// Moyenne de la promo (classe), superposée à la courbe de moyenne
	let promoPoints = $derived(metric === "moyenne" ? data.filter((d) => d.moy_promo != null) : []);

	let layout = $derived.by(() => {
		if (points.length === 0) return null;
		const values = [...points.map((p) => p[metric] as number), ...promoPoints.map((p) => p.moy_promo as number)];
		let lo: number, hi: number;
		if (isRank) {
			lo = 1;
			hi = Math.max(...values, Math.max(...points.map((p) => p.total_promo ?? 0)) || 0, 3);
			// marge visuelle : ne pas forcer toute la promo si la plage observée est étroite
			hi = Math.min(hi, Math.max(Math.max(...values) * 2, Math.max(...values) + 5));
		} else {
			lo = Math.max(0, Math.floor(Math.min(...values) - 1));
			hi = Math.min(20, Math.ceil(Math.max(...values) + 1));
			if (hi - lo < 4) hi = Math.min(20, lo + 4);
		}
		const times = [...points, ...promoPoints].map((p) => new Date(p.day).getTime());
		const t0 = Math.min(...times);
		const t1 = Math.max(...times);
		const span = Math.max(t1 - t0, 1);
		const innerW = W - PAD.left - PAD.right;
		const innerH = H - PAD.top - PAD.bottom;
		const x = (day: string) => PAD.left + (t1 === t0 ? innerW / 2 : ((new Date(day).getTime() - t0) / span) * innerW);
		// Moyenne : valeur haute en haut. Rang : rang 1 (meilleur) en haut.
		const y = (v: number) => PAD.top + (isRank ? (v - lo) / (hi - lo) : 1 - (v - lo) / (hi - lo)) * innerH;
		const coords = points.map((p) => ({ x: x(p.day), y: y(p[metric] as number), v: p[metric] as number, day: p.day, total: p.total_promo }));
		const path = smoothPath(coords);
		const promoCoords = promoPoints.map((p) => ({ x: x(p.day), y: y(p.moy_promo as number), v: p.moy_promo as number, day: p.day }));
		const promoPath = promoCoords.length > 1 ? smoothPath(promoCoords) : "";
		const ticks = [lo, lo + (hi - lo) / 2, hi].map((v) => ({ v: Math.round(v * 10) / 10, y: y(v) }));
		return { coords, path, promoCoords, promoPath, ticks, t0, t1 };
	});

	let current = $derived(points.length ? (points[points.length - 1][metric] as number) : null);
	let first = $derived(points.length ? (points[0][metric] as number) : null);
	// Pour le rang, une baisse du nombre est une amélioration
	let delta = $derived(current !== null && first !== null ? current - first : 0);
	let improved = $derived(isRank ? delta < 0 : delta > 0);
	let best = $derived(points.length ? (isRank ? Math.min : Math.max)(...points.map((p) => p[metric] as number)) : null);
	let worst = $derived(points.length ? (isRank ? Math.max : Math.min)(...points.map((p) => p[metric] as number)) : null);
	let shown = $derived(hoverIndex !== null && layout ? layout.coords[hoverIndex] : null);
	let promoNow = $derived(promoPoints.length ? (promoPoints[promoPoints.length - 1].moy_promo as number) : null);
	let promoDelta = $derived(promoPoints.length > 1 ? (promoNow as number) - (promoPoints[0].moy_promo as number) : 0);
	// Valeur de la promo au jour survolé (sinon la plus récente)
	let promoShown = $derived(shown ? (promoPoints.find((p) => p.day === shown.day)?.moy_promo ?? null) : promoNow);
	const fmt = (v: number) => String(Math.round(v * 100) / 100).replace(".", ",");

	function formatDay(day: string) {
		return new Date(day).toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
	}

	function onMove(e: PointerEvent) {
		if (!layout) return;
		const rect = (e.currentTarget as SVGElement).getBoundingClientRect();
		const px = ((e.clientX - rect.left) / rect.width) * W;
		let best = 0;
		let bestDist = Infinity;
		layout.coords.forEach((c, i) => {
			const d = Math.abs(c.x - px);
			if (d < bestDist) {
				bestDist = d;
				best = i;
			}
		});
		hoverIndex = best;
	}
</script>

<div class="space-y-3">
	{#if !layout}
		<div class="py-10 text-center text-xs text-subtle border border-dashed border-app-border rounded-lg">
			Pas encore de données de {metric === "rang" ? "rang" : "moyenne"}.
		</div>
	{:else}
		<div class="flex items-end gap-3">
			<div class="text-2xl font-bold text-fg leading-none">
				{shown ? shown.v : current}{#if isRank}<span class="text-sm text-muted font-medium">{(shown?.total ?? points[points.length - 1].total_promo) ? ` / ${shown?.total ?? points[points.length - 1].total_promo}` : ""}</span>{:else}<span class="text-sm text-muted font-medium"> /20</span>{/if}
			</div>
			<div class="text-xs text-subtle pb-0.5">{shown ? formatDay(shown.day) : "Dernier relevé"}</div>
			{#if points.length > 1 && !shown}
				<div class="ml-auto flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-semibold {delta === 0 ? 'bg-app-raised text-muted' : improved ? 'bg-emerald-600/15 text-emerald-400' : 'bg-rose-600/15 text-rose-400'}">
					{#if delta === 0}<Minus class="w-3.5 h-3.5" />{:else if improved}<TrendingUp class="w-3.5 h-3.5" />{:else}<TrendingDown class="w-3.5 h-3.5" />{/if}
					{delta > 0 ? "+" : ""}{Math.round(delta * 100) / 100} depuis le {formatDay(points[0].day)}
				</div>
			{/if}
		</div>

		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<svg
			viewBox="0 0 {W} {H}"
			class="w-full h-auto touch-pan-y select-none"
			role="img"
			aria-label="Courbe d'évolution de la {metric === 'rang' ? 'position dans la promo' : 'moyenne générale et de la moyenne de la promo'}"
			onpointermove={onMove}
			onpointerleave={() => (hoverIndex = null)}
		>
			{#each layout.ticks as t}
				<line x1={PAD.left} x2={W - PAD.right} y1={t.y} y2={t.y} stroke="currentColor" class="text-fg/[0.06]" />
				<text x={PAD.left - 8} y={t.y + 5} text-anchor="end" class="fill-subtle" font-size="15">{t.v}</text>
			{/each}

			{#if layout.promoPath}
				<path d={layout.promoPath} fill="none" stroke="currentColor" class="text-muted" stroke-width="2" stroke-dasharray="6 5" stroke-linejoin="round" stroke-linecap="round" />
			{:else if layout.promoCoords.length === 1}
				<circle cx={layout.promoCoords[0].x} cy={layout.promoCoords[0].y} r="3" fill="currentColor" class="text-muted" />
			{/if}
			<path d={layout.path} fill="none" stroke="#0891b2" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" />
			{#each layout.coords as c, i}
				<circle cx={c.x} cy={c.y} r={hoverIndex === i ? 5 : layout.coords.length > 40 ? 0 : 3} fill="#0891b2" stroke="var(--app-card)" stroke-width="1.5" />
			{/each}
			{#if shown}
				<line x1={shown.x} x2={shown.x} y1={PAD.top} y2={H - PAD.bottom} stroke="#0891b2" stroke-opacity="0.35" stroke-dasharray="3 3" />
			{/if}

			<text x={PAD.left} y={H - 8} class="fill-subtle" font-size="15">{formatDay(points[0].day)}</text>
			{#if points.length > 1}
				<text x={W - PAD.right} y={H - 8} text-anchor="end" class="fill-subtle" font-size="15">{formatDay(points[points.length - 1].day)}</text>
			{/if}
		</svg>

		{#if metric === "moyenne"}
			<div class="flex flex-wrap items-center gap-x-5 gap-y-1 text-[11px] text-muted">
				<span class="flex items-center gap-1.5"><span class="w-4 h-0.5 rounded bg-cyan-600"></span>Votre moyenne</span>
				{#if promoPoints.length}
					<span class="flex items-center gap-1.5">
						<svg width="16" height="2" aria-hidden="true"><line x1="0" y1="1" x2="16" y2="1" stroke="currentColor" stroke-width="2" stroke-dasharray="4 3" /></svg>
						Moyenne de la promo
						{#if promoShown !== null}<strong class="text-fg font-semibold">{fmt(promoShown)}</strong>{/if}
						{#if promoPoints.length > 1 && !shown}
							<span class="text-subtle">({promoDelta > 0 ? "+" : ""}{fmt(promoDelta)} depuis le {formatDay(promoPoints[0].day)})</span>
						{/if}
					</span>
				{/if}
			</div>
		{/if}

		<div class="grid grid-cols-3 divide-x divide-app-border border-t border-app-border pt-3 text-center">
			{#each [["Meilleur", best], ["Plus bas", worst], ["Relevés", points.length]] as [label, value]}
				<div class="py-1">
					<div class="text-sm font-bold text-fg">{value}</div>
					<div class="text-[10px] text-subtle">{label}</div>
				</div>
			{/each}
		</div>

		{#if points.length < 2}
			<p class="text-[11px] text-subtle">La courbe se dessinera au fil de vos prochaines connexions.</p>
		{/if}
		{#if metric === "moyenne" && !promoPoints.length}
			<p class="text-[11px] text-subtle">L'évolution de la moyenne de la promo apparaîtra au fil des prochaines synchronisations.</p>
		{/if}
	{/if}
</div>
