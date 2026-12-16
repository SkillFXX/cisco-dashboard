import { sync } from "$lib/stores/sync.svelte";
const API_BASE = (typeof window !== "undefined" && (window as any).__API_URL__) || import.meta.env?.VITE_API_URL || "http://localhost:8000/api";

function getAuthHeader(): Record<string, string> {
	if (typeof window === "undefined") return {};
	const token = localStorage.getItem("cisco_token");
	if (token) {
		return { Authorization: `Bearer ${token}` };
	}
	return {};
}

/** Echec reseau (hors connexion, serveur injoignable) : distinct d'une erreur renvoyee par l'API. */
export class NetworkError extends Error {
	constructor() {
		super(
			typeof navigator !== "undefined" && navigator.onLine === false
				? "Vous êtes hors connexion. Vos données s'afficheront dès que le réseau sera revenu."
				: "Impossible de joindre le serveur. Vérifiez votre connexion et réessayez."
		);
		this.name = "NetworkError";
	}
}

async function fetchOrThrow(input: string, init?: RequestInit): Promise<Response> {
	try {
		return await fetch(input, init);
	} catch (e) {
		// fetch ne rejette que pour un echec reseau (« Failed to fetch » / « Load failed » / « NetworkError... »)
		if (e instanceof TypeError) throw new NetworkError();
		throw e;
	}
}

// Dernieres donnees personnelles gardees sur l'appareil pour s'afficher hors connexion ; effacees a la deconnexion.
// Les donnees des autres etudiants (mode public), les cles et les reglages ne sont jamais gardes.
const OFFLINE_PREFIXES = ["/dashboard/overview", "/scodoc/grades", "/scodoc/history", "/scodoc/absences", "/timetable", "/tasks", "/moodle/assignments"];
const CACHE_PREFIX = "cisco_cache:";
const MAX_CACHED_BYTES = 900_000;

function offlineKey(endpoint: string): string | null {
	if (!OFFLINE_PREFIXES.some((p) => endpoint.startsWith(p))) return null;
	return CACHE_PREFIX + endpoint.replace(/([?&])force_refresh=(true|false)&?/, "$1").replace(/[?&]$/, "");
}

function saveOffline(endpoint: string, data: unknown) {
	const key = offlineKey(endpoint);
	if (!key || typeof localStorage === "undefined") return;
	try {
		const payload = JSON.stringify({ at: Date.now(), data });
		if (payload.length <= MAX_CACHED_BYTES) localStorage.setItem(key, payload);
	} catch {
		// stockage plein ou indisponible : on s'en passe
	}
}

function readOffline<T>(endpoint: string): T | undefined {
	const key = offlineKey(endpoint);
	if (!key || typeof localStorage === "undefined") return undefined;
	try {
		const raw = localStorage.getItem(key);
		return raw ? (JSON.parse(raw).data as T) : undefined;
	} catch {
		return undefined;
	}
}

export function clearOfflineCache() {
	if (typeof localStorage === "undefined") return;
	try {
		Object.keys(localStorage)
			.filter((k) => k.startsWith(CACHE_PREFIX))
			.forEach((k) => localStorage.removeItem(k));
	} catch {
		// ignore
	}
}

