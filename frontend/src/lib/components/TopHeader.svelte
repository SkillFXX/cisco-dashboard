<script lang="ts">
	import { auth } from "$lib/stores/auth.svelte";
	import { Plus } from "lucide-svelte";

	let {
		activeTab = "dashboard",
		onOpenAddTask
	}: {
		activeTab: string;
		onOpenAddTask?: () => void;
	} = $props();

	const TITLES: Record<string, string> = {
		dashboard: "Accueil",
		timetable: "Emploi du temps",
		grades: "Notes",
		tasks: "Devoirs",
		absences: "Absences",
		settings: "Paramètres",
		notifications: "Notifications",
		admin: "Administration"
	};
	let pageTitle = $derived(TITLES[activeTab] ?? "Cisco Dashboard");

	let userDisplayName = $derived(() => {
		if (!auth.user) return "Étudiant";
		if (auth.user.full_name && auth.user.full_name.trim()) {
			return `${auth.user.full_name.trim()} `;
		}
		if (auth.user.email) {
			return `${auth.user.email.split("@")[0]} `;
		}
		return "Étudiant";
	});

	let userInitials = $derived(() => {
		if (!auth.user) return "ET";
		const name = (auth.user.full_name || auth.user.email || "ET").trim();
		const parts = name.split(/[\s._@-]+/);
		if (parts.length >= 2 && parts[0] && parts[1]) {
			return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
		}
		return name.slice(0, 2).toUpperCase();
	});
</script>

<header class="h-14 md:h-16 px-4 md:px-8 bg-app-bg flex items-center justify-between sticky top-0 z-20">
	<div class="flex items-center gap-2.5 min-w-0 md:invisible">
		<img src="/icon.png" alt="" class="w-6 h-6 rounded-md object-contain shrink-0 md:hidden" />
		<span class="text-base font-bold text-fg truncate md:hidden">{pageTitle}</span>
	</div>

	<div class="flex items-center gap-2 md:gap-3 shrink-0">
		{#if onOpenAddTask}
			<button
				onclick={onOpenAddTask}
				class="hidden md:flex items-center gap-1.5 px-3.5 py-2 rounded-[10px] bg-cyan-600 hover:bg-cyan-500 text-white text-[13px] font-semibold transition-colors cursor-pointer"
			>
				<Plus class="w-4 h-4" />
				<span>Ajouter un devoir</span>
			</button>
			<button
				onclick={onOpenAddTask}
				class="md:hidden flex items-center justify-center w-9 h-9 rounded-full bg-cyan-600 hover:bg-cyan-500 text-white cursor-pointer"
				aria-label="Ajouter un devoir"
			>
				<Plus class="w-[18px] h-[18px]" />
			</button>
		{/if}

		{#if auth.user?.photo_base64}
			<img
				src={auth.user.photo_base64.startsWith("data:") ? auth.user.photo_base64 : `data:image/jpeg;base64,${auth.user.photo_base64}`}
				alt={userDisplayName()}
				class="w-9 h-9 rounded-full object-cover"
			/>
		{:else}
			<div class="w-9 h-9 rounded-full bg-cyan-600/12 flex items-center justify-center text-[13px] font-bold text-cyan-400" aria-label={userDisplayName()}>
				{userInitials()}
			</div>
		{/if}
	</div>
</header>
