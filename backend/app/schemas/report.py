from typing import Any, Optional

from pydantic import BaseModel, Field


class SpillReportRequest(BaseModel):
    """Parameters to generate an individual spill report."""

    spill_id: int = Field(..., description="ID of the oil spill to report on")


class AreaReportRequest(BaseModel):
    """Parameters to generate an area-wise spill analysis report."""

    # Optional bounding box: minLng,minLat,maxLng,maxLat. If omitted, all spills are included.
    bbox: Optional[str] = Field(
        default=None, description="Optional bounding box (minLng,minLat,maxLng,maxLat)"
    )
    # Optional time filter: ISO date string, only spills detected at/after this are included.
    since: Optional[str] = Field(default=None, description="Only include spills detected on/after this ISO date")


class ReportSummary(BaseModel):
    """Lightweight summary for listing reports."""

    id: int
    report_type: str
    title: Optional[str] = None
    spill_id: Optional[int] = None
    status: str
    created_at: str


class ReportDetail(ReportSummary):
    """Full report including structured payload and HTML document."""

    payload: Optional[Any] = None
    html: Optional[str] = None
    error_detail: Optional[str] = None
    area_params: Optional[Any] = None


class GenerateSpillReportResponse(BaseModel):
    report_id: int
    status: str
    detail: ReportDetail


class GenerateAreaReportResponse(BaseModel):
    report_id: int
    status: str
    detail: ReportDetail


class ReportListResponse(BaseModel):
    reports: list[ReportSummary]
    count: int