const SYNC_PREFIXES = ["/dashboard/", "/scodoc/", "/moodle/", "/timetable", "/tasks"];

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
	const headers: Record<string, string> = {
		"Content-Type": "application/json",
		...getAuthHeader(),
		...(options.headers as Record<string, string> | undefined)
	};

	const isRead = !options.method || options.method === "GET";
	let res: Response;
	try {
		res = await fetchOrThrow(`${API_BASE}${endpoint}`, { ...options, headers });
	} catch (e) {
		// Hors connexion : on affiche les dernieres donnees connues plutot qu'une erreur
		if (e instanceof NetworkError && isRead) {
			const cached = readOffline<T>(endpoint);
			if (cached !== undefined) return cached;
		}
		throw e;
	}

	// 401 avec un jeton : session expirée. Sans jeton (ex. login), on laisse remonter le message du serveur.
	if (res.status === 401 && headers.Authorization) {
		if (typeof window !== "undefined") {
			localStorage.removeItem("cisco_token");
			localStorage.removeItem("cisco_user");
			clearOfflineCache();
			window.dispatchEvent(new Event("cisco:unauthorized"));
		}
		throw new Error("Session expirée ou non autorisée");
	}

	if (!res.ok) {
		let errMsg = "Erreur de communication avec le serveur";
		try {
			const errData = await res.json();
			if (errData.detail) {
				// Erreurs de validation (liste) : message lisible plutot que le JSON brut
				errMsg = typeof errData.detail === "string" ? errData.detail : Array.isArray(errData.detail) ? "Requête invalide : une valeur envoyée au serveur est refusée." : JSON.stringify(errData.detail);
			}
		} catch {
			// ignore
		}
		throw new Error(errMsg);
	}

	// Une lecture reussie des donnees = « mis a jour a l'instant » (affiche hors connexion)
	if ((!options.method || options.method === "GET") && SYNC_PREFIXES.some((p) => endpoint.startsWith(p))) sync.mark();

	if (res.status === 204) {
		return {} as T;
	}

	const data = await res.json();
	if (isRead) saveOffline(endpoint, data);
	return data;
}

