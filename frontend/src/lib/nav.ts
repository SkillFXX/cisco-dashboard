import { House, Calendar, GraduationCap, SquareCheckBig, Clock, Settings, Bell, ShieldCheck } from "lucide-svelte";

export interface NavItem {
	id: string;
	label: string;
	/** Libelle court (barre du bas sur mobile) */
	short?: string;
	icon: any;
	adminOnly?: boolean;
	/** Affiche dans la barre du bas sur mobile (sinon dans l'ecran « Plus ») */
	primary?: boolean;
	/** Phrase d'aide dans l'ecran « Plus » */
	hint?: string;
}

export const navItems: NavItem[] = [
	{ id: "dashboard", label: "Accueil", icon: House, primary: true },
	{ id: "timetable", label: "Emploi du temps", short: "Planning", icon: Calendar, primary: true },
	{ id: "grades", label: "Notes", icon: GraduationCap, primary: true },
	{ id: "tasks", label: "Devoirs", icon: SquareCheckBig, primary: true, hint: "À faire et ressources Moodle" },
	{ id: "absences", label: "Absences", icon: Clock, hint: "Bilan et justificatifs" },
	{ id: "notifications", label: "Notifications", icon: Bell, hint: "Alertes personnalisées" },
	{ id: "settings", label: "Paramètres", icon: Settings, hint: "Connexions, apparence, mode public, assistant" },
	{ id: "admin", label: "Administration", icon: ShieldCheck, adminOnly: true, hint: "Utilisateurs et serveur" }
];
