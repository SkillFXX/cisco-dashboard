<script lang="ts">
	import { cn, formatGrade } from "$lib/utils";
	import { publicOverview } from "$lib/stores/publicOverview.svelte";
	import Avatar from "./Avatar.svelte";

	// Où se situent les étudiants en mode public : une échelle simple, puis la liste classée.
	let { metric = "moyenne", promoAverage = null }: { metric?: "moyenne" | "rang"; promoAverage?: number | null } = $props();

	$effect(() => {
		void publicOverview.load();
	});

	let students = $derived(publicOverview.students.filter((s) => s.moyenne_generale != null || s.rang != null));
	let byRank = $derived([...students].sort((a, b) => (a.rang ?? 1e9) - (b.rang ?? 1e9) || (b.moyenne_generale ?? 0) - (a.moyenne_generale ?? 0)));
	let others = $derived(students.filter((s) => !s.is_me));
	let me = $derived(students.find((s) => s.is_me) ?? null);
	const pct = (v: number) => `${Math.min(100, Math.max(0, (v / 20) * 100))}%`;
</script>

<div class="space-y-5">
	{#if publicOverview.loaded && !publicOverview.enabled}
		<div class="py-8 text-center text-sm text-muted space-y-2">
			<p>Activez le mode public pour voir où se situent les autres étudiants de votre promo.</p>
			<button type="button" onclick={() => window.dispatchEvent(new CustomEvent("cisco:goto", { detail: "settings" }))} class="text-cyan-400 font-medium cursor-pointer">Ouvrir les paramètres</button>
		</div>
	{:else if !publicOverview.loaded}
		<p class="py-8 text-center text-sm text-subtle">Chargement…</p>
	{:else}
		{#if metric === "moyenne"}
			<div class="relative h-7 mx-1 mt-5" role="img" aria-label="Moyennes des étudiants sur l'échelle de 0 à 20">
				<div class="absolute inset-x-0 top-3 h-1 rounded-full bg-app-raised"></div>
				{#if promoAverage != null}
					<div class="absolute top-1.5 w-0.5 h-4 bg-fg/70" style="left:{pct(promoAverage)}"></div>
					<span class="absolute -top-4 -translate-x-1/2 text-[11px] text-muted whitespace-nowrap" style="left:{pct(promoAverage)}">Promo {formatGrade(promoAverage)}</span>
				{/if}
				{#each others as s (s.id)}
					{#if s.moyenne_generale != null}
						<span class="absolute top-[7px] w-3.5 h-3.5 -ml-[7px] rounded-full bg-app-card border-2 border-subtle" style="left:{pct(s.moyenne_generale)}" title="{s.name} · {formatGrade(s.moyenne_generale)}"></span>
					{/if}
				{/each}
				{#if me?.moyenne_generale != null}
					<span class="absolute top-[5px] w-[18px] h-[18px] -ml-[9px] rounded-full bg-cyan-600 border-[3px] border-app-card ring-1 ring-cyan-600" style="left:{pct(me.moyenne_generale)}"></span>
				{/if}
			</div>
			<div class="flex justify-between text-[11px] text-subtle mx-1 -mt-3">
				{#each [0, 5, 10, 15, 20] as t}<span>{t}</span>{/each}
			</div>
		{/if}

		<ul class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
			{#each byRank as s (s.id)}
				<li class={cn("flex items-center gap-3 py-2.5 -mx-4 px-4", s.is_me && "bg-cyan-600/10")}>
					<span class="w-8 text-[13px] text-subtle tabular-nums">{s.rang ? `#${s.rang}` : "–"}</span>
					<Avatar photo={s.photo} name={s.name} me={s.is_me} size={24} />
					<span class="flex-1 min-w-0 truncate text-sm text-fg {s.is_me ? 'font-semibold' : ''}">{s.is_me ? "Vous" : s.name}</span>
					<span class="text-xs text-subtle">{s.total_promo ? `sur ${s.total_promo}` : ""}</span>
					<span class="w-14 text-right font-bold tabular-nums text-fg">{formatGrade(s.moyenne_generale)}</span>
				</li>
			{/each}
		</ul>
		{#if !others.length}
			<p class="text-[13px] text-muted">Aucun autre étudiant de votre promo n'a activé le mode public pour l'instant.</p>
		{/if}
	{/if}
</div>
