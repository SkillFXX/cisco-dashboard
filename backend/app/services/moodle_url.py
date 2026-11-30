"""Detection de l'adresse racine d'un Moodle (certains sont servis sous /moodle)."""
import hashlib
import time
from typing import Dict, Optional, Tuple

import requests

from .url_guard import validate_service_url

_resolved: dict[str, str] = {}


def candidate_bases(url: str) -> list[str]:
    url = url.strip().rstrip("/")
    if url.endswith("/login") or url.endswith("/login/index.php"):
        url = url.rsplit("/login", 1)[0]
    candidates = [url]
    if not url.endswith("/moodle"):
        candidates.append(f"{url}/moodle")
    return candidates


def _is_moodle(base: str) -> bool:
    """Un Moodle repond toujours par un JSON sur /login/token.php, meme sans identifiants."""
    if validate_service_url(base):
        return False
    try:
        resp = requests.get(f"{base}/login/token.php", timeout=8)
        data = resp.json()
    except Exception:
        return False
    return isinstance(data, dict) and ("error" in data or "token" in data)


def find_moodle_base(url: str) -> Optional[str]:
    """Retourne l'adresse racine du Moodle (avec ou sans /moodle), ou None s'il est introuvable."""
    key = (url or "").strip().rstrip("/")
    if not key:
        return None
    if key in _resolved:
        return _resolved[key]
    for base in candidate_bases(key):
        if _is_moodle(base):
            _resolved[key] = base
            return base
    return None


# --- Jeton d'acces -------------------------------------------------------------------------
# Les jetons Moodle expirent (duree fixee par l'etablissement) ou sont revoques. Quand on a l'identifiant et
# le mot de passe, on s'en sert donc pour obtenir un jeton frais plutot que de reutiliser un ancien jeton.

TOKEN_TTL = 1800
_login_tokens: Dict[str, Tuple[float, str]] = {}


def _token_key(base: str, username: str, password: str) -> str:
    return hashlib.sha256(f"{base}\n{username}\n{password}".encode("utf-8")).hexdigest()


def login_token(base: str, username: str, password: str, force: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """Jeton obtenu avec identifiant + mot de passe (garde 30 min). Retourne (jeton, message d'erreur)."""
    key = _token_key(base, username, password)
    cached = _login_tokens.get(key)
    if cached and cached[0] > time.time() and not force:
        return cached[1], None
    try:
        data = requests.post(
            f"{base}/login/token.php",
            data={"username": username, "password": password, "service": "moodle_mobile_app"},
            timeout=12,
        ).json()
    except Exception as e:
        return None, f"Échec de connexion Moodle : {e}"
    if isinstance(data, dict) and data.get("token"):
        _login_tokens[key] = (time.time() + TOKEN_TTL, data["token"])
        return data["token"], None
    _login_tokens.pop(key, None)
    if isinstance(data, dict) and data.get("errorcode") == "invalidlogin":
        return None, "Identifiant ou mot de passe Moodle incorrect."
    return None, (data.get("error") if isinstance(data, dict) else None) or \
        "Connexion impossible (l'accès par l'application mobile n'est peut-être pas activé sur ce Moodle)."


def resolve_token(base: str, username: Optional[str], password: Optional[str], stored_token: Optional[str], force: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """Mot de passe prioritaire ; le jeton enregistre ne sert qu'en repli (ou s'il n'y a pas de mot de passe)."""
    error = None
    if username and password:
        token, error = login_token(base, username, password, force=force)
        if token:
            return token, None
    if stored_token:
        return stored_token, None
    return None, error

