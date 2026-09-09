"""Spill Intelligence Orchestration service.

Aggregates the output of the five core NEERNETRA modules into a single,
consistent "intel bundle" for a spill so the interactive map (and the frontend
generally) can present one unified view. This service does NOT re-implement any
module logic - it reuses the existing per-module services:

  * Interactive Map            -> map_service (spill record / geometry)
  * Env & Fisheries Impact     -> impact_service.get_assessment
  * Dark Vessel Intelligence   -> vessel_service.analyze_spill
  * Cause Analysis             -> cause_service.analyze_spill (fed vessel findings)

Cause analysis consumes the freshly-computed dark-vessel intelligence so the two
modules stay consistent within a single bundle rather than the frontend having
to orchestrate and risk duplicating that relationship.
"""
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.services import cause_service, impact_service, map_service, vessel_service


def spill_intel_bundle(db: Session, spill_id: int) -> dict:
    """Return the full, module-integrated intelligence bundle for one spill.

    The bundle contains the spill record, the environmental & fisheries impact
    assessment, the dark-vessel intelligence findings, and the cause analysis.
    Each element is produced by its owning module service; this function only
    sequences and assembles them.
    """
    detail = map_service.get_spill(db, spill_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Spill {spill_id} not found")

    # 1. Environmental & Fisheries Impact (also carries spill reference + GIS status).
    impact = impact_service.get_assessment(db, spill_id)

    # 2. Dark Vessel Intelligence (runs + persists, returns full findings).
    vessels = vessel_service.analyze_spill(db, spill_id)

    # 3. Cause Analysis - fed the vessel findings computed above for consistency.
    cause = cause_service.analyze_spill(
        db, spill_id, vessel_info=vessels, persist=True
    )

    return {
        "spill_id": spill_id,
        "spill_detail": detail,
        "impact": impact,
        "vessel_intelligence": vessels,
        "cause_analysis": cause,
    }


def area_intel_summary(db: Session, bbox: str | None = None, since: str | None = None) -> dict:
    """Aggregate high-level intel across multiple spills for the area report.

    Delegates to existing report-building logic so aggregation is not duplicated
    here; it returns the compact summary used to confirm the area scope before a
    full report is generated.
    """
    from backend.app.services import report_service

    spills = report_service._query_spills(db, bbox, since)
    return {
        "status": "ok",
        "scoped_spill_count": len(spills),
        "spills": [
            {
                "id": s.id,
                "name": s.name,
                "severity": s.severity,
                "area_km2": s.area_km2,
                "confidence": s.confidence,
                "detection_time": s.detection_time,
            }
            for s in spills
        ],
    }
