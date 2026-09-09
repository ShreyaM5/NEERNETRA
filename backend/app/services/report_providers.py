"""Optional data providers used by the report builders.

These providers surface data from the analysis modules (Dark Vessel Intelligence
and Oil Spill Cause Analysis). They return an explicit "not_available" status
rather than fabricated values if a module cannot be loaded, and are structured so
the report builders can plug in real data cleanly.

Each provider returns a dict with at least:
    {"status": "available" | "not_available", ...}
"""
from typing import Any


def vessel_intelligence(spill_id: int, context: dict[str, Any] | None = None) -> dict:
    """Nearby / suspicious vessel information for a spill.

    Delegates to the Dark Vessel Intelligence service (``vessel_service``). The
    service flags vessels that may have been operating near the spill without
    corresponding tracking information and returns structured findings with
    cautious, investigative terminology. Falls back to an explicit
    "not_available" status if the module is unavailable.
    """
    try:
        from backend.app.services import vessel_service

        return _try_call(vessel_service, "nearby_vessels_for_report", spill_id, context)
    except (ImportError, ModuleNotFoundError):
        pass

    return {
        "status": "not_available",
        "reason": "Dark Vessel Intelligence module not yet implemented",
        "nearby_vessels": [],
        "count": 0,
    }


def vessel_intelligence_summary(spills_ids: list[int], context: dict[str, Any] | None = None) -> dict:
    """Area-level vessel intelligence summary (aggregated)."""
    try:
        from backend.app.services import vessel_service

        return _try_call(vessel_service, "vessel_intelligence_summary_for_report", spills_ids, context)
    except (ImportError, ModuleNotFoundError):
        return {
            "status": "not_available",
            "reason": "Dark Vessel Intelligence module not yet implemented",
        }


def cause_analysis(spill_id: int, context: dict[str, Any] | None = None) -> dict:
    """Probable cause analysis for a spill.

    Delegates to the Oil Spill Cause Analysis service (``cause_service``). The
    service evaluates available evidence (location, geometry, temporal info,
    vessel/dark-vessel intelligence, spatial relationships) and returns a
    *possible* cause category with confidence, supporting factors, uncertainty,
    and evidence used - never a confirmed determination. Falls back to an
    explicit "not_available" status when the module is unavailable.
    """
    try:
        from backend.app.services import cause_service

        return _try_call(cause_service, "assess_for_report", spill_id, context)
    except (ImportError, ModuleNotFoundError):
        pass

    return {
        "status": "not_available",
        "reason": "Oil Spill Cause Analysis module not yet implemented",
        "probable_cause": None,
        "confidence": None,
        "contributing_factors": [],
    }


def cause_distribution(spills_ids: list[int], context: dict[str, Any] | None = None) -> dict:
    """Area-level cause distribution across a set of spills."""
    try:
        from backend.app.services import cause_service

        return _try_call(cause_service, "cause_distribution_for_report", spills_ids, context)
    except (ImportError, ModuleNotFoundError):
        return {
            "status": "not_available",
            "reason": "Oil Spill Cause Analysis module not yet implemented",
        }


def _try_call(module, fn_name: str, *args):
    """Call `module.<fn>` if it exists, else return not_available."""
    fn = getattr(module, fn_name, None)
    if callable(fn):
        return fn(*args)
    return {"status": "not_available", "reason": "Provider function not implemented"}
