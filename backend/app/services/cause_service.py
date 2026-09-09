"""Oil Spill Cause Analysis service.

This module analyses the available evidence associated with a detected spill and
generates *possible* cause categories. It is intentionally investigative and
probabilistic: an inferred cause is presented as a candidate for further
investigation, never as confirmed fact.

Possible cause categories:
  * vessel_related         - a vessel may have been operating near or within the spill
  * infrastructure_related - offshore / coastal infrastructure may be implicated
  * natural_other          - natural or non-anthropogenic causes are more plausible
  * unknown                - insufficient evidence to infer a cause

Evidence considered (when available):
  * spill location & geometry
  * temporal information (detection time, recency)
  * nearby / dark-vessel intelligence (flag status, proximity, tracking)
  * spatial relationships (proximity to coasts, marine areas, fisheries zones)
  * historical / contextual reference data

The output for a single spill contains:
  * possible cause category
  * confidence / strength of evidence (0..1 and a qualitative level)
  * supporting factors
  * uncertainty
  * evidence used

If insufficient evidence exists, the category is set to
"Unknown/Insufficient Evidence". The module is reusable by both the dashboard
(through its own router / persisted assessments) and the report-generation
system (through the provider bridge in ``report_providers``).
"""
import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.cause import CauseAssessment
from backend.app.models.spill import OilSpill
from backend.app.services import impact_service, vessel_service

# Category keys and their human-readable labels.
CATEGORY_LABELS = {
    "vessel_related": "Vessel-related",
    "infrastructure_related": "Infrastructure-related",
    "natural_other": "Natural/Other",
    "unknown": "Unknown/Insufficient Evidence",
}

UNKNOWN_KEY = "unknown"


def _round(value, ndigits=2):
    return round(value, ndigits) if value is not None else None


def _confidence_level(score: float) -> str:
    if score >= 0.7:
        return "high"
    if score >= 0.45:
        return "medium"
    return "low"


