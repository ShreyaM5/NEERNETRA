import json
from datetime import datetime
from typing import Any, Optional

from fastapi import HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.models.spill import OilSpill
from backend.app.schemas.spill import SpillDetail, SpillSummary


def _iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.isoformat() if dt else None


def _geometry_to_json(value: Optional[str]) -> Optional[Any]:
    if not value:
        return None
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return None


def to_summary(spill: OilSpill) -> SpillSummary:
    return SpillSummary(
        id=spill.id,
        name=spill.name,
        detection_time=_iso(spill.detection_time),
        latitude=spill.latitude,
        longitude=spill.longitude,
        area_km2=spill.area_km2,
        severity=spill.severity,
        confidence=spill.confidence,
    )


def to_detail(spill: OilSpill) -> SpillDetail:
    summary = to_summary(spill)
    return SpillDetail(
        **summary.model_dump(),
        geometry=_geometry_to_json(spill.geometry),
        satellite_source=spill.satellite_source,
        environment=_geometry_to_json(spill.environment),
    )


def list_spills(
    db: Session,
    bbox: Optional[str] = Query(None, description="minLng,minLat,maxLng,maxLat"),
) -> list[SpillSummary]:
    stmt = select(OilSpill).order_by(OilSpill.detection_time.desc())

    if bbox:
        parts = bbox.split(",")
        if len(parts) != 4:
            raise HTTPException(status_code=400, detail="bbox must be minLng,minLat,maxLng,maxLat")
        try:
            min_lng, min_lat, max_lng, max_lat = [float(p) for p in parts]
        except ValueError:
            raise HTTPException(status_code=400, detail="bbox values must be numbers")
        stmt = stmt.where(
            or_(
                OilSpill.longitude.between(min_lng, max_lng),
                OilSpill.latitude.between(min_lat, max_lat),
            )
        )

    spills = db.execute(stmt).scalars().all()
    return [to_summary(s) for s in spills]


def get_spill(db: Session, spill_id: int) -> SpillDetail:
    spill = db.get(OilSpill, spill_id)
    if spill is None:
        raise HTTPException(status_code=404, detail=f"Spill {spill_id} not found")
    return to_detail(spill)


# ---------------------------------------------------------------------------
# Bounding box statistics helper (for map extent queries)
# ---------------------------------------------------------------------------
def get_bounds(db: Session) -> dict:
    result = db.execute(
        select(
            func.min(OilSpill.latitude),
            func.max(OilSpill.latitude),
            func.min(OilSpill.longitude),
            func.max(OilSpill.longitude),
        )
    ).one()
    min_lat, max_lat, min_lng, max_lng = result
    return {"minLat": min_lat, "maxLat": max_lat, "minLng": min_lng, "maxLng": max_lng}
