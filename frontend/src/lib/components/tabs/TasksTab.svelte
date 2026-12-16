<script lang="ts">
	import { onMount } from "svelte";
	import Card from "../Card.svelte";
	import DueLabel from "../DueLabel.svelte";
	import Skeleton from "../Skeleton.svelte";
	import TaskModal from "../TaskModal.svelte";
	import { api } from "$lib/api";
	import { formatDateFr, dueText } from "$lib/utils";
	import {
		ListTodo,
		PlusCircle,
		CheckCircle2,
		Circle,
		Trash2,
		Calendar,
		RefreshCw,
		ChevronDown,
		ChevronRight,
		ExternalLink,
		X,
		Clock,
		BookOpen,
		MapPin,
		Check,
		Pencil
	} from "lucide-svelte";

	let {
		onOpenAddTask,
		tasksRefreshTrigger = 0
	}: {
		onOpenAddTask?: () => void;
		tasksRefreshTrigger?: number;
	} = $props();

	let lastTasksTrigger = $state(0);
	$effect(() => {
		if (tasksRefreshTrigger > lastTasksTrigger) {
			lastTasksTrigger = tasksRefreshTrigger;
			loadAllData(false);
		}
	});

	let personalTasks = $state<any[]>([]);
	let moodleAssignments = $state<any[]>([]);
	let timetableEvents = $state<any[]>([]);
	let completedExternalIds = $state<Set<string>>(new Set());

	let isLoading = $state(true);
	let error = $state("");
	let activeCategory = $state<string>("ALL"); // ALL, DS, DM, TP, AUTRES

	// Accordéon pour les 3 catégories
	let isTodoOpen = $state(true);
	let isLongTermOpen = $state(false);
	let isDoneOpen = $state(false);

	// Sidebar tiroir pour le détail d'un devoir
	let selectedTask = $state<any>(null);

	// Modal d'édition d'une tâche personnelle
	let isEditModalOpen = $state(false);
	let taskToEdit = $state<any>(null);

	function computeDaysLeft(isoDateStr: string): number {
		const now = new Date();
		now.setHours(0, 0, 0, 0);
		const dueDate = new Date(isoDateStr);
		const dueDateMidnight = new Date(dueDate);
		dueDateMidnight.setHours(0, 0, 0, 0);
		return Math.round((dueDateMidnight.getTime() - now.getTime()) / (1000 * 3600 * 24));
	}

	function formatFullDate(isoDateStr: string): string {
		if (!isoDateStr) return "--";
		try {
			const d = new Date(isoDateStr);
			return d.toLocaleDateString("fr-FR", {
				weekday: "long",
				day: "numeric",
				month: "long",
				year: "numeric"
			});
		} catch {
			return isoDateStr;
		}
	}

	function formatTime(isoDateStr: string): string {
		if (!isoDateStr) return "";
		try {
			const d = new Date(isoDateStr);
			const hours = d.getHours().toString().padStart(2, "0");
			const minutes = d.getMinutes().toString().padStart(2, "0");
			return `${hours}:${minutes}`;
		} catch {
			return "";
		}
	}

	async function loadAllData(forceRefresh = false) {
		isLoading = true;
		error = "";
		try {
			// Charger le cache local des tâches externes cochées
			let localCompleted: string[] = [];
			if (typeof window !== "undefined") {
				try {
					localCompleted = JSON.parse(localStorage.getItem("cisco_completed_tasks") || "[]");
				} catch {
					localCompleted = [];
				}
			}

			const [pTasks, mData, tData, serverCompleted] = await Promise.all([
				api.getTasks(),
				api.getMoodleAssignments(forceRefresh).catch(() => ({ assignments: [] })),
				api.getTimetableWeek(forceRefresh).catch(() => ({ all_events: [] })),
				api.getCompletedExternalTasks().catch(() => [])
			]);

			personalTasks = pTasks || [];
			moodleAssignments = mData.assignments || [];
			timetableEvents = tData.all_events || [];

			// Fusion des identifiants cochés (serveur + local)
			const mergedSet = new Set<string>([...localCompleted, ...(serverCompleted || [])]);
			completedExternalIds = mergedSet;
			if (typeof window !== "undefined") {
				localStorage.setItem("cisco_completed_tasks", JSON.stringify(Array.from(mergedSet)));
			}
		} catch (err: any) {
			error = err.message || "Erreur lors du chargement des devoirs.";
		} finally {
			isLoading = false;
		}
	}

	async function toggleTask(task: any) {
		const isCurrentlyDone = task.status === "done";
		const newStatus = isCurrentlyDone ? "todo" : "done";

		// Mise à jour optimiste immédiate
		task.status = newStatus;
		if (selectedTask && selectedTask.id === task.id) {
			selectedTask.status = newStatus;
		}

		if (!task.is_personal) {
			const nextSet = new Set(completedExternalIds);
			if (newStatus === "done") {
				nextSet.add(task.id);
			} else {
				nextSet.delete(task.id);
			}
			completedExternalIds = nextSet;
			if (typeof window !== "undefined") {
				localStorage.setItem("cisco_completed_tasks", JSON.stringify(Array.from(nextSet)));
			}
		}

		try {
			await api.toggleItemStatus(task.id, newStatus);
		} catch (err) {
			console.error("Erreur toggle task:", err);
		}
	}

	async function deleteTask(id: number) {
		if (!confirm("Voulez-vous supprimer cette épreuve / tâche ?")) return;
		try {
			await api.deleteTask(id);
			personalTasks = personalTasks.filter((t) => t.id !== id);
			if (selectedTask?.id === `personal-${id}`) {
				selectedTask = null;
			}
		} catch (err) {
			console.error(err);
		}
	}

	onMount(() => {
		loadAllData();

		const handleKeyDown = (e: KeyboardEvent) => {
			if (e.key === "Escape") {
				selectedTask = null;
			}
		};
		window.addEventListener("keydown", handleKeyDown);
		return () => window.removeEventListener("keydown", handleKeyDown);
	});

	// Liste unifiée de tous les devoirs
	let allUnifiedItems = $derived(() => {
		// 1. Tâches personnelles
		const personal = personalTasks.map((t) => {
			const daysLeft = computeDaysLeft(t.due_date);
			let cat = "AUTRES";
			if (t.event_type === "ds") cat = "DS";
			else if (t.event_type === "dm") cat = "DM";
			else if (t.event_type === "tp") cat = "TP";

			return {
				id: `personal-${t.id}`,
				task_id: t.id,
				title: t.title,
				subject: t.subject || "Personnel",
				category: cat,
				due_date: t.due_date,
				days_left: daysLeft,
				status: t.status || "todo",
				description: t.description,
				is_personal: true,
				source: "personal"
			};
		});

		// 2. Moodle (automatiquement dans DM)
		const moodle = moodleAssignments.map((m) => {
			const itemId = `moodle-${m.id}`;
			const isDone = completedExternalIds.has(itemId);
			const daysLeft = m.days_left !== undefined ? m.days_left : computeDaysLeft(m.duedate);

			return {
				id: itemId,
				title: m.name,
				subject: m.course_name || "Moodle",
				category: "DM",
				due_date: m.duedate,
				days_left: daysLeft,
				status: isDone ? "done" : "todo",
				description: m.description,
				url: m.url,
				is_personal: false,
				source: "moodle"
			};
		});

		// 3. Timetable Calendrier (avec tag DS)
		const timetableDs = (timetableEvents || [])
			.filter((e) => e.type === "DS")
			.map((e) => {
				const itemId = `timetable-${e.id || e.dt_start}`;
				const isDone = completedExternalIds.has(itemId);
				const daysLeft = computeDaysLeft(e.dt_start || e.date);
				const rawRoom = (e.location || "").trim();
				const room = rawRoom ? (rawRoom.toLowerCase().startsWith("salle") ? rawRoom : `Salle ${rawRoom}`) : "Salle non précisée";

				return {
					id: itemId,
					title: e.title || "Contrôle DS",
					subject: "DS",
					category: "DS",
					due_date: e.dt_start || e.date,
					days_left: daysLeft,
					status: isDone ? "done" : "todo",
					description: room,
					is_personal: false,
					source: "timetable",
					start_time: e.start_time,
					end_time: e.end_time,
					location: room
				};
			});

		return [...personal, ...moodle, ...timetableDs];
	});

	// Filtrage par catégorie sélectionnée (Toutes, DS, DM, TP, Autres)
	let filteredItems = $derived(() => {
		// Les devoirs dont l'échéance est antérieure à aujourd'hui ne sont plus affichés
		const items = allUnifiedItems().filter((i) => i.days_left >= 0);
		if (activeCategory === "ALL") return items;
		return items.filter((i) => i.category === activeCategory);
	});

	// Répartition dans les 3 groupes
	let todoItems = $derived(() => {
		return filteredItems()
			.filter((i) => i.status !== "done" && i.days_left <= 30)
			.sort((a, b) => a.days_left - b.days_left);
	});

	let longTermItems = $derived(() => {
		return filteredItems()
			.filter((i) => i.status !== "done" && i.days_left > 30)
			.sort((a, b) => a.days_left - b.days_left);
	});

	let doneItems = $derived(() => {
		return filteredItems()
			.filter((i) => i.status === "done")
			.sort((a, b) => b.days_left - a.days_left);
	});