# ---------------------------------------------------------------------------
# Core analyzer
# ---------------------------------------------------------------------------
class CauseAnalyzer:
    """Evaluate possible causes for a single spill from its evidence.

    The analyzer applies a simple, transparent scoring model: each evidence
    signal contributes weighted support towards one or more cause categories,
    and the category with the highest accumulated score is reported (subject to
    a minimum-evidence threshold). Uncertainty and the evidence actually used are
    recorded alongside so consumers can judge how much weight to give the result.
    """

    # Evidence-threshold: a category must reach this score to be reported.
    MIN_SCORE = 0.35

    def __init__(self, spill: OilSpill, assessment: dict | None = None, vessel_info: dict | None = None):
        self.spill = spill
        self.assessment = assessment or {}
        self.vessel_info = vessel_info or {}

    # ------------------------------------------------------------------ #
    # Signal extraction
    # ------------------------------------------------------------------ #
    def _flagged_vessels(self) -> list[dict]:
        findings = self.vessel_info.get("findings", []) if self.vessel_info.get("status") == "available" else []
        return [f for f in findings if f.get("flag_status") != "CLEAR"]

    def _observed_vessels(self) -> list[dict]:
        return self.vessel_info.get("findings", []) if self.vessel_info.get("status") == "available" else []

    def _nearest_coast(self) -> dict | None:
        return self.assessment.get("coasts", {}).get("nearest")

    def _spill_geometry(self) -> dict | None:
        try:
            from backend.app.core import geo
            geom_json = geo.geojson_to_geometry(self.spill.geometry)
            return geom_json
        except Exception:
            return None

    def _areas_intersected(self) -> list[dict]:
        """Marine protected areas that intersect the spill geometry."""
        areas = self.assessment.get("marine_areas", {}).get("findings", [])
        return [a for a in areas if a.get("intersects_spill")]

    # ------------------------------------------------------------------ #
    # Scoring
    # ------------------------------------------------------------------ #
    def scores(self) -> dict[str, float]:
        flagged = self._flagged_vessels()
        observed = self._observed_vessels()
        nearest = self._nearest_coast()
        coast_type = (nearest or {}).get("coast_type")
        areas_int = self._areas_intersected()

        # vessel_related support
        vessel_score = 0.0
        vessel_factors = []
        if flagged:
            vessel_score += 0.5
            vessel_factors.append(
                f"{len(flagged)} vessel(s) flagged as requiring investigation near this spill"
            )
            close_flags = [f for f in flagged if (f.get("distance_from_spill_km") or 1e9) <= 30]
            if close_flags:
                vessel_score += 0.25
                vessel_factors.append("flagged vessel(s) within 30 km of the spill")
        if observed and vessel_score < 0.5:
            vessel_score += 0.15
            vessel_factors.append(f"{len(observed)} vessel(s) observed in proximity (not flagged)")
        if nearest and coast_type == "industrial":
            vessel_score += 0.1
            vessel_factors.append("spill near an industrial coastline (possible port/traffic activity)")

        # infrastructure_related support
        infr_score = 0.0
        infr_factors = []
        if coast_type == "industrial":
            infr_score += 0.45
            infr_factors.append("spill located near an industrial/port coastline")
        if nearest and nearest.get("distance_km", 1e9) <= 20:
            infr_score += 0.15
            infr_factors.append("spill within 20 km of a coastal reference point")
        if areas_int:
            infr_score += 0.1
            infr_factors.append("spill intersects a managed marine area (possible nearby installments)")

        # natural_other support
        natural_score = 0.0
        natural_factors = []
        if not observed:
            natural_score += 0.35
            natural_factors.append("no vessels observed in proximity to the spill")
        if nearest is None or (nearest.get("distance_km") or 1e9) > 100:
            natural_score += 0.3
            natural_factors.append("spill is remote from coasts/reference points")
        if not areas_int:
            natural_score += 0.1
            natural_factors.append("no managed marine area intersection recorded")

        return {
            "vessel_related": vessel_score,
            "infrastructure_related": infr_score,
            "natural_other": natural_score,
        }

    def _balance_scores(self, scores: dict[str, float]) -> dict[str, float]:
        """Normalise scores relative to the total so they sum to ~1 for ranking."""
        total = sum(scores.values())
        if total <= 0:
            return scores
        return {k: v / total for k, v in scores.items()}

    # ------------------------------------------------------------------ #
    # Assembly
    # ------------------------------------------------------------------ #
    def analyze(self) -> dict:
        raw = self.scores()
        balanced = self._balance_scores(raw)
        ordered = sorted(raw.items(), key=lambda kv: kv[1], reverse=True)
        best_key, best_score = ordered[0]
        remaining = ordered[1:]

        evidence_used = self._evidence_list()

        # Insufficient evidence: no substantive discriminating signal is present
        # (no vessels observed, no coastal reference, no spatial intersection).
        if not self._has_substantive_evidence():
            return self._unknown_result(balanced, evidence_used)

        if best_score < self.MIN_SCORE or not evidence_used:
            return self._unknown_result(balanced, evidence_used)

        # Confidence reflects the strength of the leading signal plus separation
        # from the runner-up, capped at a conservative 0..1.
        runner_score = remaining[0][1] if remaining else 0.0
        separation = best_score - runner_score
        confidence = round(min(best_score + separation * 0.3, 0.95), 2)
        confidence = round(max(confidence, 0.25), 2)

        supporting_factors = self._supporting_factors(best_key, balanced)
        uncertainty = self._uncertainty(best_key, balanced, best_score)

        return {
            "status": "available",
            "spill_id": self.spill.id,
            "possible_cause": CATEGORY_LABELS[best_key],
            "possible_cause_key": best_key,
            "confidence": confidence,
            "confidence_level": _confidence_level(confidence),
            "supporting_factors": supporting_factors,
            "uncertainty": uncertainty,
            "evidence_used": evidence_used,
            "candidate_scores": {k: _round(v) for k, v in balanced.items()},
            "category_lookup": dict(CATEGORY_LABELS),
            "note": (
                "This is a possible cause inferred from available evidence and "
                "is not a confirmed determination. It is intended to guide "
                "further investigation."
            ),
        }

    def _has_substantive_evidence(self) -> bool:
        """True when at least one real discriminating signal is available.

        A spill with no observed vessels, no nearest coastal reference, and no
        spatial intersection with managed marine areas carries insufficient
        evidence to infer a cause and is returned as "Unknown/Insufficient
        Evidence" rather than forcing a category.
        """
        if self._flagged_vessels() or self._observed_vessels():
            return True
        if self._nearest_coast():
            return True
        if self._areas_intersected():
            return True
        return False

    def _unknown_result(self, balanced: dict[str, float], evidence_used: list[str]) -> dict:
        # Strength of evidence for the leading (reluctantly chosen) category is
        # low by construction; report a conservative low confidence rather than
        # the raw (often 1.0 after normalisation) score, which would be misleading.
        confidence = _round(min(max(balanced.values(), default=0), 0.3))
        return {
            "status": "available",
            "spill_id": self.spill.id,
            "possible_cause": CATEGORY_LABELS[UNKNOWN_KEY],
            "possible_cause_key": UNKNOWN_KEY,
            "confidence": confidence,
            "confidence_level": "low",
            "supporting_factors": [],
            "uncertainty": (
                "Available evidence is insufficient to infer a likely cause "
                "(e.g. no nearby vessels, no distinctive infrastructure or "
                "remote-location indicators)."
            ),
            "evidence_used": evidence_used,
            "candidate_scores": {k: _round(v) for k, v in balanced.items() if v > 0},
            "category_lookup": dict(CATEGORY_LABELS),
            "note": (
                "Insufficient evidence was available to confidently attribute "
                "a cause. No inferred category is presented as confirmed."
            ),
        }

    def _evidence_list(self) -> list[str]:
        evidence = []
        flagged = self._flagged_vessels()
        observed = self._observed_vessels()
        if flagged:
            evidence.append(f"{len(flagged)} flagged vessel(s) requiring investigation near the spill")
        elif observed:
            evidence.append(f"{len(observed)} vessel(s) observed in proximity without flagging")
        nearest = self._nearest_coast()
        if nearest:
            evidence.append(
                f"nearest coastal reference: {nearest.get('name')} "
                f"({nearest.get('coast_type')}, {nearest.get('distance_km')} km)"
            )
        areas_int = self._areas_intersected()
        if areas_int:
            evidence.append(
                f"spill intersects {len(areas_int)} managed marine area(s)"
            )
        evidence.append(f"spill extent/area: {self.spill.area_km2} km²; severity: {self.spill.severity}")
        evidence.append(f"satellite source: {self.spill.satellite_source}")
        return evidence

    def _supporting_factors(self, key: str, balanced: dict[str, float]) -> list[str]:
        top = sorted(balanced.items(), key=lambda kv: kv[1], reverse=True)
        return [
            f"{CATEGORY_LABELS[k]} evidence score: {_round(v)}" for k, v in top if v > 0
        ]

    def _uncertainty(self, key: str, balanced: dict[str, float], best_score: float) -> list[str]:
        uncertainties = []
        if best_score < 0.6:
            uncertainties.append(
                "Evidence strength is moderate; the leading category is not strongly dominant."
            )
        others = [k for k, v in balanced.items() if k != key and v > 0]
        if others:
            uncertainties.append(
                f"Alternative categories with nonzero support: {', '.join(others)}."
            )
        uncertainties.append(
            "Cause category is inferred from indirect indicators and requires operational confirmation."
        )
        return uncertainties


