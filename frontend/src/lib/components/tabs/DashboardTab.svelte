<script lang="ts">
	import { onMount } from "svelte";
	import { api } from "$lib/api";
	import { auth } from "$lib/stores/auth.svelte";
	import { formatGrade, subjectColor, dueText } from "$lib/utils";
	import Skeleton from "../Skeleton.svelte";
	import CourseDetailModal from "../CourseDetailModal.svelte";
	import { AlertTriangle, ChevronRight } from "lucide-svelte";

	let {
		onOpenAddTask,
		onNavigate,
		onAddTaskForCourse,
		tasksRefreshTrigger = 0
	}: {
		onAddTaskForCourse?: (course: any) => void;
		onOpenAddTask?: () => void;
		onNavigate?: (tab: string) => void;
		tasksRefreshTrigger?: number;
	} = $props();

	let overview = $state<any>(null);
	let trend = $state<number | null>(null);
	let isLoading = $state(true);
	let error = $state("");

	let lastTrigger = $state(0);
	$effect(() => {
		if (tasksRefreshTrigger > lastTrigger) {
			lastTrigger = tasksRefreshTrigger;
			void load(true);
		}
	});

	async function load(silent = false) {
		if (!silent) isLoading = true;
		error = "";
		try {
			overview = await api.getDashboardOverview(false);
			api.getGradeHistory()
				.then((h) => {
					const values = h.filter((p) => p.moyenne != null).map((p) => p.moyenne as number);
					trend = values.length > 1 ? Math.round((values[values.length - 1] - values[0]) * 100) / 100 : null;
				})
				.catch(() => {});
			if (overview?.user?.photo_base64 && auth.user) {
				auth.user.photo_base64 = overview.user.photo_base64;
				try {
					localStorage.setItem("cisco_user", JSON.stringify(auth.user));
				} catch {
					// stockage indisponible
				}
			}
		} catch (err: any) {
			error = err.message || "Impossible de charger les données.";
		} finally {
			isLoading = false;
		}
	}

	async function toggleTask(task: any) {
		const done = task.status === "done" || task.done;
		task.done = !done;
		task.status = done ? "todo" : "done";
		try {
			await api.toggleItemStatus(task.id, task.status);
			await load(true);
		} catch (e) {
			console.error(e);
		}
	}

	onMount(() => {
		void load();
	});

	let selectedCourse = $state<any>(null);
	let courseOpen = $state(false);
	function openCourse(course: any) {
		selectedCourse = course;
		courseOpen = true;
	}

	const now = new Date();
	const nowHm = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
	const today = new Intl.DateTimeFormat("fr-FR", { weekday: "long", day: "numeric", month: "long" }).format(now).replace(/^./, (c) => c.toUpperCase());
	const firstName = $derived((auth.user?.full_name || "").trim().split(/\s+/)[0] || "");

	// Le cours en cours, sinon le prochain
	let focus = $derived(overview?.current_course ?? overview?.next_course ?? null);
	let focusLive = $derived(!!overview?.current_course);
	let focusWhen = $derived.by(() => {
		if (!focus) return "";
		if (focusLive) return `jusqu'à ${focus.end_time}`;
		if (focus.dt_start) {
			const min = Math.round((new Date(focus.dt_start).getTime() - Date.now()) / 60000);
			if (min > 0 && min < 24 * 60) return min < 60 ? `dans ${min} min` : `dans ${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")}`;
		}
		return focus.day_name ? `${focus.day_name} à ${focus.start_time}` : `à ${focus.start_time}`;
	});

	let schedule = $derived<any[]>(overview?.today_schedule ?? []);
	let tasks = $derived<any[]>((overview?.upcoming_tasks ?? []).filter((t: any) => !(t.status === "done" || t.done)).slice(0, 4));
	let unjustified = $derived(overview?.absences?.injustifiees_demi_journees ?? overview?.absences?.injustifiees_nb ?? 0);
	let stats = $derived(overview?.stats ?? null);
	const meta = (c: any) => [c.location, c.teacher].filter(Boolean).join(" · ");
</script>

