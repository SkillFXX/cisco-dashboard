const KEY = "cisco_last_sync";

/** Heure de la derniere recuperation reussie des donnees (gardee entre deux visites pour l'afficher hors connexion). */
class SyncStore {
	at = $state<number | null>(null);
	now = $state(Date.now());

	constructor() {
		if (typeof window === "undefined") return;
		try {
			const saved = Number(localStorage.getItem(KEY));
			if (saved) this.at = saved;
		} catch {
			// stockage indisponible
		}
		setInterval(() => (this.now = Date.now()), 30_000);
	}

	mark() {
		this.at = Date.now();
		this.now = this.at;
		try {
			localStorage.setItem(KEY, String(this.at));
		} catch {
			// ignore
		}
	}

	/** « Mis à jour à l'instant », « il y a 5 min », « il y a 2 h », « hier »... */
	get label(): string {
		if (!this.at) return "";
		const min = Math.max(0, Math.round((this.now - this.at) / 60_000));
		if (min < 1) return "Mis à jour à l'instant";
		if (min < 60) return `Mis à jour il y a ${min} min`;
		const h = Math.round(min / 60);
		if (h < 24) return `Mis à jour il y a ${h} h`;
		return `Mis à jour il y a ${Math.round(h / 24)} j`;
	}
}

export const sync = new SyncStore();