# ---------------------------------------------------------------------------
# Public / persistence helpers (reusable by dashboard + reports)
# ---------------------------------------------------------------------------
def analyze_spill(
    db: Session,
    spill_id: int,
    vessel_info: dict | None = None,
    persist: bool = True,
) -> dict:
    """Run cause analysis for a spill and optionally persist the assessment.

    ``vessel_info`` may be provided by a caller (e.g. the report builder passing
    Dark Vessel Intelligence output). When omitted, the analyzer pulls the latest
    flagged-vessel context lazily where available.
    """
    spill = db.get(OilSpill, spill_id)
    if spill is None:
        raise HTTPException(status_code=404, detail=f"Spill {spill_id} not found")

    assessment = impact_service.get_assessment(db, spill_id)

    if vessel_info is None:
        vessel_info = _load_vessel_context(db, spill_id)

    analyzer = CauseAnalyzer(spill, assessment, vessel_info)
    result = analyzer.analyze()

    if persist:
        _store(db, spill_id, result)
    return result


def _load_vessel_context(db: Session, spill_id: int) -> dict:
    """Retrieve the most recent dark-vessel intelligence findings for a spill."""
    try:
        flagged = vessel_service.get_flagged_cases(db, spill_id)
    except Exception:
        flagged = []
    findings = []
    for c in flagged:
        findings.append(
            {
                "vessel_id": c.get("vessel_id"),
                "vessel_name": c.get("vessel_name"),
                "flag_status": c.get("flag_status"),
                "tracking_status": c.get("tracking_status"),
                "distance_from_spill_km": c.get("distance_from_spill_km"),
                "confidence": c.get("confidence"),
            }
        )
    return {
        "status": "available" if findings else "not_available",
        "findings": findings,
    }


