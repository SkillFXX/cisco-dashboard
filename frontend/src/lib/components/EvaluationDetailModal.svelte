<script lang="ts">
	import Modal from "./Modal.svelte";
	import Avatar from "./Avatar.svelte";
	import { formatDateFr, cn } from "$lib/utils";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";

	let {
		open = $bindable(false),
		evaluation = null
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

	let note = $derived(toNum(evaluation?.note));
	let stats = $derived({ min: toNum(evaluation?.min_promo), moy: toNum(evaluation?.moy_promo), max: toNum(evaluation?.max_promo) });
	// Une note negative (bonus / malus) ne se place pas sur une echelle de 0 a 20
	let scalable = $derived(note !== null && note >= 0 && (stats.min === null || stats.min >= 0));
	const pct = (v: number) => `${Math.min(100, Math.max(0, (v / 20) * 100))}%`;

	// Mode public : notes des camarades pour cette evaluation
	let peers = $derived(publicOverview.notesFor(evaluation?.id));
	let others = $derived(peers.filter((p) => !p.is_me));
	let showList = $state(false);

	$effect(() => {
		if (open) void publicOverview.load();
		else showList = false;
	});
</script>

<Modal bind:open title="" class="max-w-lg">
	{#if evaluation}
		<div class="space-y-6">
			<div class="pr-6">
				<p class="text-[13px] text-muted">{[evaluation.code_matiere, evaluation.titre_matiere].filter(Boolean).join(" · ")}</p>
				<h2 class="text-xl font-bold text-fg leading-snug mt-0.5">{evaluation.description || "Évaluation"}</h2>
				<p class="text-[13px] text-subtle mt-0.5">Coef. {evaluation.coefficient ?? 1}{evaluation.date ? ` · ${formatDateFr(evaluation.date)}` : ""}</p>
			</div>

			<div class="flex items-baseline gap-2">
				<b class="text-6xl leading-none tracking-tight tabular-nums text-fg">{fmt(note)}</b>
				<span class="text-base text-muted">/20</span>
				{#if note !== null && stats.moy !== null}
					<span class="ml-2 text-sm font-semibold {note >= stats.moy ? 'text-emerald-400' : 'text-red-400'}">{signed(note - stats.moy)} vs promo</span>
				{/if}
			</div>

			<section class="rounded-2xl border border-app-border bg-app-card p-4 space-y-3">
				<h3 class="text-sm font-semibold text-fg">Votre position dans la promo</h3>
				{#if scalable && note !== null}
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
			{:else if publicOverview.enabled}
				<section class="space-y-2">
					<button type="button" onclick={() => (showList = !showList)} class="w-full flex items-center justify-between text-left cursor-pointer" aria-expanded={showList}>
						<span class="text-sm font-semibold text-fg">Camarades en mode public <span class="font-normal text-muted">({others.length})</span></span>
						<span class="text-[13px] font-medium text-cyan-400">{showList ? "Masquer" : "Voir la liste"}</span>
					</button>
					{#if showList}
						{#if peers.length}
							<ul class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
								{#each peers as p, i (p.id)}
									<li class={cn("flex items-center gap-3 py-2.5 -mx-4 px-4", p.is_me && "bg-cyan-600/10")}>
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
							<p class="text-xs text-subtle">L'écart est la différence avec la moyenne de la promo.</p>
						{:else}
							<p class="text-[13px] text-muted">Personne en mode public n'a de note pour cette évaluation.</p>
						{/if}
					{/if}
				</section>
			{/if}
		</div>
	{/if}
</Modal>
