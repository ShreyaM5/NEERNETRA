from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas.report import (
    AreaReportRequest,
    ReportListResponse,
    ReportSummary,
    SpillReportRequest,
)
from backend.app.services import report_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/spill")
def generate_spill_report(req: SpillReportRequest, db: Session = Depends(get_db)):
    """Generate an Individual Spill Report for a given spill."""
    report = report_service.generate_spill_report(db, req.spill_id)
    detail = report_service._to_detail(report)
    return {"report_id": report.id, "status": report.status, "detail": detail}


@router.post("/area")
def generate_area_report(req: AreaReportRequest, db: Session = Depends(get_db)):
    """Generate an Area-wise Spill Analysis Report."""
    report = report_service.generate_area_report(db, req.bbox, req.since)
    detail = report_service._to_detail(report)
    return {"report_id": report.id, "status": report.status, "detail": detail}


@router.get("", response_model=ReportListResponse)
def list_reports(db: Session = Depends(get_db)):
    reports = report_service.list_reports(db)
    return ReportListResponse(reports=[ReportSummary(**r) for r in reports], count=len(reports))


@router.get("/{report_id}/html", response_class=HTMLResponse)
def get_report_html(report_id: int, db: Session = Depends(get_db)):
    """Return the rendered HTML document for a report."""
    detail = report_service.get_report(db, report_id)
    return HTMLResponse(content=detail.get("html") or "<p>No HTML available for this report.</p>")


@router.get("/{report_id}")
def get_report(report_id: int, db: Session = Depends(get_db)):
    """Return the full report (payload + html) for a given report id."""
    return report_service.get_report(db, report_id)
