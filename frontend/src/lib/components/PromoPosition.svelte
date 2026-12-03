<script lang="ts">
	import { cn, formatGrade } from "$lib/utils";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";
	import Avatar from "./Avatar.svelte";
	import AvatarMark from "./AvatarMark.svelte";

	// Position de chaque étudiant en mode public sur la moyenne générale ou le rang (graphique à points ou liste).
	let {
		metric = "moyenne",
		promoAverage = null
	}: { metric?: "moyenne" | "rang"; promoAverage?: number | null } = $props();

	let view = $state<"chart" | "list">("chart");
	let hovered = $state<number | null>(null);

	$effect(() => {
		void publicOverview.load();
	});

	const isRank = $derived(metric === "rang");
	let students = $derived(publicOverview.students.filter((s) => (isRank ? s.rang : s.moyenne_generale) != null));
	let totalPromo = $derived(Math.max(...publicOverview.students.map((s) => s.total_promo ?? 0), 2));

	const W = 640;
	const PAD = { left: 24, right: 24 };
	const AV_R = 13;
	const ROW_H = 30;
	const ROWS = 3;
	const AXIS_Y = 28 + ROWS * ROW_H;
	const lo = $derived(isRank ? 1 : 0);
	const hi = $derived(isRank ? totalPromo : 20);
	// Rang : la 1re place est à gauche, comme une échelle de classement
	const xOf = (v: number) => PAD.left + ((v - lo) / (hi - lo)) * (W - PAD.left - PAD.right);
	let ticks = $derived(isRank ? [1, Math.round(totalPromo / 4), Math.round(totalPromo / 2), Math.round((3 * totalPromo) / 4), totalPromo] : [0, 4, 8, 12, 16, 20]);

	let dots = $derived.by(() => {
		const rows: number[][] = Array.from({ length: ROWS }, () => []);
		return [...students]
			.sort((a, b) => ((isRank ? a.rang : a.moyenne_generale) as number) - ((isRank ? b.rang : b.moyenne_generale) as number))
			.map((s) => {
				const x = xOf((isRank ? s.rang : s.moyenne_generale) as number);
				let row = rows.findIndex((xs) => xs.every((px) => Math.abs(px - x) > AV_R * 2 + 3));
				if (row < 0) row = ROWS - 1;
				rows[row].push(x);
				return { ...s, x, y: AXIS_Y - 6 - AV_R - row * ROW_H };
			});
	});
	let hoveredDot = $derived(dots.find((d) => d.id === hovered) ?? null);
	const label = (s: { moyenne_generale: number | null; rang: number | null; total_promo: number | null }) =>
		isRank ? `#${s.rang}${s.total_promo ? `/${s.total_promo}` : ""}` : formatGrade(s.moyenne_generale);

	let byRank = $derived([...students].sort((a, b) => (a.rang ?? 1e9) - (b.rang ?? 1e9) || (b.moyenne_generale ?? 0) - (a.moyenne_generale ?? 0)));
	let others = $derived(students.filter((s) => !s.is_me));
</script>

