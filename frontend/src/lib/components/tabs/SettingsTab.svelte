<script lang="ts">
	import { onMount } from "svelte";
	import Skeleton from "../Skeleton.svelte";
	import Modal from "../Modal.svelte";
	import PublicModeCard from "../PublicModeCard.svelte";
	import { theme, type ThemeMode } from "$lib/stores/theme.svelte";
	import { api } from "$lib/api";
	import { auth } from "$lib/stores/auth.svelte";
	import { FileText, BookOpen, Calendar, Palette, Webhook, Sparkles, Users, User, ChevronRight, Check, AlertCircle, LogOut } from "lucide-svelte";

	// Profile state
	let email = $state(auth.user?.email || "");
	let current_password = $state("");
	let new_password = $state("");
	let isSavingProfile = $state(false);
	let profileSuccessMsg = $state("");
	let profileErrorMsg = $state("");

	// Services state
	let scodoc_url = $state("");
	let scodoc_username = $state("");
	let scodoc_password = $state("");
	let scodoc_configured = $state(false);
	let scodoc_verified = $state(false);
	let scodoc_last_error = $state("");

	let moodle_url = $state("");
	let moodle_username = $state("");
	let moodle_password = $state("");
	let moodle_token = $state("");
	let moodle_configured = $state(false);
	let moodle_verified = $state(false);
	let moodle_last_error = $state("");

	let ical_url = $state("");
	let ical_configured = $state(false);
	let ical_verified = $state(false);
	let ical_last_error = $state("");

	let testingService = $state<string | null>(null);
	let testFeedback = $state<{ service: string; success: boolean; message: string } | null>(null);

	function statusOf(verified: boolean, configured: boolean, error: string) {
		if (verified) return { label: "Connecté", cls: "bg-emerald-600/15 text-emerald-400" };
		if (configured && error) return { label: "Erreur", cls: "bg-red-600/15 text-red-400" };
		if (configured) return { label: "À vérifier", cls: "bg-amber-600/15 text-amber-400" };
		return { label: "Non configuré", cls: "bg-app-raised text-muted" };
	}

	let serviceStatuses = $derived([
		{ id: "scodoc", name: "ScoDoc", ...statusOf(scodoc_verified, scodoc_configured, scodoc_last_error) },
		{ id: "moodle", name: "Moodle", ...statusOf(moodle_verified, moodle_configured, moodle_last_error) },
		{ id: "ical", name: "Emploi du temps", ...statusOf(ical_verified, ical_configured, ical_last_error) }
	]);
	// Cartes de service repliables : ouvertes par défaut tant que le service n'est pas connecté
	let expanded = $state<Record<string, boolean>>({});
	function isOpen(id: string): boolean {
		if (id === "discord") return expanded[id] ?? !webhook_configured;
		if (id === "ai") return expanded[id] ?? !ai_verified;
		return expanded[id] ?? serviceStatuses.find((x) => x.id === id)?.label !== "Connecté";
	}
	function toggleService(id: string) {
		expanded[id] = !isOpen(id);
	}

	// Assistant IA (Gemini)
	let ai_configured = $state(false);
	let ai_verified = $state(false);
	let ai_hint = $state<string | null>(null);
	let ai_last_error = $state("");
	let ai_key = $state("");
	let ai_model = $state("gemini-2.5-flash-lite");
	let isSavingAi = $state(false);
	let aiFeedback = $state<{ success: boolean; message: string } | null>(null);

	function applyAiStatus(st: { configured: boolean; verified: boolean; model: string; key_hint: string | null; last_error: string | null }) {
		ai_configured = st.configured;
		ai_verified = st.verified;
		ai_model = st.model;
		ai_hint = st.key_hint;
		ai_last_error = st.last_error || "";
	}

	async function verifyAi() {
		isSavingAi = true;
		aiFeedback = null;
		try {
			applyAiStatus(await api.verifyAi({ api_key: ai_key.trim() || undefined, model: ai_model.trim() || undefined }));
			ai_key = "";
			aiFeedback = { success: true, message: "Assistant activé : la bulle de discussion apparaît en bas à droite." };
		} catch (e: any) {
			ai_verified = false;
			aiFeedback = { success: false, message: e.message || "Vérification impossible." };
		} finally {
			isSavingAi = false;
		}
	}

	async function removeAi() {
		isSavingAi = true;
		aiFeedback = null;
		try {
			await api.removeAi();
			applyAiStatus({ configured: false, verified: false, model: "gemini-2.5-flash-lite", key_hint: null, last_error: null });
		} catch (e: any) {
			aiFeedback = { success: false, message: e.message || "Suppression impossible." };
		} finally {
			isSavingAi = false;
		}
	}

	// Webhook Discord (notifications)
	let webhook_configured = $state(false);
	let webhook_masked = $state<string | null>(null);
	let webhook_url = $state("");
	let isSavingWebhook = $state(false);
	let webhookFeedback = $state<{ success: boolean; message: string } | null>(null);

	async function saveWebhook(clear = false) {
		isSavingWebhook = true;
		webhookFeedback = null;
		try {
			const res = await api.updateNotificationChannels(clear ? null : webhook_url.trim());
			webhook_configured = res.webhook_configured;
			webhook_masked = res.webhook_masked;
			webhook_url = "";
			webhookFeedback = { success: true, message: clear ? "Webhook supprimé." : "Webhook enregistré." };
		} catch (e: any) {
			webhookFeedback = { success: false, message: e.message || "Impossible d'enregistrer le webhook." };
		} finally {
			isSavingWebhook = false;
		}
	}

	async function testWebhook() {
		webhookFeedback = null;
		try {
			await api.testNotificationChannel("webhook");
			webhookFeedback = { success: true, message: "Message de test envoyé sur le webhook." };
		} catch (e: any) {
			webhookFeedback = { success: false, message: e.message || "Échec de l'envoi." };
		}
	}

	// Feuille ouverte (un seul réglage à la fois)
	type Sheet = "scodoc" | "moodle" | "ical" | "theme" | "discord" | "ai" | "public" | "account";
	let sheet = $state<Sheet | null>(null);
	let publicEnabled = $state(false);
	const SHEET_TITLES: Record<Sheet, string> = {
		scodoc: "ScoDoc",
		moodle: "Moodle",
		ical: "Emploi du temps",
		theme: "Apparence",
		discord: "Notifications Discord",
		ai: "Assistant IA",
		public: "Mode public",
		account: "Compte"
	};

	let isLoading = $state(true);
	let isSavingServices = $state(false);
	let servicesSuccessMsg = $state("");
	let servicesErrorMsg = $state("");

	$effect(() => {
		if (auth.user && auth.user.email) {
			if (!email) email = auth.user.email;
		}
	});

	async function loadSettings() {
		isLoading = true;
		servicesErrorMsg = "";
		try {
			const data = await api.getSettings();
			if (data.scodoc_url) scodoc_url = data.scodoc_url;
			if (data.scodoc_username) scodoc_username = data.scodoc_username;
			scodoc_configured = data.scodoc_configured;
			scodoc_verified = data.scodoc_verified;
			scodoc_last_error = data.scodoc_last_error || "";

			if (data.moodle_url) moodle_url = data.moodle_url;
			if (data.moodle_username) moodle_username = data.moodle_username;
			moodle_configured = data.moodle_configured;
			moodle_verified = data.moodle_verified;
			moodle_last_error = data.moodle_last_error || "";

			if (data.ical_url) ical_url = data.ical_url;
			ical_configured = data.ical_configured;
			ical_verified = data.ical_verified;
			ical_last_error = data.ical_last_error || "";

			if (auth.user) {
				email = auth.user.email || "";
			}
			api.getAiStatus().then(applyAiStatus).catch(() => {});
			api.getPublicMe().then((m) => (publicEnabled = m.enabled)).catch(() => {});
			api.getNotifications()
				.then((n) => {
					webhook_configured = n.webhook_configured;
					webhook_masked = n.webhook_masked;
				})
				.catch(() => {});
		} catch (e: any) {
			servicesErrorMsg = e.message || "Erreur de chargement des paramètres";
		} finally {
			isLoading = false;
		}
	}

	async function testConnection(service: "scodoc" | "moodle" | "ical") {
		testingService = service;
		testFeedback = null;
		try {
			let payload: any = { service, save_if_valid: true };
			if (service === "scodoc") {
				payload.url = scodoc_url.trim();
				payload.username = scodoc_username.trim();
				payload.password = scodoc_password.trim() || undefined;
			} else if (service === "moodle") {
				payload.url = moodle_url.trim();
				payload.username = moodle_username.trim() || undefined;
				payload.password = moodle_password.trim() || undefined;
				payload.token = moodle_token.trim() || undefined;
			} else if (service === "ical") {
				payload.url = ical_url.trim();
			}

			const res = await api.verifyService(payload);
			testFeedback = {
				service,
				success: res.success,
				message: res.message
			};

			if (res.success) {
				if (service === "scodoc") {
					scodoc_verified = true;
					scodoc_last_error = "";
					scodoc_configured = true;
				} else if (service === "moodle") {
					moodle_verified = true;
					moodle_last_error = "";
					moodle_configured = true;
				} else if (service === "ical") {
					ical_verified = true;
					ical_last_error = "";
					ical_configured = true;
				}
				if (res.student_name && auth.user) {
					auth.user.full_name = res.student_name;
				}
			} else {
				if (service === "scodoc") {
					scodoc_verified = false;
					scodoc_last_error = res.message;
				} else if (service === "moodle") {
					moodle_verified = false;
					moodle_last_error = res.message;
				} else if (service === "ical") {
					ical_verified = false;
					ical_last_error = res.message;
				}
			}
		} catch (e: any) {
			testFeedback = {
				service,
				success: false,
				message: e.message || "Erreur lors du test de connexion."
			};
		} finally {
			testingService = null;
		}
	}

	async function saveProfile(e: SubmitEvent) {
		e.preventDefault();
		isSavingProfile = true;
		profileSuccessMsg = "";
		profileErrorMsg = "";

		try {
			await auth.updateProfile({
				email: email.trim(),
				current_password: current_password.trim() || undefined,
				new_password: new_password.trim() || undefined
			});
			profileSuccessMsg = "Profil mis à jour avec succès.";
			current_password = "";
			new_password = "";
			setTimeout(() => {
				profileSuccessMsg = "";
			}, 4000);
		} catch (err: any) {
			profileErrorMsg = err.message || "Erreur lors de la mise à jour du profil.";
		} finally {
			isSavingProfile = false;
		}
	}

	async function saveServices(e: SubmitEvent) {
		e.preventDefault();
		isSavingServices = true;
		servicesSuccessMsg = "";
		servicesErrorMsg = "";

		try {
			const data = await api.updateSettings({
				scodoc_url,
				scodoc_username: scodoc_username.trim() || undefined,
				scodoc_password: scodoc_password.trim() || undefined,
				moodle_url,
				moodle_username: moodle_username.trim() || undefined,
				moodle_password: moodle_password.trim() || undefined,
				moodle_token: moodle_token.trim() || undefined,
				ical_url: ical_url.trim() || undefined,
				use_mock_fallback: false
			});
			servicesSuccessMsg = "Paramètres de connexion aux services enregistrés avec succès.";
			scodoc_password = "";
			moodle_password = "";

			scodoc_configured = data.scodoc_configured;
			scodoc_verified = data.scodoc_verified;
			scodoc_last_error = data.scodoc_last_error || "";

			moodle_configured = data.moodle_configured;
			moodle_verified = data.moodle_verified;
			moodle_last_error = data.moodle_last_error || "";

			ical_configured = data.ical_configured;
			ical_verified = data.ical_verified;
			ical_last_error = data.ical_last_error || "";

			setTimeout(() => {
				servicesSuccessMsg = "";
			}, 4000);
		} catch (err: any) {
			servicesErrorMsg = err.message || "Erreur lors de la mise à jour des paramètres des services.";
		} finally {
			isSavingServices = false;
		}
	}

	onMount(() => {
		loadSettings();
	});

	const inputClass = "w-full rounded-xl border border-app-border bg-app-surface px-4 py-3 text-base text-fg placeholder:text-subtle focus:border-cyan-500 focus:outline-none";
	const primaryClass = "w-full rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-60 text-white font-semibold py-3 cursor-pointer transition-colors";
