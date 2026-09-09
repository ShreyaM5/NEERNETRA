"""Dark Vessel Intelligence service.

The objective of this module is to identify vessels that may require
investigation based on discrepancies between available vessel tracking
information and observed satellite imagery.

The detector compares:

  * satellite-observed vessel locations (radar / satellite detections)
  * available vessel-tracking / AIS information
  * detection timestamps
  * vessel positions
  * spatial proximity to a detected oil spill

A vessel is *flagged* (i.e. marked as *requiring investigation*) when the data
indicates it may have been operating near a spill without corresponding tracking
information. This is an investigative signal only. The module deliberately does
NOT assert that any vessel is responsible for an oil spill; it only surfaces:

  * flagged vessel
  * potential association
  * requires investigation

Terminology throughout the payload reflects this: "flag_status", "potential
association", and "requires investigation".

Data sources are loaded via ``backend.app.core.vessels.loader`` in a modular
way. Additional vessel datasets (e.g. terrestrial AIS, LRIT, domain radar) can
be integrated later by registering them in the loader and providing a small
normalisation adapter here - the analysis engine itself is source-agnostic.
"""
import json
from datetime import datetime
from statistics import median

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.core import geo
from backend.app.core.vessels import loader
from backend.app.models.flagged_vessel import FlaggedVessel
from backend.app.models.spill import OilSpill

# Maximum distance from a spill centroid within which an observed vessel is
# considered spatially relevant to the spill. Beyond this, the vessel is out of
# scope and not evaluated for flagging.
DEFAULT_PROXIMITY_KM = 50.0

# A dark contact (observed with no identifier and no tracking) can switch off
# its tracking system and sail away from the spill after a release. Such a
# vessel is therefore searched over a wider radius so an evading contact is
# still surfaced even when it has travelled well beyond the close-proximity
# band. Closer contacts carry stronger signal (higher confidence).
DARK_SEARCH_RADIUS_KM = 250.0

# Minimum tracking-consistency gap before a tracked vessel is flagged.
POSITION_TOLERANCE_KM = 5.0
TIME_TOLERANCE_MINUTES = 60


def _round(value, ndigits=2):
    return round(value, ndigits) if value is not None else None


# ---------------------------------------------------------------------------
# Normalisation adapters
#
# Each adapter turns a raw loaded feature (from a source-agnostic dataset) into
# a uniform "vessel record" that the analysis engine can compare. Add a new
# adapter here when integrating an additional vessel dataset.
# ---------------------------------------------------------------------------
def _coord(feature):
    """Return (lat, lng) from a vessel feature's point geometry."""
    g = feature.geometry
    if g is None:
        return None
    return (g.y, g.x)


def _normalise_satellite(feature) -> dict:
    lat, lng = _coord(feature) or (None, None)
    return {
        "record_id": feature.id,
        "vessel_id": feature.properties.get("vessel_id"),
        "vessel_name": feature.properties.get("vessel_name"),
        "mmsi": feature.properties.get("mmsi"),
        "source": "satellite_observation",
        "observation_time": feature.properties.get("observation_time"),
        "latitude": lat,
        "longitude": lng,
        "signal_type": feature.properties.get("signal_type"),
        "has_ais": bool(feature.properties.get("has_ais", False)),
        "confidence": feature.properties.get("confidence"),
    }


def _normalise_ais(feature) -> dict:
    lat, lng = _coord(feature) or (None, None)
    return {
        "record_id": feature.id,
        "vessel_id": feature.properties.get("vessel_id"),
        "vessel_name": feature.properties.get("vessel_name"),
        "mmsi": feature.properties.get("mmsi"),
        "source": "ais",
        "ais_time": feature.properties.get("ais_time"),
        "latitude": lat,
        "longitude": lng,
        "tracking_status": feature.properties.get("tracking_status", "tracked"),
    }


NORMALISERS = {
    "satellite_observations": _normalise_satellite,
    "ais_tracking": _normalise_ais,
}