<div class="space-y-3">
	{#if publicOverview.loaded && !publicOverview.enabled}
		<div class="py-10 text-center text-xs text-muted border border-dashed border-app-border rounded-lg space-y-2">
			<p>Activez le mode public pour voir où se situent les autres étudiants de votre promo.</p>
			<button
				type="button"
				onclick={() => window.dispatchEvent(new CustomEvent("cisco:goto", { detail: "settings" }))}
				class="text-cyan-400 hover:underline cursor-pointer font-medium"
			>Ouvrir les paramètres</button>
		</div>
	{:else if !publicOverview.loaded}
		<div class="py-10 text-center text-xs text-subtle">Chargement…</div>
	{:else}
		<div class="flex items-center justify-between gap-3 min-h-7 text-xs">
			<span class="font-semibold text-muted">{isRank ? "Classement des étudiants en mode public" : "Moyennes des étudiants en mode public"}</span>
			{#if view === "chart" && hoveredDot}
				<span class="text-fg font-medium tabular-nums">{hoveredDot.name} · {label(hoveredDot)}</span>
			{/if}
			<div class="flex p-0.5 rounded-lg bg-app-surface border border-app-border shrink-0" role="tablist" aria-label="Affichage">
				{#each [["chart", "Graphique"], ["list", "Liste"]] as [id, text]}
					<button
						type="button"
						role="tab"
						aria-selected={view === id}
						onclick={() => (view = id as "chart" | "list")}
						class={cn("px-2.5 py-1 rounded-md text-[11px] font-medium cursor-pointer transition-colors", view === id ? "bg-app-raised text-fg" : "text-muted hover:text-fg")}
					>{text}</button>
				{/each}
			</div>
		</div>

		{#if view === "chart"}
			<svg viewBox="0 0 {W} {AXIS_Y + 24}" class="w-full h-auto" role="img" aria-label={isRank ? "Position de chaque étudiant sur l'échelle du classement" : "Position de chaque étudiant sur l'échelle des moyennes"}>
				<line x1={PAD.left} x2={W - PAD.right} y1={AXIS_Y} y2={AXIS_Y} stroke="currentColor" class="text-fg/20" />
				{#each ticks as t}
					<line x1={xOf(t)} x2={xOf(t)} y1={AXIS_Y} y2={AXIS_Y + 4} stroke="currentColor" class="text-fg/20" />
					<text x={xOf(t)} y={AXIS_Y + 18} text-anchor="middle" font-size="11" class="fill-subtle">{t}</text>
				{/each}

				{#if !isRank && promoAverage != null}
					<line x1={xOf(promoAverage)} x2={xOf(promoAverage)} y1="8" y2={AXIS_Y} stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="5 4" />
					<text x={xOf(promoAverage) + 5} y="14" font-size="11" fill="#f59e0b" font-weight="600">Moy. promo {formatGrade(promoAverage)}</text>
				{/if}

				{#if hoveredDot}
					<line x1={hoveredDot.x} x2={hoveredDot.x} y1="8" y2={AXIS_Y} stroke="currentColor" class="text-fg/30" stroke-dasharray="3 3" />
				{/if}
				{#each dots as d (d.id)}
					<AvatarMark x={d.x} y={d.y} r={AV_R} photo={d.photo} name={d.name} me={d.is_me} active={hovered === d.id} onenter={() => (hovered = d.id)} onleave={() => (hovered = null)} />
				{/each}
			</svg>
			<div class="flex items-center gap-4 text-[11px] text-muted">
				<span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full ring-2 ring-cyan-500 bg-app-raised"></span>Vous</span>
				<span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-full ring-2 ring-fg/30 bg-app-raised"></span>Étudiants en mode public ({others.length})</span>
			</div>
		{:else}
			<ul class="divide-y divide-app-border rounded-lg border border-app-border">
				{#each byRank as s (s.id)}
					<li class={cn("flex items-center gap-3 px-3 py-2 text-sm", s.is_me && "bg-cyan-600/10")}>
						<span class="w-10 text-xs text-subtle tabular-nums">{s.rang ? `#${s.rang}` : "–"}</span>
						<span class="flex-1 min-w-0 flex items-center gap-2">
							<Avatar photo={s.photo} name={s.name} me={s.is_me} size={24} />
							<span class="truncate text-fg {s.is_me ? 'font-semibold' : ''}">{s.name}{s.is_me ? " (vous)" : ""}</span>
						</span>
						<span class="text-xs text-subtle tabular-nums">{s.total_promo ? `sur ${s.total_promo}` : ""}</span>
						<span class="w-14 text-right font-bold text-fg tabular-nums">{formatGrade(s.moyenne_generale)}</span>
					</li>
				{/each}
			</ul>
		{/if}

		{#if !others.length}
			<p class="text-[11px] text-subtle">Aucun autre étudiant de votre promo n'a activé le mode public pour l'instant.</p>
		{/if}
	{/if}
</div>
