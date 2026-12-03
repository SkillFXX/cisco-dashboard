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
    show_photo: bool = True


def _state(db: Session, user: User) -> dict:
    profile = db.get(PublicProfile, user.id)
    data = svc.cached_scodoc(user)
    return {
        "enabled": bool(profile and profile.enabled),
        "display_name": profile.display_name if profile else None,
        "show_photo": bool(profile.show_photo) if profile else True,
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
    profile.show_photo = payload.show_photo
    db.commit()
    return _state(db, current_user)


@router.get("/overview")
def overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Moyennes, rangs et notes par evaluation des etudiants de la promo en mode public (reserve a ceux qui l'ont active)."""
    profile = db.get(PublicProfile, current_user.id)
    if not profile or not profile.enabled:
        return {"enabled": False}
    my_data, entries = svc.peers(db, current_user)
    if my_data is None:
        return {"enabled": True, "students": [], "evaluations": {}}
    students = [svc.summary(e, current_user.id) for e in entries]
    students.sort(key=lambda s: (s["rang"] is None, s["rang"] or 0, -(s["moyenne_generale"] or 0)))
    return {"enabled": True, "students": students, "evaluations": svc.evaluation_notes(entries)}
