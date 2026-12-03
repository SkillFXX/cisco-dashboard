"""Mode public : partage volontaire des notes, de la moyenne et du rang entre etudiants d'une meme promo.

Seules les donnees deja en cache (ScoDoc) sont lues : aucun appel supplementaire. Les absences, l'email, la photo
et le numero etudiant ne sont jamais exposes.
"""
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ..models import PublicProfile, User
from .cache_service import get_cached_data
from .scodoc_service import fetch_scodoc_data

MAX_NAME = 40


def _norm_url(url: Optional[str]) -> str:
    parsed = urllib.parse.urlparse((url or "").strip().lower())
    return f"{parsed.netloc}{parsed.path.rstrip('/')}"


def group_key(user: User, data: Dict[str, Any]) -> Tuple:
    """Une promo = meme ScoDoc, meme formation, meme annee et meme semestre (leurs rangs sont comparables)."""
    creds = user.credentials
    return (
        _norm_url(creds.scodoc_url if creds else None),
        (data.get("formation") or "").strip().lower(),
        data.get("annee_universitaire") or "",
        data.get("semestre_numero"),
    )


def cached_scodoc(user: User, live: bool = False) -> Optional[Dict[str, Any]]:
    """Releve en cache (meme perime) ; `live` autorise un appel ScoDoc si rien n'est en cache (pour l'utilisateur courant)."""
    data = get_cached_data(f"scodoc:{user.id}", allow_stale=True)
    if not data and live and user.credentials and user.credentials.scodoc_username and user.credentials.scodoc_password:
        c = user.credentials
        data = fetch_scodoc_data(user_id=user.id, url=c.scodoc_url, username=c.scodoc_username, password=c.scodoc_password)
    if not data or not data.get("configured"):
        return None
    return data


def default_name(user: User, data: Optional[Dict[str, Any]]) -> str:
    """« Prenom N. » : jamais le nom complet par defaut."""
    et = (data or {}).get("etudiant") or {}
    prenom = (et.get("prenom") or "").strip().title()
    nom = (et.get("nom") or "").strip()
    if prenom and nom:
        return f"{prenom} {nom[0].upper()}."
    if prenom:
        return prenom
    return (user.full_name or "Étudiant").split(" ")[0][:MAX_NAME]


def clean_name(value: Optional[str]) -> Optional[str]:
    value = " ".join((value or "").split())[:MAX_NAME]
    return value or None


def peers(db: Session, me: User) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    """(releve de l'utilisateur courant, etudiants de la promo ayant active le mode public, moi compris)."""
    my_data = cached_scodoc(me, live=True)
    if not my_data:
        return None, []
    key = group_key(me, my_data)
    rows = db.query(PublicProfile).filter(PublicProfile.enabled == True).all()  # noqa: E712
    found = []
    for profile in rows:
        user = db.get(User, profile.user_id)
        if not user or not user.credentials:
            continue
        data = my_data if user.id == me.id else cached_scodoc(user)
        if not data or group_key(user, data) != key:
            continue
        found.append({"user": user, "profile": profile, "data": data})
    return my_data, found


def display_name(entry: Dict[str, Any]) -> str:
    return entry["profile"].display_name or default_name(entry["user"], entry["data"])


def summary(entry: Dict[str, Any], me_id: int) -> Dict[str, Any]:
    st = entry["data"].get("stats") or {}
    return {
        "id": entry["user"].id,
        "name": display_name(entry),
        "is_me": entry["user"].id == me_id,
        "moyenne_generale": st.get("moyenne_generale"),
        "rang": st.get("rang"),
        "total_promo": st.get("total_promo"),
    }


def grades_detail(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Notes et moyennes uniquement."""
    data = entry["data"]
    st = data.get("stats") or {}
    return {
        "id": entry["user"].id,
        "name": display_name(entry),
        "stats": {k: st.get(k) for k in ("moyenne_generale", "rang", "total_promo", "moy_promo", "min_promo", "max_promo")},
        "ues": [
            {k: ue.get(k) for k in ("code", "titre", "moyenne", "rang", "total_promo", "moy_promo")}
            for ue in data.get("ues", [])
        ],
        "matieres": [
            {
                "code": m.get("code"),
                "titre": m.get("titre"),
                "moyenne": m.get("moyenne"),
                "evaluations": [
                    {k: e.get(k) for k in ("id", "description", "note", "coefficient", "date", "moy_promo")}
                    for e in m.get("evaluations", [])
                    if e.get("note") is not None
                ],
            }
            for m in data.get("matieres", [])
        ],
    }