</script>

{#snippet field(id: string, label: string)}
	<label for={id} class="block text-sm font-medium text-fg mb-1.5">{label}</label>
{/snippet}

{#snippet status(service: string, lastError: string)}
	{#if testFeedback && testFeedback.service === service}
		<p class="flex items-start gap-2 rounded-xl p-3 text-sm {testFeedback.success ? 'bg-emerald-600/15 text-emerald-400' : 'bg-red-600/15 text-red-400'}" role="status">
			{#if testFeedback.success}<Check class="w-4 h-4 shrink-0 mt-0.5" />{:else}<AlertCircle class="w-4 h-4 shrink-0 mt-0.5" />{/if}
			<span>{testFeedback.message}</span>
		</p>
	{:else if lastError}
		<p class="flex items-start gap-2 rounded-xl bg-red-600/15 p-3 text-sm text-red-400"><AlertCircle class="w-4 h-4 shrink-0 mt-0.5" /><span>{lastError}</span></p>
	{/if}
{/snippet}

{#snippet row(Icon: any, label: string, value: string, tone: string, onclick: () => void)}
	<button type="button" {onclick} class="w-full flex items-center gap-3.5 py-3.5 text-left cursor-pointer">
		<Icon class="w-5 h-5 text-muted shrink-0" />
		<span class="flex-1 min-w-0 font-medium text-fg">{label}</span>
		<span class="text-sm truncate max-w-[45%] {tone}">{value}</span>
		<ChevronRight class="w-[18px] h-[18px] text-subtle shrink-0" />
	</button>
{/snippet}

<div class="max-w-2xl min-w-0 space-y-7 pb-10">
	<h1 class="hidden md:block text-3xl font-bold tracking-tight text-fg">Paramètres</h1>

	{#if isLoading}
		<div class="space-y-3">{#each Array(3) as _}<Skeleton class="h-40 w-full rounded-2xl" />{/each}</div>
	{:else}
		{@const toneOf = (label: string) => (label === "Connecté" ? "text-emerald-400" : label === "Erreur" ? "text-red-400" : label === "À vérifier" ? "text-amber-400" : "text-subtle")}
		<section class="space-y-2">
			<h2 class="text-[13px] font-semibold text-muted">Connexions</h2>
			<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
				{@render row(FileText, "ScoDoc", serviceStatuses[0].label, toneOf(serviceStatuses[0].label), () => (sheet = "scodoc"))}
				{@render row(BookOpen, "Moodle", serviceStatuses[1].label, toneOf(serviceStatuses[1].label), () => (sheet = "moodle"))}
				{@render row(Calendar, "Emploi du temps", serviceStatuses[2].label, toneOf(serviceStatuses[2].label), () => (sheet = "ical"))}
			</div>
		</section>

		<section class="space-y-2">
			<h2 class="text-[13px] font-semibold text-muted">Application</h2>
			<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
				{@render row(Palette, "Apparence", theme.mode === "auto" ? "Automatique" : theme.mode === "light" ? "Clair" : "Sombre", "text-muted", () => (sheet = "theme"))}
				{@render row(Users, "Mode public", publicEnabled ? "Activé" : "Désactivé", publicEnabled ? "text-emerald-400" : "text-subtle", () => (sheet = "public"))}
				{@render row(Webhook, "Notifications Discord", webhook_configured ? "Connecté" : "Non configuré", webhook_configured ? "text-emerald-400" : "text-subtle", () => (sheet = "discord"))}
				{@render row(Sparkles, "Assistant IA", ai_verified ? "Actif" : ai_configured ? "Erreur" : "Non configuré", ai_verified ? "text-emerald-400" : ai_configured ? "text-red-400" : "text-subtle", () => (sheet = "ai"))}
			</div>
		</section>

		<section class="space-y-2">
			<h2 class="text-[13px] font-semibold text-muted">Compte</h2>
			<div class="rounded-2xl border border-app-border bg-app-card px-4 divide-y divide-app-border">
				{@render row(User, "E-mail et mot de passe", email, "text-muted", () => (sheet = "account"))}
			</div>
		</section>

		<div class="flex items-center justify-between gap-4 text-sm">
			<button type="button" onclick={() => (auth.isOnboardingOpen = true)} class="font-medium text-cyan-400 cursor-pointer">Relancer l'assistant de configuration</button>
			<button type="button" onclick={() => auth.logout()} class="md:hidden flex items-center gap-1.5 font-medium text-red-400 cursor-pointer"><LogOut class="w-4 h-4" />Se déconnecter</button>
		</div>
	{/if}
</div>

<Modal bind:open={() => sheet !== null, (v) => { if (!v) sheet = null; }} title={sheet ? SHEET_TITLES[sheet] : ""}>
	{#if sheet === "scodoc"}
		<form onsubmit={(e) => { e.preventDefault(); void testConnection("scodoc"); }} class="space-y-4">
			<p class="text-sm text-muted">Vos notes et absences. Utilisez les mêmes identifiants que pour votre ENT.</p>
			<div>
				{@render field("sco-url", "Adresse de ScoDoc")}
				<input id="sco-url" type="text" bind:value={scodoc_url} placeholder="https://scodoc.votre-iut.fr" class={inputClass} />
			</div>
			<div>
				{@render field("sco-user", "Identifiant")}
				<input id="sco-user" type="text" autocomplete="off" bind:value={scodoc_username} class={inputClass} />
			</div>
			<div>
				{@render field("sco-pass", "Mot de passe")}
				<input id="sco-pass" type="password" autocomplete="off" bind:value={scodoc_password} placeholder={scodoc_configured ? "Enregistré · laisser vide pour le garder" : ""} class={inputClass} />
			</div>
			{@render status("scodoc", scodoc_last_error)}
			<button type="submit" disabled={testingService === "scodoc"} class={primaryClass}>{testingService === "scodoc" ? "Vérification…" : "Vérifier et enregistrer"}</button>
		</form>
	{:else if sheet === "moodle"}
		<form onsubmit={(e) => { e.preventDefault(); void testConnection("moodle"); }} class="space-y-4">
			<p class="text-sm text-muted">Vos cours, devoirs et documents.</p>
			<div>
				{@render field("mdl-url", "Adresse de Moodle")}
				<input id="mdl-url" type="text" bind:value={moodle_url} placeholder="https://moodle.votre-iut.fr" class={inputClass} />
			</div>
			<div>
				{@render field("mdl-user", "Identifiant")}
				<input id="mdl-user" type="text" autocomplete="off" bind:value={moodle_username} class={inputClass} />
			</div>
			<div>
				{@render field("mdl-pass", "Mot de passe")}
				<input id="mdl-pass" type="password" autocomplete="off" bind:value={moodle_password} placeholder={moodle_configured ? "Enregistré · laisser vide pour le garder" : ""} class={inputClass} />
			</div>
			<details class="text-sm">
				<summary class="cursor-pointer font-medium text-cyan-400">La connexion échoue ? Utiliser un jeton</summary>
				<input type="text" bind:value={moodle_token} aria-label="Jeton Moodle" placeholder="Jeton personnel" class="{inputClass} mt-2" />
			</details>
			{@render status("moodle", moodle_last_error)}
			<button type="submit" disabled={testingService === "moodle"} class={primaryClass}>{testingService === "moodle" ? "Vérification…" : "Vérifier et enregistrer"}</button>
		</form>
	{:else if sheet === "ical"}
		<form onsubmit={(e) => { e.preventDefault(); void testConnection("ical"); }} class="space-y-4">
			<p class="text-sm text-muted">Sur le site de votre emploi du temps, cherchez « exporter » ou « s'abonner » (iCal, .ics) et collez le lien.</p>
			<div>
				{@render field("ical-url", "Lien de l'emploi du temps")}
				<input id="ical-url" type="url" bind:value={ical_url} placeholder="https://…/export.ics" class={inputClass} />
			</div>
			{@render status("ical", ical_last_error)}
			<button type="submit" disabled={testingService === "ical"} class={primaryClass}>{testingService === "ical" ? "Vérification…" : "Vérifier et enregistrer"}</button>
		</form>
	{:else if sheet === "theme"}
		<div class="space-y-2" role="radiogroup" aria-label="Thème de l'interface">
			{#each [["auto", "Automatique", "Suit votre appareil"], ["light", "Clair", ""], ["dark", "Sombre", ""]] as [mode, label, hint]}
				<button
					type="button"
					role="radio"
					aria-checked={theme.mode === mode}
					onclick={() => theme.set(mode as ThemeMode)}
					class="w-full flex items-center gap-3 rounded-xl px-4 py-3.5 text-left cursor-pointer {theme.mode === mode ? 'bg-cyan-600/12 text-cyan-400' : 'bg-app-surface text-fg hover:bg-app-hover'}"
				>
					<span class="flex-1"><span class="font-semibold">{label}</span>{#if hint}<span class="block text-sm text-muted font-normal">{hint}</span>{/if}</span>
					{#if theme.mode === mode}<Check class="w-5 h-5" />{/if}
				</button>
			{/each}
		</div>
	{:else if sheet === "public"}
		<PublicModeCard onchange={(v) => (publicEnabled = v)} />
	{:else if sheet === "discord"}
		<div class="space-y-4">
			<p class="text-sm text-muted">Recevez vos notifications dans un salon Discord : créez un webhook dans les réglages du salon, puis collez-le ici.</p>
			{#if webhook_configured}<p class="text-sm text-muted">Webhook actuel : <span class="text-fg">{webhook_masked}</span></p>{/if}
			<div>
				{@render field("hook", "Adresse du webhook")}
				<input id="hook" type="url" bind:value={webhook_url} placeholder="https://discord.com/api/webhooks/…" class={inputClass} />
			</div>
			{#if webhookFeedback}
				<p class="text-sm {webhookFeedback.success ? 'text-emerald-400' : 'text-red-400'}" role="status">{webhookFeedback.message}</p>
			{/if}
			<button type="button" onclick={() => saveWebhook(false)} disabled={isSavingWebhook || !webhook_url.trim()} class={primaryClass}>{isSavingWebhook ? "Enregistrement…" : "Enregistrer"}</button>
			{#if webhook_configured}
				<div class="flex items-center justify-center gap-6 text-sm">
					<button type="button" onclick={testWebhook} class="font-medium text-cyan-400 cursor-pointer">Envoyer un test</button>
					<button type="button" onclick={() => saveWebhook(true)} class="font-medium text-red-400 cursor-pointer">Supprimer</button>
				</div>
			{/if}
		</div>
	{:else if sheet === "ai"}
		<form onsubmit={(e) => { e.preventDefault(); void verifyAi(); }} class="space-y-4">
			<p class="text-sm text-muted">Posez vos questions à l'assistant et faites-lui ajouter des devoirs. Il utilise votre propre clé Gemini gratuite, créée dans <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer" class="text-cyan-400">Google AI Studio</a>.</p>
			<div>
				{@render field("ai-key", "Clé d'API")}
				<input id="ai-key" type="password" autocomplete="off" bind:value={ai_key} placeholder={ai_configured ? `Enregistrée (${ai_hint}) · laisser vide pour la garder` : "AIza…"} class={inputClass} />
			</div>
			<details class="text-sm">
				<summary class="cursor-pointer font-medium text-cyan-400">Modèle</summary>
				<input type="text" bind:value={ai_model} aria-label="Modèle Gemini" class="{inputClass} mt-2" />
			</details>
			{#if aiFeedback}
				<p class="text-sm {aiFeedback.success ? 'text-emerald-400' : 'text-red-400'}" role="status">{aiFeedback.message}</p>
			{:else if ai_last_error}
				<p class="text-sm text-red-400">{ai_last_error}</p>
			{/if}
			<button type="submit" disabled={isSavingAi || (!ai_key.trim() && !ai_configured)} class={primaryClass}>{isSavingAi ? "Vérification…" : "Vérifier et activer"}</button>
			{#if ai_configured}
				<button type="button" onclick={removeAi} class="w-full py-2 text-sm font-medium text-red-400 cursor-pointer">Supprimer la clé</button>
			{/if}
		</form>
	{:else if sheet === "account"}
		<form onsubmit={saveProfile} class="space-y-4">
			<div>
				{@render field("acc-email", "Adresse e-mail")}
				<input id="acc-email" type="email" bind:value={email} required class={inputClass} />
			</div>
			<div>
				{@render field("acc-cur", "Mot de passe actuel")}
				<input id="acc-cur" type="password" autocomplete="current-password" bind:value={current_password} class={inputClass} />
			</div>
			<div>
				{@render field("acc-new", "Nouveau mot de passe")}
				<input id="acc-new" type="password" autocomplete="new-password" bind:value={new_password} minlength="8" placeholder="8 caractères minimum" class={inputClass} />
			</div>
			{#if profileSuccessMsg}<p class="text-sm text-emerald-400" role="status">{profileSuccessMsg}</p>{/if}
			{#if profileErrorMsg}<p class="text-sm text-red-400" role="alert">{profileErrorMsg}</p>{/if}
			<button type="submit" disabled={isSavingProfile} class={primaryClass}>{isSavingProfile ? "Enregistrement…" : "Enregistrer"}</button>
		</form>
	{/if}
</Modal>