</script>

<div class="space-y-6 relative max-w-3xl min-w-0">
	<!-- Filtres + actualisation -->
	<div class="flex items-center justify-between gap-3">
		<div class="flex items-center gap-1.5 overflow-x-auto scrollbar-none" role="tablist" aria-label="Catégorie">
			{#each [{ id: "ALL", label: "Tous" }, { id: "DS", label: "DS" }, { id: "DM", label: "DM" }, { id: "TP", label: "TP" }, { id: "AUTRES", label: "Autres" }] as cat}
				<button
					type="button"
					role="tab"
					aria-selected={activeCategory === cat.id}
					onclick={() => (activeCategory = cat.id)}
					class="px-3.5 py-1.5 rounded-full text-sm font-medium whitespace-nowrap cursor-pointer transition-colors {activeCategory === cat.id
						? 'bg-cyan-600/12 text-cyan-400'
						: 'text-muted hover:text-fg hover:bg-app-hover'}"
				>{cat.label}</button>
			{/each}
		</div>
		<button
			type="button"
			onclick={() => loadAllData(true)}
			disabled={isLoading}
			class="p-2 rounded-xl bg-app-card border border-app-border text-muted hover:text-fg cursor-pointer shrink-0"
			aria-label="Actualiser les devoirs"
		>
			<RefreshCw class="w-4 h-4 {isLoading ? 'animate-spin text-cyan-400' : ''}" />
		</button>
	</div>

	{#if isLoading && personalTasks.length === 0 && moodleAssignments.length === 0}
		<div class="space-y-3">{#each Array(4) as _}<Skeleton class="h-16 w-full rounded-2xl" />{/each}</div>
	{:else if error}
		<div class="rounded-xl border border-app-border bg-app-card p-5 space-y-3">
			<p class="text-sm text-fg">{error}</p>
			<button type="button" onclick={() => loadAllData(true)} class="text-sm font-semibold text-cyan-400 cursor-pointer">Réessayer</button>
		</div>
	{:else}
		{#snippet row(item: any)}
			{@const done = item.status === "done"}
			<div class="flex items-center gap-3 py-3.5">
				<button
					type="button"
					onclick={() => toggleTask(item)}
					aria-label={done ? `Remettre « ${item.title} » à faire` : `Marquer « ${item.title} » comme fait`}
					class="w-[22px] h-[22px] rounded-full border-2 shrink-0 cursor-pointer flex items-center justify-center {done ? 'bg-cyan-600 border-cyan-600 text-white' : 'border-subtle hover:border-cyan-500'}"
				>
					{#if done}<Check class="w-3.5 h-3.5" />{/if}
				</button>
				<button type="button" onclick={() => (selectedTask = item)} class="min-w-0 flex-1 text-left cursor-pointer">
					<span class="block font-semibold truncate {done ? 'text-muted line-through' : 'text-fg'}">{item.title}</span>
					<span class="block text-[13px] text-muted truncate">{[item.subject, item.category !== "AUTRES" && item.category !== item.subject ? item.category : ""].filter(Boolean).join(" · ")}</span>
				</button>
				<span class="text-[13px] font-semibold whitespace-nowrap {done ? 'text-subtle font-medium' : item.days_left <= 0 ? 'text-red-400' : item.days_left === 1 ? 'text-amber-400' : 'text-muted font-medium'}">{dueText(item.days_left, item.due_date)}</span>
			</div>
		{/snippet}

		{#each [
			{ title: "Aujourd'hui", items: todoItems().filter((i) => i.days_left <= 0) },
			{ title: "Demain", items: todoItems().filter((i) => i.days_left === 1) },
			{ title: "Cette semaine", items: todoItems().filter((i) => i.days_left >= 2 && i.days_left <= 7) },
			{ title: "Plus tard", items: [...todoItems().filter((i) => i.days_left > 7), ...longTermItems()] }
		] as group}
			{#if group.items.length}
				<section class="space-y-2">
					<h2 class="text-[13px] font-semibold text-muted">{group.title}</h2>
					<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
						{#each group.items as item (item.id)}{@render row(item)}{/each}
					</div>
				</section>
			{/if}
		{/each}

		{#if todoItems().length + longTermItems().length === 0}
			<p class="rounded-2xl border border-app-border bg-app-card p-6 text-sm text-muted text-center">Rien à faire pour le moment. 🎉</p>
		{/if}

		{#if doneItems().length}
			<section class="space-y-2">
				<button type="button" onclick={() => (isDoneOpen = !isDoneOpen)} class="flex items-center gap-1.5 text-[13px] font-semibold text-muted cursor-pointer" aria-expanded={isDoneOpen}>
					Terminés ({doneItems().length})
					<ChevronDown class="w-4 h-4 transition-transform {isDoneOpen ? 'rotate-180' : ''}" />
				</button>
				{#if isDoneOpen}
					<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
						{#each doneItems() as item (item.id)}{@render row(item)}{/each}
					</div>
				{/if}
			</section>
		{/if}
	{/if}

	<!-- Sidebar latérale à droite (Détail du devoir) -->
	{#if selectedTask}
		<div class="fixed inset-0 z-50 flex justify-end">
			<!-- Fond sombre cliquable pour fermer -->
			<button
				type="button"
				aria-label="Fermer"
				onclick={() => (selectedTask = null)}
				class="fixed inset-0 bg-black/60 backdrop-blur-xs transition-opacity cursor-pointer border-none"
			></button>

			<!-- Panneau latéral coulissant -->
			<div
				class="relative w-full max-w-md h-full bg-app-card border-l border-app-border shadow-2xl flex flex-col z-10 overflow-y-auto"
			>
				<!-- En-tête du volet -->
				<div class="flex items-center justify-between p-5 border-b border-app-border">
					<div>
						<h2 class="text-base font-bold text-fg">Détail du devoir</h2>
						<p class="text-xs text-muted mt-0.5">{selectedTask.subject}</p>
					</div>
					<button
						type="button"
						onclick={() => (selectedTask = null)}
						class="p-1.5 rounded-lg text-muted hover:text-fg hover:bg-fg/[0.05] transition-colors cursor-pointer"
						aria-label="Fermer"
					>
						<X class="w-5 h-5" />
					</button>
				</div>

				<!-- Corps du volet -->
				<div class="p-6 space-y-6 flex-1">
					<!-- Badge catégorie et titre -->
					<div class="space-y-3">
						<div class="flex items-center gap-2">
							{#if selectedTask.category === 'DS'}
								<span class="rounded-md px-2 py-0.5 text-[11px] font-semibold bg-c-ds/15 text-c-ds">
									DS
								</span>
							{:else if selectedTask.category === 'DM'}
								<span class="rounded-md px-2 py-0.5 text-[11px] font-semibold bg-c-td/15 text-c-td">
									DM
								</span>
							{:else if selectedTask.category === 'TP'}
								<span class="rounded-md px-2 py-0.5 text-[11px] font-semibold bg-c-tp/15 text-c-tp">
									TP
								</span>
							{:else}
								<span class="rounded-full px-3 py-1 text-xs font-semibold bg-app-raised2 text-fg">
									Autres
								</span>
							{/if}

							{#if selectedTask.source === "moodle"}
								<span class="rounded-full px-2.5 py-0.5 text-xs font-medium bg-app-raised text-cyan-400">
									Moodle
								</span>
							{:else if selectedTask.source === "timetable"}
								<span class="rounded-full px-2.5 py-0.5 text-xs font-medium bg-app-raised text-rose-400">
									Calendrier
								</span>
							{/if}
						</div>

						<h3 class="text-lg font-bold text-fg leading-snug">
							{selectedTask.title}
						</h3>
					</div>

					<!-- Statut actuel et bouton de bascule -->
					<div class="p-4 rounded-xl bg-app-surface border border-app-border flex items-center justify-between">
						<div>
							<div class="text-[11px] text-muted uppercase font-semibold">Statut actuel</div>
							<div class="text-xs font-bold mt-0.5 text-fg">
								{selectedTask.status === 'done' ? 'Terminé' : 'À faire'}
							</div>
						</div>
						<button
							type="button"
							onclick={() => toggleTask(selectedTask)}
							class="px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer {selectedTask.status === 'done' ? 'bg-app-raised hover:bg-app-raised2 text-muted' : 'bg-emerald-600 hover:bg-emerald-500 text-white'}"
						>
							{#if selectedTask.status === 'done'}
								Marquer à faire
							{:else}
								Marquer comme fait
							{/if}
						</button>
					</div>

					<!-- Carte Date et Délai -->
					<div class="p-4 rounded-xl bg-app-surface border border-app-border space-y-3">
						<div class="flex items-center justify-between text-xs">
							<span class="text-muted flex items-center gap-1.5">
								<Calendar class="w-4 h-4 text-cyan-400" />
								<span>Date limite</span>
							</span>
							<span class="font-bold text-fg capitalize">
								{formatFullDate(selectedTask.due_date)}
							</span>
						</div>

						{#if formatTime(selectedTask.due_date)}
							<div class="flex items-center justify-between text-xs pt-2 border-t border-app-border">
								<span class="text-muted flex items-center gap-1.5">
									<Clock class="w-4 h-4 text-cyan-400" />
									<span>Heure d'échéance</span>
								</span>
								<span class="font-bold text-fg">
									{formatTime(selectedTask.due_date)}
								</span>
							</div>
						{/if}

						<div class="flex items-center justify-between text-xs pt-2 border-t border-app-border">
							<span class="text-muted">Temps restant</span>
							<span class="font-bold text-fg">
								{#if selectedTask.status === 'done'}
									Validé
								{:else}
									<DueLabel daysLeft={selectedTask.days_left} long />
								{/if}
							</span>
						</div>
					</div>

					<!-- Consignes / Description -->
					{#if selectedTask.description}
						<div class="space-y-1.5">
							<h4 class="text-xs font-bold text-muted uppercase tracking-wider">
								{selectedTask.source === "timetable" ? "Salle" : "Consignes / Détails"}
							</h4>
							<div class="p-4 rounded-xl bg-app-surface border border-app-border text-xs text-muted whitespace-pre-line leading-relaxed max-h-60 overflow-y-auto">
								{selectedTask.description}
							</div>
						</div>
					{/if}

					<!-- Lien direct Moodle -->
					{#if selectedTask.source === "moodle" && selectedTask.url}
						<div class="space-y-2 pt-2">
							<a
								href={selectedTask.url}
								target="_blank"
								rel="noopener noreferrer"
								class="flex items-center justify-center gap-2 w-full py-2.5 px-4 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-semibold text-xs transition-all shadow-xs cursor-pointer"
							>
								<ExternalLink class="w-4 h-4" />
								<span>Ouvrir sur Moodle</span>
							</a>
							<p class="text-[11px] text-subtle text-center">
								Ouvre directement la page de dépôt ou le cours correspondant sur Moodle.
							</p>
						</div>
					{/if}

					<!-- Modification et Suppression si tâche personnelle -->
					{#if selectedTask.is_personal}
						<div class="pt-4 border-t border-app-border space-y-2">
							<button
								type="button"
								onclick={() => {
									taskToEdit = selectedTask;
									isEditModalOpen = true;
								}}
								class="flex items-center justify-center gap-2 w-full py-2.5 px-4 rounded-xl bg-fg/[0.06] hover:bg-fg/[0.1] text-fg font-semibold text-xs transition-all border border-app-border cursor-pointer"
							>
								<Pencil class="w-4 h-4 text-cyan-400" />
								<span>Modifier ce devoir</span>
							</button>

							<button
								type="button"
								onclick={() => deleteTask(selectedTask.task_id)}
								class="flex items-center justify-center gap-2 w-full py-2 px-4 rounded-xl hover:bg-red-600/10 text-muted hover:text-red-400 font-medium text-xs transition-all cursor-pointer"
							>
								<Trash2 class="w-4 h-4" />
								<span>Supprimer cette épreuve / tâche</span>
							</button>
						</div>
					{/if}
				</div>
			</div>
		</div>
	{/if}

	<!-- Modal de modification de devoir personnel -->
	<TaskModal
		bind:open={isEditModalOpen}
		task={taskToEdit}
		onTaskSaved={() => {
			loadAllData(true);
			selectedTask = null;
		}}
	/>
</div>