export const api = {
	// Auth
	async login(email: string, password: string) {
		const data = await request<{ access_token: string; user: any }>("/auth/login", {
			method: "POST",
			body: JSON.stringify({ email, password })
		});
		clearOfflineCache();
		localStorage.setItem("cisco_token", data.access_token);
		localStorage.setItem("cisco_user", JSON.stringify(data.user));
		return data;
	},

	async register(payload: any) {
		const data = await request<{ access_token: string; user: any }>("/auth/register", {
			method: "POST",
			body: JSON.stringify(payload)
		});
		clearOfflineCache();
		localStorage.setItem("cisco_token", data.access_token);
		localStorage.setItem("cisco_user", JSON.stringify(data.user));
		return data;
	},

	async getCapabilities() {
		return await request<{ password_reset: boolean }>("/auth/capabilities");
	},

	async forgotPassword(email: string) {
		return await request<{ message: string }>("/auth/forgot-password", {
			method: "POST",
			body: JSON.stringify({ email })
		});
	},

	async resetPassword(token: string, new_password: string) {
		return await request<{ message: string }>("/auth/reset-password", {
			method: "POST",
			body: JSON.stringify({ token, new_password })
		});
	},

	async getMe() {
		return await request<any>("/auth/me");
	},

	async updateProfile(profile: {
		full_name?: string;
		email?: string;
		current_password?: string;
		new_password?: string;
	}) {
		const data = await request<any>("/auth/profile", {
			method: "PUT",
			body: JSON.stringify(profile)
		});
		localStorage.setItem("cisco_user", JSON.stringify(data));
		return data;
	},

	logout() {
		localStorage.removeItem("cisco_token");
		localStorage.removeItem("cisco_user");
		clearOfflineCache();
	},

	// Dashboard
	async getDashboardOverview(forceRefresh = false) {
		return await request<any>(`/dashboard/overview?force_refresh=${forceRefresh}`);
	},

	async getServicesStatus() {
		return await request<Record<"scodoc" | "moodle" | "ical", { state: "ok" | "error" | "unconfigured"; message: string | null }>>(`/dashboard/services-status`);
	},

	// ScoDoc
	async getScoDocSummary(forceRefresh = false) {
		return await request<any>(`/scodoc/summary?force_refresh=${forceRefresh}`);
	},

	async getGrades(forceRefresh = false) {
		return await request<any>(`/scodoc/grades?force_refresh=${forceRefresh}`);
	},

	async getAbsences(forceRefresh = false) {
		return await request<any>(`/scodoc/absences?force_refresh=${forceRefresh}`);
	},

	async getEvaluationDistribution(
		evalId: number | string,
		params?: { min_promo?: number; moy_promo?: number; max_promo?: number; total_promo?: number }
	) {
		const query = new URLSearchParams();
		if (params?.min_promo !== undefined && params.min_promo !== null) query.set("min_promo", String(params.min_promo));
		if (params?.moy_promo !== undefined && params.moy_promo !== null) query.set("moy_promo", String(params.moy_promo));
		if (params?.max_promo !== undefined && params.max_promo !== null) query.set("max_promo", String(params.max_promo));
		if (params?.total_promo !== undefined && params.total_promo !== null) query.set("total_promo", String(params.total_promo));
		const qs = query.toString() ? `?${query.toString()}` : "";
		return await request<any>(`/scodoc/evaluation/${evalId}/distribution${qs}`);
	},

	// Moodle
	async getMoodleAssignments(forceRefresh = false) {
		return await request<any>(`/moodle/assignments?force_refresh=${forceRefresh}`);
	},

	async getMoodleCourses(forceRefresh = false) {
		return await request<any>(`/moodle/courses?force_refresh=${forceRefresh}`);
	},

	// Ressources Moodle (onglet Ressources)
	async getResourceCourses(forceRefresh = false) {
		return await request<any>(`/moodle/resources/courses?force_refresh=${forceRefresh}`);
	},

	async getResourceCourse(courseId: number, forceRefresh = false) {
		return await request<any>(`/moodle/resources/courses/${courseId}?force_refresh=${forceRefresh}`);
	},

	/** Telecharge un fichier Moodle via le serveur (le jeton Moodle ne quitte jamais le serveur). */
	async fetchResourceFile(courseId: number, cmid: number, index: number, inline = false): Promise<Blob> {
		const res = await fetchOrThrow(`${API_BASE}/moodle/resources/courses/${courseId}/modules/${cmid}/files/${index}?inline=${inline}`, {
			headers: getAuthHeader()
		});
		if (!res.ok) {
			let msg = "Téléchargement impossible";
			try {
				msg = (await res.json()).detail || msg;
			} catch {
				// ignore
			}
			throw new Error(msg);
		}
		return await res.blob();
	},

	// Timetable (iCal)
	async getTimetableWeek(forceRefresh = false) {
		return await request<any>(`/timetable/week?force_refresh=${forceRefresh}`);
	},

	async getTimetableToday(forceRefresh = false) {
		return await request<any>(`/timetable/today?force_refresh=${forceRefresh}`);
	},

	// Tasks & DS
	async getTasks(statusFilter?: string) {
		const query = statusFilter ? `?status_filter=${statusFilter}` : "";
		return await request<any[]>(`/tasks${query}`);
	},

	async getCompletedExternalTasks() {
		return await request<string[]>("/tasks/completed-external");
	},

	async toggleItemStatus(itemId: string, status: "todo" | "done") {
		return await request<any>("/tasks/toggle-status", {
			method: "POST",
			body: JSON.stringify({ item_id: itemId, status })
		});
	},

	async createTask(task: {
		title: string;
		description?: string;
		subject?: string;
		due_date: string;
		event_type: string;
		status?: string;
	}) {
		return await request<any>("/tasks", {
			method: "POST",
			body: JSON.stringify(task)
		});
	},

	async updateTask(id: number, task: Partial<{
		title: string;
		description: string;
		subject: string;
		due_date: string;
		event_type: string;
		status: string;
	}>) {
		return await request<any>(`/tasks/${id}`, {
			method: "PUT",
			body: JSON.stringify(task)
		});
	},

	async deleteTask(id: number) {
		return await request<void>(`/tasks/${id}`, {
			method: "DELETE"
		});
	},

	// Settings & Credentials
	async getSettings() {
		return await request<any>("/settings/services");
	},

	async updateSettings(settings: any) {
		return await request<any>("/settings/services", {
			method: "PUT",
			body: JSON.stringify(settings)
		});
	},

	async verifyService(payload: {
		service: "scodoc" | "moodle" | "ical";
		url?: string;
		username?: string;
		password?: string;
		token?: string;
		save_if_valid?: boolean;
	}) {
		return await request<{
			success: boolean;
			service: string;
			message: string;
			student_name?: string;
			student_pic?: string;
			token?: string;
			url?: string;
			details?: any;
		}>("/settings/verify", {
			method: "POST",
			body: JSON.stringify(payload)
		});
	},
	// Évolution moyenne / rang
	async getGradeHistory() {
		return await request<Array<{ day: string; moyenne: number | null; rang: number | null; total_promo: number | null; moy_promo: number | null }>>("/scodoc/history");
	},

	// Mode public (partage volontaire entre etudiants de la promo)
	async getPublicMe() {
		return await request<{ enabled: boolean; display_name: string | null; show_photo: boolean; default_name: string; scodoc_ready: boolean }>("/public/me");
	},

	async setPublicMe(payload: { enabled: boolean; display_name?: string | null; show_photo?: boolean }) {
		return await request<{ enabled: boolean; display_name: string | null; show_photo: boolean; default_name: string; scodoc_ready: boolean }>("/public/me", {
			method: "PUT",
			body: JSON.stringify(payload)
		});
	},

	/** Moyennes, rangs et notes par evaluation des etudiants de la promo en mode public ({ enabled: false } si desactive). */
	async getPublicOverview() {
		return await request<any>("/public/overview");
	},

	// Assistant IA (Gemini)
	async getAiStatus() {
		return await request<{ configured: boolean; verified: boolean; model: string; key_hint: string | null; last_error: string | null }>("/ai");
	},
	async verifyAi(payload: { api_key?: string; model?: string }) {
		return await request<{ configured: boolean; verified: boolean; model: string; key_hint: string | null; last_error: string | null }>("/ai/verify", { method: "POST", body: JSON.stringify(payload) });
	},
	async removeAi() {
		return await request<any>("/ai", { method: "DELETE" });
	},
	async aiChat(messages: { role: "user" | "assistant"; content: string }[]) {
		return await request<{ reply: string; usage: { prompt: number | null; output: number | null }; tasks_created: number }>("/ai/chat", { method: "POST", body: JSON.stringify({ messages }) });
	},

	// Notifications
	async getNotifications() {
		return await request<any>("/notifications");
	},
	async updateNotificationChannels(webhook_url: string | null) {
		return await request<any>("/notifications/channels", { method: "PUT", body: JSON.stringify({ webhook_url }) });
	},
	async createNotificationRule(rule: any) {
		return await request<any>("/notifications/rules", { method: "POST", body: JSON.stringify(rule) });
	},
	async updateNotificationRule(id: number, rule: any) {
		return await request<any>(`/notifications/rules/${id}`, { method: "PUT", body: JSON.stringify(rule) });
	},
	async deleteNotificationRule(id: number) {
		return await request<any>(`/notifications/rules/${id}`, { method: "DELETE" });
	},
	async testNotificationChannel(channel: "email" | "webhook") {
		return await request<any>("/notifications/test", { method: "POST", body: JSON.stringify({ channel }) });
	},

	// Administration
	async adminListUsers() {
		return await request<any[]>("/admin/users");
	},
	async adminUpdateUser(id: number, payload: { full_name?: string; email?: string }) {
		return await request<any>(`/admin/users/${id}`, { method: "PUT", body: JSON.stringify(payload) });
	},
	async adminSetPassword(id: number, new_password: string) {
		return await request<any>(`/admin/users/${id}/password`, { method: "POST", body: JSON.stringify({ new_password }) });
	},
	async adminDeleteUser(id: number) {
		return await request<any>(`/admin/users/${id}`, { method: "DELETE" });
	},
	async adminGetSmtp() {
		return await request<any>("/admin/smtp");
	},
	async adminUpdateSmtp(payload: any) {
		return await request<any>("/admin/smtp", { method: "PUT", body: JSON.stringify(payload) });
	},
	async adminTestSmtp(to?: string) {
		return await request<any>("/admin/smtp/test", { method: "POST", body: JSON.stringify(to ? { to } : {}) });
	}
};

