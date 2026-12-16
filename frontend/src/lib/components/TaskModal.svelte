<script lang="ts">
	import Modal from "./Modal.svelte";
	import DateTimePicker from "./DateTimePicker.svelte";
	import { api } from "$lib/api";

	let {
		open = $bindable(false),
		task = null,
		prefill = null,
		onTaskCreated,
		onTaskSaved
	}: {
		open: boolean;
		task?: any;
		prefill?: { subject?: string; event_type?: string; due_date?: string } | null;
		onTaskCreated?: () => void;
		onTaskSaved?: () => void;
	} = $props();

	let title = $state("");
	let description = $state("");
	let subject = $state("");
	let event_type = $state("ds");
	let due_date = $state("");
	let isSubmitting = $state(false);
	let error = $state("");

	// Matieres proposees : celles du releve ScoDoc de l'utilisateur (saisie libre possible).
	let subjectsList = $state<string[]>([]);

	$effect(() => {
		if (!open || subjectsList.length) return;
		api.getGrades()
			.then((data) => {
				subjectsList = (data?.matieres ?? []).map((m: any) => `${m.code} ${m.titre}`.trim()).filter(Boolean);
			})
			.catch(() => {});
	});

	// Rattache un intitule de cours ("R113 Maths du signal-TDB") a la matiere du releve via son code.
	function resolveSubject(raw: string): string {
		const code = raw.match(/^(R\d{3}|SA[EÉ]\s*S?[\d.]+)/i)?.[1]?.toUpperCase().replace(/\s+/g, " ");
		const found = code ? subjectsList.find((s) => s.toUpperCase().startsWith(code)) : undefined;
		return found ?? raw;
	}

	function initDefaultDate() {
		const tomorrow = new Date();
		tomorrow.setDate(tomorrow.getDate() + 1);
		tomorrow.setHours(8, 0, 0, 0);
		due_date = new Date(tomorrow.getTime() - tomorrow.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
	}

	$effect(() => {
		if (open) {
			error = "";
			if (task) {
				title = task.title || "";
				description = task.description || "";
				subject = task.subject || "";
				event_type = task.event_type || (task.category && task.category !== "AUTRES" ? task.category.toLowerCase() : task.category ? "todo" : "ds");
				if (task.due_date) {
					try {
						const d = new Date(task.due_date);
						due_date = new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
					} catch {
						initDefaultDate();
					}
				} else {
					initDefaultDate();
				}
			} else {
				title = "";
				description = "";
				subject = prefill?.subject ? resolveSubject(prefill.subject) : "";
				event_type = prefill?.event_type ?? "ds";
				// dt_start est une heure locale sans fuseau ("2026-11-10T09:00:00") : compatible avec datetime-local
				if (prefill?.due_date) due_date = prefill.due_date.slice(0, 16);
				else initDefaultDate();
			}
		}
	});

	async function handleSubmit(e: SubmitEvent) {
		e.preventDefault();
		isSubmitting = true;
		error = "";

		try {
			if (task && (task.task_id || task.id)) {
				const idToUpdate = task.task_id || (typeof task.id === "number" ? task.id : parseInt(String(task.id).replace("personal-", ""), 10));
				await api.updateTask(idToUpdate, {
					title,
					subject,
					event_type,
					due_date: new Date(due_date).toISOString(),
					description: description.trim() || undefined
				});
			} else {
				await api.createTask({
					title,
					subject,
					event_type,
					due_date: new Date(due_date).toISOString(),
					description: description.trim() || undefined,
					status: "todo"
				});
			}
			open = false;
			title = "";
			description = "";
			if (onTaskSaved) onTaskSaved();
			if (onTaskCreated) onTaskCreated();
		} catch (err: any) {
			error = err.message || "Erreur lors de l'enregistrement du devoir.";
		} finally {
			isSubmitting = false;
		}
	}
</script>

<Modal bind:open title={task ? "Modifier le devoir" : "Nouveau devoir"}>
	<form onsubmit={handleSubmit} class="space-y-5">
		{#if error}
			<p class="rounded-xl bg-red-600/15 p-3 text-sm text-red-400" role="alert">{error}</p>
		{/if}

		<div>
			<label for="task-title" class="sr-only">Titre</label>
			<input
				id="task-title"
				type="text"
				bind:value={title}
				placeholder="Titre (ex. DS Routage OSPF)"
				required
				class="w-full rounded-xl border border-app-border bg-app-surface px-4 py-3 text-base text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none"
			/>
		</div>

		<div>
			<label for="task-date" class="block text-sm font-medium text-fg mb-1.5">Pour quand ?</label>
			<DateTimePicker id="task-date" bind:value={due_date} />
		</div>

		<div>
			<label for="task-subject" class="block text-sm font-medium text-fg mb-1.5">Matière <span class="font-normal text-subtle">(facultatif)</span></label>
			<input
				id="task-subject"
				type="text"
				list="task-subject-list"
				maxlength="100"
				bind:value={subject}
				placeholder="Choisir ou saisir une matière"
				class="w-full rounded-xl border border-app-border bg-app-surface px-4 py-3 text-base text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none"
			/>
			<datalist id="task-subject-list">
				{#each subjectsList as sub}<option value={sub}></option>{/each}
			</datalist>
		</div>

		<div>
			<span class="block text-sm font-medium text-fg mb-1.5">Type</span>
			<div class="flex gap-1.5" role="radiogroup" aria-label="Type de devoir">
				{#each [{ id: "ds", label: "DS" }, { id: "dm", label: "DM" }, { id: "tp", label: "TP" }, { id: "todo", label: "Autre" }] as item}
					<button
						type="button"
						role="radio"
						aria-checked={event_type === item.id}
						onclick={() => (event_type = item.id)}
						class="flex-1 rounded-xl py-2.5 text-sm font-medium cursor-pointer transition-colors {event_type === item.id ? 'bg-cyan-600/12 text-cyan-400 font-semibold' : 'bg-app-surface text-muted hover:text-fg'}"
					>{item.label}</button>
				{/each}
			</div>
		</div>

		<div>
			<label for="task-desc" class="block text-sm font-medium text-fg mb-1.5">Notes <span class="font-normal text-subtle">(facultatif)</span></label>
			<textarea
				id="task-desc"
				bind:value={description}
				rows="2"
				placeholder="Chapitres à réviser, consignes…"
				class="w-full rounded-xl border border-app-border bg-app-surface px-4 py-3 text-base text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none resize-none"
			></textarea>
		</div>

		<button
			type="submit"
			disabled={isSubmitting}
			class="w-full rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-60 text-white font-semibold py-3 cursor-pointer transition-colors"
		>
			{isSubmitting ? "Enregistrement…" : task ? "Enregistrer" : "Ajouter le devoir"}
		</button>
	</form>
</Modal>
