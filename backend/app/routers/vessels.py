from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.vessel import (
    FlaggedCase,
    FlaggedVesselListResponse,
    ProximityParam,
    VesselIntelligenceResponse,
)
from backend.app.services import vessel_service

router = APIRouter(prefix="/vessels", tags=["vessels"])


@router.get("/datasets")
def dataset_status():
    """List vessel data sources available to the intelligence module (available vs http)."""
    return vessel_service.dataset_status_public()


@router.post("/analyze/{spill_id}", response_model=VesselIntelligenceResponse)
def analyze(spill_id: int, req: ProximityParam | None = None, db: Session = Depends(get_db)):
    """Run Dark Vessel Intelligence for a spill and persist flagged cases."""
    proximity = req.proximity_km if req else 50.0
    return vessel_service.analyze_spill(db, spill_id, proximity_km=proximity)


@router.get("/flagged/{spill_id}", response_model=FlaggedVesselListResponse)
def flagged_for_spill(spill_id: int, db: Session = Depends(get_db)):
    """Return the persisted flagged-vessel cases for a spill."""
    cases = vessel_service.get_flagged_cases(db, spill_id)
    return FlaggedVesselListResponse(cases=[FlaggedCase(**c) for c in cases], count=len(cases))
