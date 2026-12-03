"""Mode public : partage volontaire des notes, de la moyenne et du rang entre etudiants d'une meme promo.

Seules les donnees deja en cache (ScoDoc) sont lues : aucun appel supplementaire. Les absences, l'email et le numero
etudiant ne sont jamais exposes ; la photo n'est partagee (en miniature) que si l'etudiant l'a acceptee.
"""
import base64
import hashlib
import io
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from ..models import PublicProfile, User
from .cache_service import get_cached_data
from .scodoc_service import fetch_scodoc_data

MAX_NAME = 40
THUMB_SIZE = 72
_thumbs: Dict[Tuple[int, str], Optional[str]] = {}


def thumbnail(user_id: int, photo_b64: Optional[str]) -> Optional[str]:
    """Miniature carree JPEG (data URI, ~2 Ko) de la photo ScoDoc ; recalculee seulement si la photo change."""
    if not photo_b64:
        return None
    key = (user_id, hashlib.sha1(photo_b64.encode("utf-8")).hexdigest())
    if key in _thumbs:
        return _thumbs[key]
    result: Optional[str] = None
    try:
        from PIL import Image  # Pillow est deja une dependance (image de l'emploi du temps)

        raw = base64.b64decode(photo_b64.split(",", 1)[-1])
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        side = min(img.size)
        left, top = (img.width - side) // 2, max(0, int((img.height - side) * 0.25))  # visage : plutot vers le haut
        img = img.crop((left, top, left + side, top + side)).resize((THUMB_SIZE, THUMB_SIZE))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=80, optimize=True)
        result = "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("ascii")
    except Exception:
        result = None
    for k in [k for k in _thumbs if k[0] == user_id]:
        _thumbs.pop(k)
    _thumbs[key] = result
    return result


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
        "photo": thumbnail(entry["user"].id, (entry["data"].get("etudiant") or {}).get("photo_base64")) if entry["profile"].show_photo else None,
    }


def evaluation_notes(entries: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """Notes par evaluation (id ScoDoc, identique pour toute la promo) : seulement l'identifiant etudiant et la note."""
    out: Dict[str, List[Dict[str, Any]]] = {}
    for entry in entries:
        seen = set()
        for m in entry["data"].get("matieres", []):
            for e in m.get("evaluations", []):
                eid, note = e.get("id"), e.get("note")
                if eid is None or note is None or eid in seen:
                    continue
                seen.add(eid)
                out.setdefault(str(eid), []).append({"id": entry["user"].id, "note": note})
    return out