def _store(db: Session, spill_id: int, result: dict) -> None:
    stored = db.query(CauseAssessment).filter(CauseAssessment.spill_id == spill_id).first()
    if stored is None:
        stored = CauseAssessment(spill_id=spill_id)
        db.add(stored)
    stored.possible_cause = result["possible_cause"]
    stored.category = result["possible_cause_key"]
    stored.confidence = result.get("confidence")
    stored.confidence_level = result.get("confidence_level")
    stored.data = json.dumps(result, default=str)
    db.commit()
    db.refresh(stored)


def get_assessment(db: Session, spill_id: int) -> dict:
    """Return a persisted cause assessment, computing it if absent."""
    stored = db.query(CauseAssessment).filter(CauseAssessment.spill_id == spill_id).first()
    if stored is not None:
        return json.loads(stored.data)
    return analyze_spill(db, spill_id, persist=True)


def list_assessments(db: Session, limit: int = 100) -> list[dict]:
    rows = (
        db.query(CauseAssessment)
        .order_by(CauseAssessment.generated_at.desc())
        .limit(limit)
        .all()
    )
    return [json.loads(r.data) for r in rows]


# ---------------------------------------------------------------------------
# Provider entry points (used by report builders)
# ---------------------------------------------------------------------------
def assess_for_report(spill_id: int, context: dict | None = None) -> dict:
    """Cause analysis entry point for the single-spill report provider."""
    db = (context or {}).get("db")
    if db is None:
        return _not_available("Cause analysis requires a database session")
    try:
        vessel_info = (context or {}).get("vessels")
        return analyze_spill(db, spill_id, vessel_info=vessel_info, persist=True)
    except HTTPException:
        return _not_available("Spill not found; cause analysis unavailable")


def cause_distribution_for_report(spills_ids: list[int], context: dict | None = None) -> dict:
    """Aggregated cause distribution across a set of spills for area reports."""
    db = (context or {}).get("db")
    if db is None:
        return _not_available("Cause analysis requires a database session")

    from collections import Counter

    counts = Counter()
    entries = []
    for sid in spills_ids:
        try:
            res = get_assessment(db, sid)
        except HTTPException:
            continue
        key = res.get("possible_cause_key", UNKNOWN_KEY)
        counts[key] += 1
        entries.append(
            {
                "spill_id": sid,
                "possible_cause": res.get("possible_cause"),
                "possible_cause_key": key,
                "confidence": res.get("confidence"),
                "confidence_level": res.get("confidence_level"),
            }
        )

    return {
        "status": "available",
        "total": len(spills_ids),
        "analysed": len(entries),
        "distribution": {CATEGORY_LABELS[k]: v for k, v in dict(counts).items()},
        "distribution_by_key": dict(counts),
        "entries": entries,
        "note": "Distribution reflects possible causes inferred from available evidence; not confirmed determinations.",
    }


def _not_available(reason: str) -> dict:
    return {
        "status": "not_available",
        "reason": reason,
        "possible_cause": None,
        "confidence": None,
        "contributing_factors": [],
    }
