<script lang="ts">
	import Modal from "./Modal.svelte";
	import Avatar from "./Avatar.svelte";
	import { api } from "$lib/api";
	import { formatDateFr, cn } from "$lib/utils";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";

	let {
		open = $bindable(false),
		evaluation = null,
		totalPromo = 65
	}: {
		open: boolean;
		evaluation: any | null;
		totalPromo?: number;
	} = $props();

	function toNum(v: any): number | null {
		if (v === null || v === undefined) return null;
		const n = typeof v === "number" ? v : parseFloat(v);
		return Number.isFinite(n) ? n : null;
	}
	const fmt = (v: number | null) => (v === null ? "–" : v.toFixed(2).replace(".", ","));
	const signed = (v: number) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2).replace(".", ",")}`;

	// Répartition : on n'affiche que la vraie (fournie par ScoDoc), jamais une estimation
	let dist = $state<any>(null);
	let loading = $state(false);

	let note = $derived(toNum(evaluation?.note));
	let stats = $derived({
		min: toNum(evaluation?.min_promo ?? dist?.min_promo),
		moy: toNum(evaluation?.moy_promo ?? dist?.moy_promo),
		max: toNum(evaluation?.max_promo ?? dist?.max_promo)
	});

	let sorted = $derived<number[]>(dist && !dist.estimated ? [...(dist.distribution ?? [])].sort((a, b) => b - a) : []);
	let exact = $derived(sorted.length > 0 && sorted.every((n) => n >= 0));
	let rank = $derived(exact && note !== null ? 1 + sorted.filter((n) => n > note + 1e-9).length : null);

	const BINS = 20;
	let bins = $derived.by(() => {
		const counts = Array<number>(BINS).fill(0);
		for (const n of sorted) counts[Math.min(BINS - 1, Math.max(0, Math.floor(n)))]++;
		return counts;
	});
	let maxCount = $derived(Math.max(1, ...bins));
	let myBin = $derived(note === null ? null : Math.min(BINS - 1, Math.max(0, Math.floor(note))));
	let hovered = $state<number | null>(null);

	const pct = (v: number) => `${Math.min(100, Math.max(0, (v / 20) * 100))}%`;
	let scalable = $derived(note !== null && note >= 0 && (stats.min === null || stats.min >= 0));

	// Mode public : camarades
	let peers = $derived(publicOverview.notesFor(evaluation?.id));
	let others = $derived(peers.filter((p) => !p.is_me));
	let showList = $state(false);

	$effect(() => {
		if (open && evaluation?.id) {
			void publicOverview.load();
			void load(evaluation);
		} else if (!open) {
			dist = null;
			hovered = null;
			showList = false;
		}
	});

	async function load(ev: any) {
		loading = true;
		try {
			dist = await api.getEvaluationDistribution(ev.id, { min_promo: ev.min_promo, moy_promo: ev.moy_promo, max_promo: ev.max_promo, total_promo: totalPromo });
		} catch {
			dist = null;
		} finally {
			loading = false;
		}
	}
</script>

<Modal bind:open title="">
	{#if evaluation}
		<div class="space-y-6">
			<div class="pr-8">
				<p class="text-sm text-muted">{[evaluation.code_matiere, evaluation.titre_matiere].filter(Boolean).join(" · ")}</p>
				<h2 class="text-xl font-bold text-fg leading-snug mt-0.5">{evaluation.description || "Évaluation"}</h2>
				<p class="text-[13px] text-subtle mt-0.5">Coef. {evaluation.coefficient ?? 1}{evaluation.date ? ` · ${formatDateFr(evaluation.date)}` : ""}</p>
			</div>

			<div class="flex items-baseline gap-2 flex-wrap">
				<b class="text-6xl leading-none tracking-tight tabular-nums text-fg">{fmt(note)}</b>
				<span class="text-base text-muted">/20</span>
				{#if note !== null && stats.moy !== null}
					<span class="ml-2 text-sm font-semibold {note >= stats.moy ? 'text-emerald-400' : 'text-red-400'}">{signed(note - stats.moy)} vs promo</span>
				{/if}
				{#if rank !== null}<span class="ml-auto text-sm text-muted">{rank}<sup>{rank === 1 ? "er" : "e"}</sup> sur {sorted.length}</span>{/if}
			</div>

			<section class="space-y-3">
				<h3 class="text-sm font-semibold text-fg">{exact ? "Répartition des notes de la promo" : "Votre position dans la promo"}</h3>

				{#if loading && !dist}
					<p class="py-6 text-center text-sm text-subtle">Chargement…</p>
				{:else if exact}
					<div class="relative">
						<div class="flex items-end gap-[3px] h-28" role="img" aria-label="Nombre d'étudiants par note, par intervalle d'un point">
							{#each bins as count, i}
								<div class="flex-1 h-full flex items-end" onpointerenter={() => (hovered = i)} onpointerleave={() => (hovered = null)} role="presentation">
									<div
										class="w-full rounded-t-[3px] {i === myBin ? 'bg-cyan-600' : hovered === i ? 'bg-fg/35' : 'bg-fg/15'}"
										style="height:{count ? Math.max(4, (count / maxCount) * 100) : 0}%"
									></div>
								</div>
							{/each}
						</div>
						{#if stats.moy !== null && stats.moy >= 0}
							<div class="absolute top-0 bottom-0 w-px border-l border-dashed border-amber-400 pointer-events-none" style="left:{pct(stats.moy)}"></div>
						{/if}
					</div>
					<div class="flex justify-between text-[11px] text-subtle -mt-1">
						{#each [0, 5, 10, 15, 20] as t}<span>{t}</span>{/each}
					</div>
					<p class="text-[13px] min-h-5 text-muted">
						{#if hovered !== null}<b class="text-fg font-semibold">{hovered} – {hovered + 1}</b> : {bins[hovered]} étudiant{bins[hovered] > 1 ? "s" : ""}
						{:else}<span class="inline-block w-3 border-t border-dashed border-amber-400 align-middle mr-1"></span>moyenne de la promo · <span class="inline-block w-2.5 h-2.5 rounded-sm bg-cyan-600 align-middle mx-1"></span>vous{/if}
					</p>
				{:else if scalable && note !== null}
					<div class="relative h-7 mx-1 mt-5" role="img" aria-label="Position de votre note sur l'échelle de 0 à 20">
						<div class="absolute inset-x-0 top-3 h-1 rounded-full bg-app-raised"></div>
						{#if stats.min !== null && stats.max !== null}
							<div class="absolute top-3 h-1 rounded-full bg-subtle/50" style="left:{pct(stats.min)}; width:calc({pct(stats.max)} - {pct(stats.min)})"></div>
						{/if}
						{#if stats.moy !== null}
							<div class="absolute top-1.5 w-0.5 h-4 bg-fg/70" style="left:{pct(stats.moy)}"></div>
							<span class="absolute -top-4 -translate-x-1/2 text-[11px] text-muted whitespace-nowrap" style="left:{pct(stats.moy)}">Moy. {fmt(stats.moy)}</span>
						{/if}
						{#each others as p (p.id)}
							<span class="absolute top-[7px] w-3.5 h-3.5 -ml-[7px] rounded-full bg-app-card border-2 border-subtle" style="left:{pct(p.note)}" title="{p.name} · {fmt(p.note)}"></span>
						{/each}
						<span class="absolute top-[5px] w-[18px] h-[18px] -ml-[9px] rounded-full bg-cyan-600 border-[3px] border-app-card ring-1 ring-cyan-600" style="left:{pct(note)}"></span>
					</div>
					<div class="flex justify-between text-[11px] text-subtle mx-1">
						{#each [0, 5, 10, 15, 20] as t}<span>{t}</span>{/each}
					</div>
					<p class="text-xs text-subtle">La répartition détaillée n'est pas fournie par ScoDoc pour cette évaluation.</p>
				{:else}
					<p class="text-[13px] text-muted">Cette évaluation comporte des valeurs négatives (bonus / malus) : elle ne se place pas sur l'échelle de 0 à 20.</p>
				{/if}

				<div class="flex gap-5 text-[13px] text-muted">
					<span>Min <b class="font-semibold text-fg">{fmt(stats.min)}</b></span>
					<span>Moy. <b class="font-semibold text-fg">{fmt(stats.moy)}</b></span>
					<span>Max <b class="font-semibold text-fg">{fmt(stats.max)}</b></span>
				</div>
			</section>

			{#if publicOverview.loaded && !publicOverview.enabled}
				<p class="text-[13px] text-muted">
					Voir où se situent les autres étudiants ?
					<button type="button" onclick={() => { open = false; window.dispatchEvent(new CustomEvent("cisco:goto", { detail: "settings" })); }} class="text-cyan-400 font-medium cursor-pointer">Activer le mode public</button>
				</p>
			{:else if publicOverview.enabled && peers.length}
				<section class="space-y-2">
					<button type="button" onclick={() => (showList = !showList)} class="w-full flex items-center justify-between text-left cursor-pointer" aria-expanded={showList}>
						<span class="text-sm font-semibold text-fg">Camarades en mode public <span class="font-normal text-muted">({others.length})</span></span>
						<span class="text-[13px] font-medium text-cyan-400">{showList ? "Masquer" : "Voir la liste"}</span>
					</button>
					{#if showList}
						<ul class="divide-y divide-app-border">
							{#each peers as p, i (p.id)}
								<li class={cn("flex items-center gap-3 py-2.5", p.is_me && "bg-cyan-600/10 -mx-3 px-3 rounded-lg")}>
									<span class="w-5 text-[13px] text-subtle tabular-nums">{i + 1}</span>
									<Avatar photo={p.photo} name={p.name} me={p.is_me} size={24} />
									<span class="flex-1 min-w-0 truncate text-sm text-fg {p.is_me ? 'font-semibold' : ''}">{p.is_me ? "Vous" : p.name}</span>
									{#if stats.moy !== null}
										<span class="text-[13px] tabular-nums {p.note >= stats.moy ? 'text-emerald-400' : 'text-red-400'}">{signed(p.note - stats.moy)}</span>
									{/if}
									<span class="w-12 text-right font-bold tabular-nums text-fg">{fmt(p.note)}</span>
								</li>
							{/each}
						</ul>
					{/if}
				</section>
			{/if}
		</div>
	{/if}
</Modal>
