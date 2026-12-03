import { api } from "$lib/api";

export type PublicStudent = { id: number; name: string; is_me: boolean; moyenne_generale: number | null; rang: number | null; total_promo: number | null; photo: string | null };
export type PublicNote = { id: number; note: number };

const MAX_AGE_MS = 60_000;

/** Etudiants de la promo en mode public (moyennes, rangs, notes par evaluation), partage entre les fenetres de detail. */
class PublicOverviewStore {
	enabled = $state(false);
	students = $state<PublicStudent[]>([]);
	evaluations = $state<Record<string, PublicNote[]>>({});
	loaded = $state(false);
	private fetchedAt = 0;
	private pending: Promise<void> | null = null;

	async load(force = false): Promise<void> {
		if (!force && this.loaded && Date.now() - this.fetchedAt < MAX_AGE_MS) return;
		if (this.pending) return this.pending;
		this.pending = (async () => {
			try {
				const data = await api.getPublicOverview();
				this.enabled = !!data.enabled;
				this.students = data.students ?? [];
				this.evaluations = data.evaluations ?? {};
				this.fetchedAt = Date.now();
			} catch {
				this.enabled = false;
				this.students = [];
				this.evaluations = {};
			} finally {
				this.loaded = true;
				this.pending = null;
			}
		})();
		return this.pending;
	}

	/** Notes des etudiants en mode public pour une evaluation, avec leur nom. */
	notesFor(evaluationId: number | string | null | undefined): { id: number; name: string; is_me: boolean; note: number; photo: string | null }[] {
		if (evaluationId === null || evaluationId === undefined) return [];
		const byId = new Map(this.students.map((s) => [s.id, s]));
		return (this.evaluations[String(evaluationId)] ?? [])
			.map((n) => ({ id: n.id, name: byId.get(n.id)?.name ?? "Étudiant", is_me: !!byId.get(n.id)?.is_me, note: n.note, photo: byId.get(n.id)?.photo ?? null }))
			.sort((a, b) => b.note - a.note);
	}

	clear() {
		this.enabled = false;
		this.students = [];
		this.evaluations = {};
		this.loaded = false;
		this.fetchedAt = 0;
	}
}

export const publicOverview = new PublicOverviewStore();