<div class="max-w-5xl space-y-8 min-w-0">
	<header class="hidden md:block">
		<h1 class="text-3xl font-bold tracking-tight text-fg">Bonjour{firstName ? ` ${firstName}` : ""}</h1>
		<p class="text-sm text-muted mt-1">{today}</p>
	</header>
	<p class="md:hidden text-sm text-muted -mt-2">{today}</p>

	{#if error && !overview}
		<div class="rounded-xl border border-app-border bg-app-card p-5 space-y-3">
			<p class="text-sm text-fg">{error}</p>
			<button type="button" onclick={() => load()} class="text-sm font-semibold text-cyan-400 cursor-pointer">Réessayer</button>
		</div>
	{:else if isLoading && !overview}
		<div class="space-y-6">
			{#each Array(3) as _}<Skeleton class="h-24 w-full rounded-2xl" />{/each}
		</div>
	{:else}
		<div class="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] items-start">
			<div class="space-y-8 min-w-0">
				<section class="space-y-2">
					<h2 class="text-[13px] font-semibold text-muted">{focusLive ? "En ce moment" : "Prochain cours"}</h2>
					{#if focus}
						<button
							type="button"
							onclick={() => openCourse(focus)}
							class="w-full flex items-center gap-3.5 rounded-2xl border border-app-border bg-app-card p-4 text-left cursor-pointer hover:bg-app-hover transition-colors"
						>
							<span class="w-1 self-stretch rounded-full" style="background:{subjectColor(focus.title)}"></span>
							<span class="min-w-0 flex-1">
								<span class="block text-[17px] font-semibold text-fg truncate">{focus.title}</span>
								<span class="block text-[13px] text-muted truncate">{focus.start_time} – {focus.end_time}{meta(focus) ? ` · ${meta(focus)}` : ""}</span>
							</span>
							<span class="text-sm font-semibold text-cyan-400 whitespace-nowrap">{focusWhen}</span>
						</button>
					{:else}
						<p class="rounded-2xl border border-app-border bg-app-card p-4 text-sm text-muted">Aucun cours à venir.</p>
					{/if}
				</section>

				<section class="space-y-2">
					<div class="flex items-baseline justify-between">
						<h2 class="text-[13px] font-semibold text-muted">Aujourd'hui</h2>
						<button type="button" onclick={() => onNavigate?.("timetable")} class="text-[13px] font-medium text-cyan-400 cursor-pointer">Voir l'emploi du temps</button>
					</div>
					<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
						{#each schedule as c (c.id)}
							<button type="button" onclick={() => openCourse(c)} class="w-full flex items-center gap-3.5 py-3.5 text-left cursor-pointer">
								<span class="w-11 shrink-0 text-[13px] text-muted tabular-nums leading-tight">
									<b class="block text-sm font-semibold text-fg">{c.start_time}</b>{c.end_time}
								</span>
								<span class="w-[3px] self-stretch rounded-full" style="background:{subjectColor(c.title)}"></span>
								<span class="min-w-0 flex-1">
									<span class="block font-semibold text-fg truncate">{c.title}</span>
									<span class="block text-[13px] text-muted truncate">{meta(c)}</span>
								</span>
								{#if c.end_time <= nowHm}<span class="text-[13px] text-subtle">Terminé</span>{/if}
							</button>
						{:else}
							<p class="py-5 text-sm text-muted">Pas de cours aujourd'hui.</p>
						{/each}
					</div>
				</section>
			</div>

			<div class="space-y-8 min-w-0">
				<section class="space-y-2">
					<div class="flex items-baseline justify-between">
						<h2 class="text-[13px] font-semibold text-muted">À faire</h2>
						<button type="button" onclick={() => onNavigate?.("tasks")} class="text-[13px] font-medium text-cyan-400 cursor-pointer">Tout voir</button>
					</div>
					<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
						{#each tasks as t (t.id)}
							{@const label = dueText(t.days_left, t.due_date)}
							<div class="flex items-center gap-3 py-3.5">
								<button
									type="button"
									onclick={() => toggleTask(t)}
									aria-label="Marquer « {t.title} » comme fait"
									class="w-[22px] h-[22px] rounded-full border-2 border-subtle shrink-0 cursor-pointer hover:border-cyan-500"
								></button>
								<span class="min-w-0 flex-1">
									<span class="block font-semibold text-fg truncate">{t.title}</span>
									<span class="block text-[13px] text-muted truncate">{t.description || t.subject || ""}</span>
								</span>
								<span class="text-[13px] font-semibold whitespace-nowrap {t.days_left <= 0 ? 'text-red-400' : t.days_left === 1 ? 'text-amber-400' : 'text-muted font-medium'}">{label}</span>
							</div>
						{:else}
							<p class="py-5 text-sm text-muted">Rien à faire pour le moment.</p>
						{/each}
					</div>
				</section>

				<section class="space-y-2">
					<h2 class="text-[13px] font-semibold text-muted">Notes</h2>
					<button
						type="button"
						onclick={() => onNavigate?.("grades")}
						class="w-full flex items-center gap-3 rounded-2xl border border-app-border bg-app-card p-4 text-left cursor-pointer hover:bg-app-hover transition-colors"
					>
						<span class="min-w-0 flex-1">
							<span class="block font-semibold text-fg">Moyenne générale</span>
							<span class="block text-[13px] text-muted">
								{#if stats?.rang}Rang {stats.rang} sur {stats.total_promo ?? "?"}{/if}{#if stats?.moy_promo != null} · promo {formatGrade(stats.moy_promo)}{/if}
							</span>
						</span>
						<span class="text-xl font-bold tabular-nums text-fg">{formatGrade(stats?.moyenne_generale)}</span>
						{#if trend !== null && trend !== 0}
							<span class="text-[13px] font-semibold {trend > 0 ? 'text-emerald-400' : 'text-red-400'}">{trend > 0 ? "▲" : "▼"} {String(Math.abs(trend)).replace(".", ",")}</span>
						{/if}
						<ChevronRight class="w-[18px] h-[18px] text-subtle shrink-0" />
					</button>
				</section>

				{#if unjustified > 0}
					<button
						type="button"
						onclick={() => onNavigate?.("absences")}
						class="w-full flex items-center gap-3 rounded-xl border border-app-border bg-app-card px-4 py-3 text-sm text-left cursor-pointer hover:bg-app-hover"
					>
						<AlertTriangle class="w-[18px] h-[18px] text-amber-400 shrink-0" />
						<span class="flex-1 text-fg">{unjustified} absence{unjustified > 1 ? "s" : ""} à justifier</span>
						<span class="font-semibold text-cyan-400">Voir</span>
					</button>
				{/if}
			</div>
		</div>
	{/if}
</div>

<CourseDetailModal bind:open={courseOpen} course={selectedCourse} onAddTask={onAddTaskForCourse} />
