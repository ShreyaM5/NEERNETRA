from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.services import impact_service

router = APIRouter(prefix="/impact", tags=["impact"])


@router.get("/zones")
def list_zones() -> dict[str, Any]:
    """Return available GIS reference layers (fisheries, coasts, marine areas).

    Exposed so the frontend map can render reference layer geometries. This is
    intentionally kept separate from the numeric impact assessment.
    """
    return impact_service.reference_layers()


@router.get("/{spill_id}")
def get_impact(spill_id: int, db: Session = Depends(get_db)):
    """Return (computing if needed) the persisted impact assessment for a spill."""
    return impact_service.get_assessment(db, spill_id)


@router.post("/{spill_id}/analyze", status_code=200)
def analyze(spill_id: int, db: Session = Depends(get_db)):
    """(Re)compute and persist the impact assessment for a spill, returning it."""
    return impact_service.compute_and_store(db, spill_id)
