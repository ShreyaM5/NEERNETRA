from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.spill import SpillDetail, SpillListResponse, SpillSummary
from backend.app.services import impact_service, intel_service, map_service

router = APIRouter(prefix="/map", tags=["map"])


@router.get("/spills", response_model=SpillListResponse)
def list_spills(
    bbox: str | None = None,
    db: Session = Depends(get_db),
):
    spills = map_service.list_spills(db, bbox)
    return SpillListResponse(spills=spills, count=len(spills))


@router.get("/spills/{spill_id}", response_model=SpillDetail)
def get_spill(spill_id: int, db: Session = Depends(get_db)):
    detail = map_service.get_spill(db, spill_id)
    # Attach the structured impact assessment so map displays have context.
    detail.impact = impact_service.get_assessment(db, spill_id)
    return detail


@router.get("/spills/{spill_id}/intel")
def get_spill_intel(spill_id: int, db: Session = Depends(get_db)):
    """Return the consolidated intelligence bundle for a spill.

    Aggregates impact, dark-vessel intelligence and cause analysis (each produced
    by its owning module service) into a single response for the interactive map.
    """
    return intel_service.spill_intel_bundle(db, spill_id)


@router.get("/bounds")
def get_bounds(db: Session = Depends(get_db)):
    return map_service.get_bounds(db)
