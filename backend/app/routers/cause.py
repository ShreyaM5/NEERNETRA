from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.cause import CauseAnalysisData, CauseListResponse
from backend.app.services import cause_service

router = APIRouter(prefix="/cause", tags=["cause"])


@router.post("/analyze/{spill_id}", response_model=CauseAnalysisData)
def analyze(spill_id: int, db: Session = Depends(get_db)):
    """Evaluate possible cause(s) for a spill from available evidence.

    Returns the possible cause category together with confidence, supporting
    factors, uncertainty and the evidence used. The result is a possible cause
    for investigation, never a confirmed determination.
    """
    return cause_service.analyze_spill(db, spill_id, persist=True)


@router.get("/{spill_id}", response_model=CauseAnalysisData)
def get_analysis(spill_id: int, db: Session = Depends(get_db)):
    """Return (computing if needed) the persisted cause assessment for a spill."""
    return cause_service.get_assessment(db, spill_id)


@router.get("", response_model=CauseListResponse)
def list_analyses(limit: int = 100, db: Session = Depends(get_db)):
    """List recent persisted cause assessments (for the dashboard)."""
    assessments = cause_service.list_assessments(db, limit)
    return CauseListResponse(assessments=assessments, count=len(assessments))
