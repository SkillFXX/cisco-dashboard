from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..auth import get_current_user
from ..services.scodoc_service import fetch_scodoc_data

router = APIRouter(prefix="/api/scodoc", tags=["scodoc"])

@router.get("/summary")
def get_summary(
    force_refresh: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    creds = current_user.credentials
    data = fetch_scodoc_data(
        user_id=current_user.id,
        url=creds.scodoc_url if creds else None,
        username=creds.scodoc_username if creds else None,
        password=creds.scodoc_password if creds else None,
        force_refresh=force_refresh
    )
    absences = data.get("absences", {})
    return {
        "configured": data.get("configured", False),
        "connection_error": data.get("connection_error"),
        "formation": data.get("formation"),
        "annee_universitaire": data.get("annee_universitaire"),
        "etudiant": data.get("etudiant"),
        "stats": data.get("stats"),
        "absences_summary": {
            "total_nb": absences.get("total_nb", 0),
            "total_heures": absences.get("total_heures", 0.0),
            "injustifiees_nb": absences.get("injustifiees_nb", 0),
            "injustifiees_heures": absences.get("injustifiees_heures", 0.0)
        },
        "recent_grades": data.get("recent_grades", [])[:5]
    }

@router.get("/grades")
def get_grades(
    force_refresh: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    creds = current_user.credentials
    data = fetch_scodoc_data(
        user_id=current_user.id,
        url=creds.scodoc_url if creds else None,
        username=creds.scodoc_username if creds else None,
        password=creds.scodoc_password if creds else None,
        force_refresh=force_refresh
    )
    return {
        "configured": data.get("configured", False),
        "connection_error": data.get("connection_error"),
        "stats": data.get("stats"),
        "ues": data.get("ues", []),
        "matieres": data.get("matieres", []),
        "grades": data.get("recent_grades", [])
    }

@router.get("/absences")
def get_absences(
    force_refresh: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    creds = current_user.credentials
    data = fetch_scodoc_data(
        user_id=current_user.id,
        url=creds.scodoc_url if creds else None,
        username=creds.scodoc_username if creds else None,
        password=creds.scodoc_password if creds else None,
        force_refresh=force_refresh
    )
    return data.get("absences", {})


@router.get("/evaluation/{evaluation_id}/distribution")
def get_evaluation_distribution(
    evaluation_id: int,
    min_promo: Optional[float] = Query(None, ge=-20, le=20),  # negatif possible : bonus / malus
    moy_promo: Optional[float] = Query(None, ge=-20, le=20),  # negatif possible : bonus / malus
    max_promo: Optional[float] = Query(None, ge=-20, le=20),  # negatif possible : bonus / malus
    total_promo: Optional[int] = Query(None, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    creds = current_user.credentials
    from ..services.scodoc_service import fetch_evaluation_distribution
    return fetch_evaluation_distribution(
        user_id=current_user.id,
        url=creds.scodoc_url if creds else None,
        username=creds.scodoc_username if creds else None,
        password=creds.scodoc_password if creds else None,
        evaluation_id=evaluation_id,
        min_promo=min_promo,
        moy_promo=moy_promo,
        max_promo=max_promo,
        total_promo=total_promo
    )



@router.get("/history")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Evolution quotidienne de la moyenne generale et du rang (un point par jour de connexion)."""
    from ..models import GradeSnapshot
    rows = (
        db.query(GradeSnapshot)
        .filter(GradeSnapshot.user_id == current_user.id)
        .order_by(GradeSnapshot.day.asc())
        .all()
    )
    return [
        {"day": r.day, "moyenne": r.moyenne, "rang": r.rang, "total_promo": r.total_promo, "moy_promo": r.moy_promo}
        for r in rows
    ]


@router.get("/history/details")
def get_history_details(
    kind: Optional[str] = Query(None, description="general | ue | matiere | eval | absences"),
    key: Optional[str] = Query(None, description="Code de l'UE / matiere, id d'evaluation"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Historique jour par jour de toutes les valeurs suivies (non affiche dans l'interface pour le moment)."""
    import json
    from ..models import MetricSnapshot
    q = db.query(MetricSnapshot).filter(MetricSnapshot.user_id == current_user.id)
    if kind:
        q = q.filter(MetricSnapshot.kind == kind)
    if key:
        q = q.filter(MetricSnapshot.key == key)
    return [
        {
            "kind": r.kind, "key": r.key, "day": r.day, "label": r.label, "value": r.value, "rang": r.rang,
            "total_promo": r.total_promo, "min_promo": r.min_promo, "moy_promo": r.moy_promo, "max_promo": r.max_promo,
            "extra": json.loads(r.extra) if r.extra else None, "baseline": r.baseline,
        }
        for r in q.order_by(MetricSnapshot.kind, MetricSnapshot.key, MetricSnapshot.day).all()
    ]
