<script lang="ts">
	import { Clock, MapPin, User as UserIcon, Users, Plus } from "lucide-svelte";
	import { api } from "$lib/api";
	import { subjectColor } from "$lib/utils";
	import Modal from "./Modal.svelte";

	let {
		course,
		open = $bindable(false),
		events = undefined,
		onAddTask
	}: {
		course: any;
		open: boolean;
		events?: any[];
		onAddTask?: (course: any) => void;
	} = $props();

	let showUpcoming = $state(false);
	let fetchedEvents = $state<any[] | null>(null);
	let loadingEvents = $state(false);

	async function toggleUpcoming() {
		showUpcoming = !showUpcoming;
		if (showUpcoming && !events && !fetchedEvents) {
			loadingEvents = true;
			try {
				fetchedEvents = (await api.getTimetableWeek()).all_events || [];
			} catch {
				fetchedEvents = [];
			} finally {
				loadingEvents = false;
			}
		}
	}

	$effect(() => {
		if (!open) showUpcoming = false;
	});

	let upcoming = $derived(() => {
		const list = events ?? fetchedEvents ?? [];
		const localNow = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 19);
		return list
			.filter((e: any) => e.title === course?.title && e.id !== course?.id && e.dt_start > course?.dt_start && e.dt_start > localNow)
			.sort((a: any, b: any) => a.dt_start.localeCompare(b.dt_start))
			.slice(0, 8);
	});

	function shortDate(iso: string): string {
		const [y, m, d] = iso.split("-").map(Number);
		return new Date(y, m - 1, d, 12).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" });
	}

	function fullDate(iso: string): string {
		if (!iso) return "";
		const [y, m, d] = iso.split("-").map(Number);
		return new Date(y, m - 1, d, 12).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" }).replace(/^./, (c) => c.toUpperCase());
	}

	function addTask() {
		open = false;
		onAddTask?.(course);
	}
</script>

<Modal bind:open title="">
	{#if course}
		<div class="space-y-5">
			<div class="flex gap-3 pr-8">
				<span class="w-1 self-stretch rounded-full shrink-0" style="background:{subjectColor(course.title)}"></span>
				<div class="min-w-0">
					<h2 class="text-xl font-bold text-fg leading-snug">{course.title}</h2>
					<p class="text-sm text-muted mt-0.5">{[course.type, fullDate(course.date)].filter(Boolean).join(" · ")}{course.is_current ? " · En cours" : ""}</p>
				</div>
			</div>

			<ul class="space-y-3 text-[15px] text-fg">
				<li class="flex items-center gap-3"><Clock class="w-[18px] h-[18px] text-subtle shrink-0" />{course.start_time} – {course.end_time}<span class="text-muted">· {course.duration_minutes} min</span></li>
				<li class="flex items-center gap-3"><MapPin class="w-[18px] h-[18px] text-subtle shrink-0" />{course.location || "Salle non précisée"}</li>
				<li class="flex items-center gap-3"><UserIcon class="w-[18px] h-[18px] text-subtle shrink-0" />{course.teacher || "Enseignant non précisé"}</li>
				{#if course.group}<li class="flex items-center gap-3"><Users class="w-[18px] h-[18px] text-subtle shrink-0" />{course.group}</li>{/if}
			</ul>

			{#if onAddTask}
				<button type="button" onclick={addTask} class="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-semibold py-3 cursor-pointer transition-colors">
					<Plus class="w-4 h-4" /> Ajouter un devoir pour ce cours
				</button>
			{/if}

			<div>
				<button type="button" onclick={toggleUpcoming} aria-expanded={showUpcoming} class="text-sm font-medium text-cyan-400 cursor-pointer">
					{showUpcoming ? "Masquer les prochaines séances" : "Voir les prochaines séances"}
				</button>
				{#if showUpcoming}
					<ul class="mt-2 divide-y divide-app-border text-sm">
						{#if loadingEvents}
							<li class="py-2 text-muted">Chargement…</li>
						{:else if upcoming().length === 0}
							<li class="py-2 text-muted">Aucune autre séance prévue pour ce cours.</li>
						{:else}
							{#each upcoming() as s}
								<li class="flex items-center gap-3 py-2">
									<span class="w-24 shrink-0 font-semibold text-fg capitalize">{shortDate(s.date)}</span>
									<span class="text-muted shrink-0">{s.start_time} – {s.end_time}</span>
									<span class="text-subtle truncate">{s.location}</span>
								</li>
							{/each}
						{/if}
					</ul>
				{/if}
			</div>
		</div>
	{/if}
</Modal>
