<script lang="ts">
	import { navItems } from "$lib/nav";
	import { subjectColor } from "$lib/utils";

	// Aperçu décoratif de l'accueil (données fictives) : mêmes composants visuels que l'application, sans aucun appel réseau.
	const nav = navItems.filter((i) => i.primary);
	const today = [
		{ from: "09:00", to: "10:30", title: "R110 Anglais", meta: "A104 · Soldevila Lauren", done: true },
		{ from: "13:30", to: "16:45", title: "R107 Programmation", meta: "B207 · Quittet Christophe" }
	];
	const tasks = [
		{ title: "DS Maths du signal", meta: "R113 · salle D015", due: "Demain", tone: "text-red-400" },
		{ title: "DS Réseaux - OSPF", meta: "R101", due: "Jeudi", tone: "text-amber-400" },
		{ title: "Rendre le TP Python", meta: "R107", due: "19 déc.", tone: "text-muted" }
	];

	const DESIGN_WIDTH = 1040;
	let width = $state(0);
	let height = $state(0);
	let scale = $derived(Math.max(0.55, Math.min(1.1, (width + 16) / DESIGN_WIDTH)));
</script>

<div class="preview absolute inset-0 select-none pointer-events-none" aria-hidden="true" bind:clientWidth={width} bind:clientHeight={height}>
	<div
		class="absolute left-0 origin-top-left rounded-tl-2xl border border-r-0 border-app-border bg-app-bg shadow-2xl"
		style="width: {DESIGN_WIDTH}px; top: {height * 0.08}px; height: {(height * 0.92) / scale}px; transform: scale({scale});"
	>
		<div class="flex h-full">
			<div class="w-52 shrink-0 border-r border-app-border bg-app-card p-4 space-y-1 rounded-tl-2xl">
				<div class="flex items-center gap-2.5 px-2 pb-5 pt-1">
					<img src="/icon.png" alt="" class="w-7 h-7 rounded-lg" />
					<span class="font-bold text-[15px] text-fg">Cisco Dashboard</span>
				</div>
				{#each nav as item, i}
					{@const Icon = item.icon}
					<div class="flex items-center gap-3 rounded-[10px] px-3 py-2.5 text-sm font-medium {i === 0 ? 'bg-cyan-600/12 text-cyan-400 font-semibold' : 'text-muted'}">
						<Icon class="w-[18px] h-[18px]" />{item.label}
					</div>
				{/each}
			</div>

			<div class="flex-1 min-w-0 p-8 space-y-7">
				<div>
					<div class="text-3xl font-bold tracking-tight text-fg">Bonjour Camille</div>
					<div class="text-sm text-muted mt-1">Mardi 15 décembre</div>
				</div>

				<div class="grid grid-cols-[1.4fr_1fr] gap-7">
					<div class="space-y-6">
						<div class="space-y-2">
							<div class="text-[13px] font-semibold text-muted">Prochain cours</div>
							<div class="flex items-center gap-3.5 rounded-2xl border border-app-border bg-app-card p-4">
								<span class="w-1 self-stretch rounded-full" style="background:{subjectColor('R107')}"></span>
								<div class="flex-1">
									<div class="text-[17px] font-semibold text-fg">R107 Programmation</div>
									<div class="text-[13px] text-muted">13:30 – 16:45 · Salle B207</div>
								</div>
								<span class="text-sm font-semibold text-cyan-400">dans 2 h 48</span>
							</div>
						</div>
						<div class="space-y-2">
							<div class="text-[13px] font-semibold text-muted">Aujourd'hui</div>
							<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
								{#each today as c}
									<div class="flex items-center gap-3.5 py-3.5">
										<span class="w-11 text-[13px] text-muted leading-tight"><b class="block text-sm font-semibold text-fg">{c.from}</b>{c.to}</span>
										<span class="w-[3px] self-stretch rounded-full" style="background:{subjectColor(c.title)}"></span>
										<span class="flex-1">
											<span class="block font-semibold text-fg">{c.title}</span>
											<span class="block text-[13px] text-muted">{c.meta}</span>
										</span>
										{#if c.done}<span class="text-[13px] text-subtle">Terminé</span>{/if}
									</div>
								{/each}
							</div>
						</div>
					</div>

					<div class="space-y-6">
						<div class="space-y-2">
							<div class="text-[13px] font-semibold text-muted">À faire</div>
							<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
								{#each tasks as t}
									<div class="flex items-center gap-3 py-3.5">
										<span class="w-[22px] h-[22px] rounded-full border-2 border-subtle shrink-0"></span>
										<span class="flex-1 min-w-0">
											<span class="block font-semibold text-fg truncate">{t.title}</span>
											<span class="block text-[13px] text-muted">{t.meta}</span>
										</span>
										<span class="text-[13px] font-semibold {t.tone}">{t.due}</span>
									</div>
								{/each}
							</div>
						</div>
						<div class="flex items-center gap-3 rounded-2xl border border-app-border bg-app-card p-4">
							<div class="flex-1">
								<div class="font-semibold text-fg">Moyenne générale</div>
								<div class="text-[13px] text-muted">Rang 7 sur 66 · promo 11,40</div>
							</div>
							<span class="text-xl font-bold text-fg">12,78</span>
							<span class="text-[13px] font-semibold text-emerald-400">▲ 1,2</span>
						</div>
					</div>
				</div>
			</div>
		</div>
	</div>
</div>

<style>
	.preview {
		-webkit-mask-image: linear-gradient(to right, transparent 0%, #000 12%), linear-gradient(to bottom, #000 80%, transparent 100%);
		mask-image: linear-gradient(to right, transparent 0%, #000 12%), linear-gradient(to bottom, #000 80%, transparent 100%);
		-webkit-mask-composite: source-in;
		mask-composite: intersect;
	}
</style>
