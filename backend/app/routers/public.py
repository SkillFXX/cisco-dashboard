from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import PublicProfile, User
from ..services import public_service as svc

router = APIRouter(prefix="/api/public", tags=["public"])


class PublicIn(BaseModel):
    enabled: bool
    display_name: Optional[str] = Field(default=None, max_length=svc.MAX_NAME)


def _require_enabled(db: Session, user: User) -> None:
    profile = db.get(PublicProfile, user.id)
    if not profile or not profile.enabled:
        raise HTTPException(status_code=403, detail="Activez le mode public pour voir les autres étudiants.")


def _state(db: Session, user: User) -> dict:
    profile = db.get(PublicProfile, user.id)
    data = svc.cached_scodoc(user)
    return {
        "enabled": bool(profile and profile.enabled),
        "display_name": profile.display_name if profile else None,
        "default_name": svc.default_name(user, data),
        "scodoc_ready": data is not None,
    }


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _state(db, current_user)


@router.put("/me")
def update_me(payload: PublicIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.enabled and not svc.cached_scodoc(current_user, live=True):
        raise HTTPException(status_code=400, detail="Connectez d'abord ScoDoc : il n'y a pas encore de notes à partager.")
    profile = db.get(PublicProfile, current_user.id)
    if not profile:
        profile = PublicProfile(user_id=current_user.id)
        db.add(profile)
    profile.enabled = payload.enabled
    profile.display_name = svc.clean_name(payload.display_name)
    db.commit()
    return _state(db, current_user)


@router.get("/students")
def list_students(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_enabled(db, current_user)
    my_data, entries = svc.peers(db, current_user)
    if my_data is None:
        raise HTTPException(status_code=400, detail="Connectez d'abord ScoDoc.")
    students = [svc.summary(e, current_user.id) for e in entries]
    students.sort(key=lambda s: (s["rang"] is None, s["rang"] or 0, -(s["moyenne_generale"] or 0)))
    return {
        "promo": {
            "formation": my_data.get("formation"),
            "annee": my_data.get("annee_universitaire"),
            "semestre": my_data.get("semestre_numero"),
            "total": (my_data.get("stats") or {}).get("total_promo"),
        },
        "students": students,
    }


@router.get("/students/{user_id}")
def student_grades(user_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_enabled(db, current_user)
    _, entries = svc.peers(db, current_user)
    entry = next((e for e in entries if e["user"].id == user_id), None)
    if not entry:
        raise HTTPException(status_code=404, detail="Cet étudiant n'a pas activé le mode public ou n'est pas dans votre promo.")
    return svc.grades_detail(entry)