def _normalise_dataset(dataset):
    """Normalise a loaded vessel dataset to a list of uniform vessel records."""
    normaliser = NORMALISERS.get(dataset.key)
    if normaliser is None:
        return []
    return [normaliser(f) for f in dataset.features if _coord(f) is not None]


def _parse_ts(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
    except (ValueError, TypeError):
        return None


def _distance_km(obs_lat, obs_lng, spill: OilSpill):
    return geo.haversine_km(obs_lat, obs_lng, spill.latitude, spill.longitude)


# ---------------------------------------------------------------------------
# Core intelligence: the Dark Vessel Analyzer
# ---------------------------------------------------------------------------
class DarkVesselAnalyzer:
    """Flags vessels near a spill that may warrant investigation.

    The analyzer is stateful per-spill (it caches the loaded datasets so that
    analysing many observations in one spill is cheap) but can be constructed
    fresh per call from the module-level helper functions.
    """

    def __init__(self, spill: OilSpill, proximity_km: float = DEFAULT_PROXIMITY_KM):
        self.spill = spill
        self.proximity_km = proximity_km
        datasets = loader.load_all()
        self.satellite = _normalise_dataset(datasets.get("satellite_observations"))
        self.ais = _normalise_dataset(datasets.get("ais_tracking"))
        self._satellite_loaded = datasets.get("satellite_observations").loaded
        self._ais_loaded = datasets.get("ais_tracking").loaded

    def _matching_ais_records(self, vessel_id):
        """All AIS records sharing a vessel identifier with an observation."""
        if not vessel_id:
            return []
        return [r for r in self.ais if r.get("vessel_id") == vessel_id]

    def status(self) -> list[dict]:
        ds = loader.load_all()
        return [
            {
                "key": key,
                "loaded": d.loaded,
                "is_demo": d.is_demo,
                "feature_count": len(d.features),
            }
            for key, d in ds.items()
        ]

    def evaluate(self) -> dict:
        """Return vessel-intelligence findings for this spill.

        Findings are investigative flags only. Each finding identifies:

          - vessel identifier / name when available
          - observed (satellite) location and timestamp
          - distance from the spill
          - tracking status (whether AIS correspondence exists)
          - flag status + confidence
          - supporting evidence

        Language is cautious: vessels are "flagged", associations are
        "potential", and the conclusion is always "requires investigation".
        """
        findings = []
        for obs in self.satellite:
            if obs["latitude"] is None or obs["longitude"] is None:
                continue
            dist = _distance_km(obs["latitude"], obs["longitude"], self.spill)
            # Dark vessels (no identifier/tracking) are searched over a wider
            # radius because they may have disabled tracking and moved away
            # from the spill area after the release.
            is_dark = not obs.get("vessel_id")
            scope_radius = DARK_SEARCH_RADIUS_KM if is_dark else self.proximity_km
            if dist > scope_radius:
                continue

            matching = self._matching_ais_records(obs["vessel_id"])
            evidence = []

            if not obs.get("vessel_id"):
                if dist > self.proximity_km:
                    conclusion, flag_status = self._flag_dark_departure(obs, dist, evidence)
                else:
                    conclusion, flag_status = self._flag_no_identifier(obs, dist, evidence)
            elif matching:
                conclusion, flag_status, evidence = self._compare_with_tracking(obs, matching, dist, evidence)
            else:
                # Observed, has an identifier, but no matching tracking report.
                conclusion = (
                    f"Vessel was observed near the spill ({_round(dist)} km) but no "
                    "corresponding AIS tracking information was found for this "
                    "identifier around the observation time; may have been operating "
                    "without tracking. Requires investigation."
                )
                flag_status = "REQUIRES_INVESTIGATION"
                evidence.append(
                    {
                        "type": "missing_tracking",
                        "detail": "No AIS tracking report found for this vessel identifier.",
                        "source": "ais",
                    }
                )

            findings.append(
                {
                    "vessel_id": obs.get("vessel_id"),
                    "vessel_name": obs.get("vessel_name"),
                    "mmsi": obs.get("mmsi"),
                    "observed": {
                        "latitude": _round(obs["latitude"]),
                        "longitude": _round(obs["longitude"]),
                        "time": obs.get("observation_time"),
                    },
                    "distance_from_spill_km": _round(dist),
                    "tracking_status": self._tracking_status(obs),
                    "flag_status": flag_status,
                    "confidence": self._flag_confidence(obs, len(matching), dist),
                    "conclusion": conclusion,
                    "evidence": evidence,
                }
            )

        findings.sort(key=lambda f: (f["distance_from_spill_km"] is None, f["distance_from_spill_km"] or float("inf")))

        flagged = [f for f in findings if f["flag_status"] != "CLEAR"]
        return {
            "status": "available",
            "spill_id": self.spill.id,
            "count": len(findings),
            "flagged_count": len(flagged),
            "potential_association_count": len(flagged),
            "findings": findings,
            "dataset_status": self.status(),
            "methodology_notes": [
                "Flagged vessels indicate a potential association with the spill and require investigation; they are not asserted to be responsible.",
                "A vessel is flagged when it was observed near the spill without corresponding tracking information, or when its tracked position/time diverges materially from the observation.",
                "Vessels nearer to the spill carry a stronger investigative signal (higher confidence) than distant ones.",
                "A dark contact (no identifier, no tracking correspondence) is searched over a wider radius than a tracked vessel: such a vessel may have switched off its tracking and sailed away from the spill after the release.",
                "Distances are computed from the observed position to the spill centroid.",
                "Vessel datasets are representative/demo data for the MVP unless otherwise indicated in dataset_status.",
            ],
        }

    # ------------------------------------------------------------------ #
    # Flagging helpers
    # ------------------------------------------------------------------ #
    def _tracking_status(self, obs) -> str:
        if obs.get("vessel_id") and self._matching_ais_records(obs["vessel_id"]):
            return "tracked"
        if obs.get("has_ais"):
            return "declared_ais_but_unmatched"
        return "no_tracking_information"

    def _flag_no_identifier(self, obs, dist, evidence) -> tuple[str, str]:
        conclusion = (
            f"Vessel observed near the spill ({_round(dist)} km) carries no vessel "
            "identifier, so it could not be matched to any tracking information; "
            "may have been operating without tracking. Requires investigation."
        )
        evidence.append(
            {
                "type": "missing_identifier",
                "detail": "Satellite observation provides no vessel identifier (IMO/MMSI); cannot establish tracking correspondence.",
                "source": "satellite_observation",
            }
        )
        return conclusion, "REQUIRES_INVESTIGATION"

    def _flag_dark_departure(self, obs, dist, evidence) -> tuple[str, str]:
        """Flag a dark contact observed beyond the close-proximity band.

        A vessel observed without any identifier or tracking correspondence that
        is found further offshore may have switched off its tracking after the
        release and departed the immediate spill area to avoid association.
        """
        conclusion = (
            f"Dark contact observed {_round(dist)} km from the spill with no "
            "identifier or tracking correspondence. A vessel could have disabled "
            "its tracking and moved away from the area after the release; the "
            "distance is consistent with such a departure. Requires investigation."
        )
        evidence.append(
            {
                "type": "dark_departure",
                "detail": (
                    "No vessel identifier or AIS correspondence; observed "
                    f"{_round(dist)} km from the spill, beyond the close-proximity "
                    "band but within the dark-vessel search radius. Consistent with "
                    "operating without tracking and departing the area."
                ),
                "source": "satellite_observation",
            }
        )
        return conclusion, "REQUIRES_INVESTIGATION"

    def _compare_with_tracking(self, obs, matching, dist, evidence) -> tuple[str, str, list]:
        best = min(matching, key=lambda r: _distance_km(r["latitude"], r["longitude"], self.spill))
        pos_gap = geo.haversine_km(
            obs["latitude"], obs["longitude"], best["latitude"], best["longitude"]
        )
        time_gap = None
        obs_ts = _parse_ts(obs.get("observation_time"))
        ais_ts = _parse_ts(best.get("ais_time"))
        if obs_ts and ais_ts:
            time_gap = abs((ais_ts - obs_ts).total_seconds()) / 60.0

        if pos_gap <= POSITION_TOLERANCE_KM and (time_gap is None or time_gap <= TIME_TOLERANCE_MINUTES):
            # Tracking is consistent with the observation - legitimate vessel.
            conclusion = (
                f"Vessel's tracked (AIS) position is consistent with the satellite "
                f"observation ({_round(pos_gap)} km apart); no tracking discrepancy detected."
            )
            evidence.append(
                {
                    "type": "tracking_consistent",
                    "detail": f"Observed position within {_round(pos_gap)} km of AIS-reported position.",
                    "source": "ais",
                }
            )
            return conclusion, "CLEAR", evidence

        # Tracking exists but diverges from the observation.
        gaps = []
        if pos_gap > POSITION_TOLERANCE_KM:
            gaps.append(f"AIS-reported position was {_round(pos_gap)} km from the observed position")
        if time_gap is not None and time_gap > TIME_TOLERANCE_MINUTES:
            gaps.append(f"AIS report time differed by {_round(time_gap)} minutes from the observation")
        conclusion = (
            f"Vessel tracked (AIS) information diverges from the satellite observation "
            f"near the spill ({_round(dist)} km): {'; '.join(gaps)}. May have been operating "
            "with inconsistent tracking. Requires investigation."
        )
        evidence.append(
            {
                "type": "tracking_discrepancy",
                "position_gap_km": _round(pos_gap),
                "time_gap_minutes": _round(time_gap) if time_gap is not None else None,
                "detail": "; ".join(gaps),
                "source": "ais",
            }
        )
        return conclusion, "REQUIRES_INVESTIGATION", evidence

    def _flag_confidence(self, obs, tracked_count, dist) -> float:
        base = float(obs.get("confidence") or 0.5)
        # Closer contacts carry a stronger investigative signal than distant ones.
        proximity_bump = 0.0
        if dist is not None and dist <= self.proximity_km:
            proximity_bump = 0.12 * (1 - dist / self.proximity_km)
        if tracked_count:
            return _round(min(base + proximity_bump + 0.05, 0.99))
        # No tracking correspondence at all -> stronger investigative signal,
        # strongest for contacts still within the close-proximity band.
        dark_radius_bump = 0.3 if (dist is None or dist <= self.proximity_km) else 0.12
        return _round(min(base + proximity_bump + dark_radius_bump, 0.99))


# ---------------------------------------------------------------------------
# Public / persistence helpers (used by routers and report providers)
# ---------------------------------------------------------------------------
def analyze_spill(db: Session, spill_id: int, proximity_km: float = DEFAULT_PROXIMITY_KM) -> dict:
    """Run Dark Vessel Intelligence for a spill, persist flagged cases, return result."""
    spill = db.get(OilSpill, spill_id)
    if spill is None:
        raise HTTPException(status_code=404, detail=f"Spill {spill_id} not found")

    analyzer = DarkVesselAnalyzer(spill, proximity_km)
    result = analyzer.evaluate()

    # Persist any newly flagged cases.
    _store_flagged(db, spill_id, result.get("findings", []))

    return result


def _store_flagged(db: Session, spill_id: int, findings: list[dict]) -> None:
    """Persist a fresh snapshot of flagged cases for a spill.

    Existing cases for the spill are replaced so the stored signal stays in sync
    with the latest analysis (rather than accumulating stale entries).
    """
    db.query(FlaggedVessel).filter(FlaggedVessel.spill_id == spill_id).delete()
    for f in findings:
        if f.get("flag_status") == "CLEAR":
            continue
        observed = f.get("observed", {})
        case = FlaggedVessel(
            spill_id=spill_id,
            vessel_id=f.get("vessel_id") or "UNKNOWN",
            vessel_name=f.get("vessel_name"),
            mmsi=f.get("mmsi"),
            observed_latitude=observed.get("latitude"),
            observed_longitude=observed.get("longitude"),
            observed_at=_parse_ts(observed.get("time")) or datetime.utcnow(),
            distance_from_spill_km=f.get("distance_from_spill_km"),
            tracking_status=f.get("tracking_status"),
            flag_status=f.get("flag_status"),
            confidence=f.get("confidence"),
            evidence=json.dumps(f.get("evidence", [])),
        )
        db.add(case)
    db.commit()


def get_flagged_cases(db: Session, spill_id: int) -> list[dict]:
    """Return persisted flagged-vessel cases for a spill."""
    rows = db.query(FlaggedVessel).filter(FlaggedVessel.spill_id == spill_id).all()
    return [_case_to_dict(r) for r in rows]


def _case_to_dict(case: FlaggedVessel) -> dict:
    evidence = []
    if case.evidence:
        try:
            evidence = json.loads(case.evidence)
        except (json.JSONDecodeError, TypeError):
            evidence = []
    return {
        "id": case.id,
        "spill_id": case.spill_id,
        "vessel_id": case.vessel_id,
        "vessel_name": case.vessel_name,
        "mmsi": case.mmsi,
        "observed": {
            "latitude": case.observed_latitude,
            "longitude": case.observed_longitude,
            "time": case.observed_at.isoformat() if case.observed_at else None,
        },
        "distance_from_spill_km": case.distance_from_spill_km,
        "tracking_status": case.tracking_status,
        "flag_status": case.flag_status,
        "confidence": case.confidence,
        "evidence": evidence,
        "created_at": case.created_at.isoformat() if case.created_at else None,
    }


def list_recent_flagged(db: Session, limit: int = 50) -> list[dict]:
    """Return the most recently flagged vessels across spills (area reports)."""
    rows = (
        db.query(FlaggedVessel)
        .order_by(FlaggedVessel.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_case_to_dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Entry points used by the report providers
# ---------------------------------------------------------------------------
def nearby_vessels_for_report(spill_id: int, context: dict | None = None) -> dict:
    """Vessel intelligence for a single spill report.

    Runs the analysis for the spill and returns the structured result. If for any
    reason analysis cannot run (e.g. no observation datasets loaded), returns an
    explicit not_available rather than fabricated data. Uses and persists flagged
    cases only when a database session is available via context.
    """
    db = (context or {}).get("db")
    if db is not None:
        try:
            return analyze_spill(db, spill_id)
        except HTTPException:
            return _not_available("Spill not found; vessel intelligence unavailable")
    return _not_available("Vessel intelligence requires a database session")


def vessel_intelligence_summary_for_report(spills_ids: list[int], context: dict | None = None) -> dict:
    """Aggregated vessel-intelligence summary across a set of spills for area reports."""
    db = (context or {}).get("db")
    if db is None:
        return _not_available("Vessel intelligence requires a database session")

    flagged = []
    for sid in spills_ids:
        try:
            res = analyze_spill(db, sid)
        except HTTPException:
            continue
        flagged.extend(f.get("vessel_id") for f in res.get("findings", []) if f.get("flag_status") != "CLEAR")

    unique = sorted({v for v in flagged if v})
    return {
        "status": "available",
        "flagged_vessel_count": len(unique),
        "potential_associations_total": len(flagged),
        "flagged_vessel_ids": unique,
        "note": "Counts reflect vessels flagged as requiring investigation based on observed-vs-tracking discrepancies; they indicate potential association, not responsibility.",
    }


def _not_available(reason: str) -> dict:
    return {
        "status": "not_available",
        "reason": reason,
        "nearby_vessels": [],
        "count": 0,
    }


def dataset_status_public() -> dict:
    """Public vessel data-source status, mirroring the GIS dataset_status shape."""
    ds = loader.load_all()
    return {
        key: {
            "loaded": d.loaded,
            "is_demo": d.is_demo,
            "feature_count": len(d.features),
        }
        for key, d in ds.items()
    }
