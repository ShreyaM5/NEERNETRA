"""Automated Report Generation service.

Builds two types of reports from real application data:

  * Individual Spill Report     — detailed analysis of a single detected spill
  * Area-wise Spill Analysis    — aggregate summary across many spills

Reports are independent of the frontend and are triggered through the API.
Each report produces a structured JSON payload plus a self-contained HTML
document. All figures are derived from the application database (oil spills and
their persisted impact assessments). Vessel-intelligence sections are sourced
through the Dark Vessel Intelligence module; cause-analysis is sourced through
an optional provider that returns an explicit "not_available" status until that
module is implemented — no fabricated values are ever injected.
"""
import html
import json
from collections import Counter, defaultdict
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core import geo
from backend.app.models.impact import ImpactAssessment
from backend.app.models.report import Report
from backend.app.models.spill import OilSpill
from backend.app.services import impact_service, map_service, report_providers


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def _fmt_date(value) -> str:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, str):
        return value
    return str(value)


def _fmt_km2(value) -> str:
    return f"{value:,.2f}" if value is not None and value >= 0 else "n/a"


def _fmt_pct(value) -> str:
    return f"{value * 100:.0f}%" if value is not None else "n/a"


def _coord(lat, lng) -> str:
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lng >= 0 else "W"
    return f"{abs(lat):.4f}°{ns}, {abs(lng):.4f}°{ew}"


# ---------------------------------------------------------------------------
# Individual Spill Report
# ---------------------------------------------------------------------------
def build_spill_report_payload(db: Session, spill_id: int) -> dict:
    spill = db.get(OilSpill, spill_id)
    if spill is None:
        raise HTTPException(status_code=404, detail=f"Spill {spill_id} not found")

    # Real impact assessment (persisted or computed on the fly).
    assessment = impact_service.get_assessment(db, spill_id)

    environment = {}
    if spill.environment:
        try:
            environment = json.loads(spill.environment)
        except (ValueError, TypeError):
            environment = {}

    context = {
        "spill_id": spill.id,
        "latitude": spill.latitude,
        "longitude": spill.longitude,
        "detection_time": spill.detection_time,
        "environment": environment,
        "assessment": assessment,
        "db": db,
    }

    # Vessel-intelligence (Dark Vessel Intelligence) and cause-analysis providers.
    # Vessel findings are passed into the cause context so cause analysis can
    # incorporate dark-vessel intelligence as an evidence signal.
    vessels = report_providers.vessel_intelligence(spill.id, context)
    context["vessels"] = vessels
    cause = report_providers.cause_analysis(spill.id, context)

    # Supporting / environmental data from the spill record.
    supporting_environment = {
        "wind_knots": environment.get("wind_knots"),
        "wind_direction": environment.get("wind_direction"),
        "current_knots": environment.get("current_knots"),
        "sea_state": environment.get("sea_state"),
        "water_temp_c": environment.get("water_temp_c"),
        "wave_height_m": environment.get("wave_height_m"),
    }

    payload = {
        "report_type": "spill",
        "report_id": None,  # assigned on persistence
        "title": f"Oil Spill Report — {spill.name or ('Spill #' + str(spill.id))}",
        "generated_at": datetime.utcnow().isoformat(),
        "report_sections": {
            "spill_id": spill.id,
            "location": _coord(spill.latitude, spill.longitude),
            "latitude": spill.latitude,
            "longitude": spill.longitude,
            "detection_date": _fmt_date(spill.detection_time),
            "estimated_affected_area_km2": spill.area_km2,
            "detection_confidence": spill.confidence,
            "severity": spill.severity,
            "satellite_source": spill.satellite_source,
        },
        "spill_map": {
            "centroid": {"latitude": spill.latitude, "longitude": spill.longitude},
            "geometry": map_service._geometry_to_json(spill.geometry),
            "reference_layers": impact_service.reference_layers(),
        },
        "environmental_impact": _environmental_impact(assessment),
        "fisheries_impact": _fisheries_impact(assessment),
        "vessel_intelligence": vessels,
        "cause_analysis": cause,
        "supporting_data": {
            "environment": supporting_environment,
            "dataset_status": assessment.get("dataset_status", []),
            "methodology_notes": assessment.get("methodology_notes", []),
        },
    }
    return payload


def _environmental_impact(assessment: dict) -> dict:
    coasts = assessment.get("coasts", {})
    marine = assessment.get("marine_areas", {})
    return {
        "nearest_coast": coasts.get("nearest"),
        "coast_count": coasts.get("count", 0),
        "coasts": coasts.get("findings", [])[:5],
        "marine_protected_areas_affected": marine.get("affected_count", 0),
        "marine_protected_areas": marine.get("findings", []),
        "buffer_radii_km": [b.get("radius_km") for b in assessment.get("buffers_km", [])],
    }


def _fisheries_impact(assessment: dict) -> dict:
    fisheries = assessment.get("fisheries", {})
    affected = [f for f in fisheries.get("findings", []) if f.get("potential_impact") != "none"]
    return {
        "fisheries_affected_count": fisheries.get("affected_count", 0),
        "fisheries_total_count": fisheries.get("count", 0),
        "affected_zones": affected,
        "source": fisheries.get("source", "n/a"),
    }


# ---------------------------------------------------------------------------
# Area-wise Spill Analysis Report
# ---------------------------------------------------------------------------
def _query_spills(db: Session, bbox: str | None, since: str | None):
    stmt = select(OilSpill).order_by(OilSpill.detection_time.asc())

    if since:
        try:
            since_dt = datetime.fromisoformat(since)
        except ValueError:
            raise HTTPException(status_code=400, detail="since must be an ISO 8601 date/time")
        stmt = stmt.where(OilSpill.detection_time >= since_dt)

    spills = db.execute(stmt).scalars().all()

    if bbox:
        parts = bbox.split(",")
        if len(parts) != 4:
            raise HTTPException(status_code=400, detail="bbox must be minLng,minLat,maxLng,maxLat")
        try:
            min_lng, min_lat, max_lng, max_lat = [float(p) for p in parts]
        except ValueError:
            raise HTTPException(status_code=400, detail="bbox values must be numbers")
        spills = [
            s for s in spills
            if min_lng <= s.longitude <= max_lng and min_lat <= s.latitude <= max_lat
        ]

    return spills


def build_area_report_payload(db: Session, bbox: str | None = None, since: str | None = None) -> dict:
    spills = _query_spills(db, bbox, since)
    if not spills:
        raise HTTPException(status_code=404, detail="No spills found in the requested area/time")

    total_area = sum((s.area_km2 or 0) for s in spills)

    # Impact aggregate over all spills using persisted assessments.
    impacted_fisheries = Counter()
    impacted_marine = 0
    for s in spills:
        try:
            assessment = impact_service.get_assessment(db, s.id)
        except HTTPException:
            assessment = {}
        for f in assessment.get("fisheries", {}).get("findings", []):
            if f.get("potential_impact") != "none":
                impacted_fisheries[f.get("name", "Unknown")] += 1
        impacted_marine += assessment.get("marine_areas", {}).get("affected_count", 0)

    # Spill distribution by severity and by region (crude: hemisphere band).
    severity_dist = Counter((s.severity or "UNKNOWN").upper() for s in spills)
    region_dist = Counter(_hemisphere_region(s.latitude, s.longitude) for s in spills)

    # Temporal trends by month.
    monthly = Counter(datetime(s.detection_time.year, s.detection_time.month, 1).isoformat() for s in spills)

    spill_ids = [s.id for s in spills]
    vessel_summary = report_providers.vessel_intelligence_summary(spill_ids, {"db": db})
    cause_distribution = report_providers.cause_distribution(spill_ids, {"db": db})

    payload = {
        "report_type": "area",
        "report_id": None,
        "title": "Area-wise Spill Analysis Report",
        "generated_at": datetime.utcnow().isoformat(),
        "area_scope": {
            "bbox": bbox,
            "since": since,
            "spill_count": len(spills),
        },
        "report_sections": {
            "number_of_detected_spills": len(spills),
            "total_affected_area_km2": round(total_area, 2),
            "severity_distribution": dict(severity_dist),
            "region_distribution": dict(region_dist),
            "temporal_trends": {
                "by_month": dict(sorted(monthly.items())),
                "earliest": _fmt_date(spills[0].detection_time),
                "latest": _fmt_date(spills[-1].detection_time),
            },
        },
        "environmental_impact_summary": {
            "marine_protected_areas_impacted_total": impacted_marine,
            "note": "Aggregated count of MPA intersections across spills in scope.",
        },
        "fisheries_impact_summary": {
            "affected_fishery_zone_counts": dict(impacted_fisheries),
            "total_distinct_affected_fisheries": len(impacted_fisheries),
            "note": "Count of spills that directly intersect (or fall within a buffer of) each fishery zone.",
        },
        "vessel_intelligence_summary": vessel_summary,
        "cause_distribution": cause_distribution,
        "spills_in_scope": [
            {
                "id": s.id,
                "name": s.name,
                "detection_date": _fmt_date(s.detection_time),
                "severity": s.severity,
                "area_km2": s.area_km2,
                "confidence": s.confidence,
            }
            for s in spills
        ],
    }
    return payload


def _hemisphere_region(lat: float, lng: float) -> str:
    lat_band = "N" if lat >= 0 else "S"
    lng_band = "E" if lng >= 0 else "W"
    return f"{lat_band}{lng_band} quadrant"


# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------
def _esc(value) -> str:
    return html.escape(str(value)) if value is not None else "n/a"


def render_spill_html(payload: dict) -> str:
    s = payload["report_sections"]
    env = payload["supporting_data"]["environment"]
    vessel = payload["vessel_intelligence"]
    cause = payload["cause_analysis"]
    env_impact = payload["environmental_impact"]
    fish_impact = payload["fisheries_impact"]

    nearest = env_impact.get("nearest_coast")
    marine_lines = "".join(
        f"<li>{_esc(m['name'])} ({_esc(m.get('ecosystem'))}) — {'INTERSECTS' if m.get('intersects_spill') else 'no intersection'}, "
        f"{m.get('distance_km')} km</li>"
        for m in env_impact.get("marine_protected_areas", [])
    ) or "<li>No marine protected area data.</li>"

    fish_lines = "".join(
        f"<li>{_esc(f['name'])} — impact: {_esc(f.get('potential_impact'))}"
        + (f" (within {f.get('affected_by_buffer_km')} km buffer)" if f.get("affected_by_buffer_km") else "")
        + f", {_esc(f.get('distance_km'))} km</li>"
        for f in fish_impact.get("affected_zones", [])
    ) or "<li>No fisheries zones affected.</li>"

    vessel_lines = _render_vessel_intelligence(vessel)
    cause_lines = _render_cause_analysis(cause)

    supporting = "".join(
        f"<li>{key.replace('_', ' ').title()}: {_esc(val)}</li>"
        for key, val in env.items() if val is not None
    ) or "<li>No environmental metadata recorded.</li>"

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{_esc(payload['title'])}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:900px;padding:0 1rem;color:#1e293b}}
h1{{color:#0f172a;border-bottom:2px solid #0369a1;padding-bottom:.4rem}}
h2{{color:#0c4a6e;margin-top:1.8rem;border-bottom:1px solid #e2e8f0;padding-bottom:.2rem}}
table{{border-collapse:collapse;width:100%;margin:.5rem 0}}
th,td{{border:1px solid #cbd5e1;padding:.45rem .6rem;text-align:left;font-size:.95rem}}
th{{background:#f1f5f9}}
.badge{{display:inline-block;padding:.15rem .6rem;border-radius:999px;color:#fff;font-weight:600;font-size:.8rem}}
.meta{{color:#475569;font-size:.9rem}}
.note{{background:#fef9c3;border-left:4px solid #eab308;padding:.6rem .9rem;margin:1rem 0;font-size:.9rem}}
.section{{margin-bottom:1.2rem}}
footer{{margin-top:3rem;color:#64748b;font-size:.8rem;border-top:1px solid #e2e8f0;padding-top:.6rem}}
</style></head><body>
<h1>{_esc(payload['title'])}</h1>
<p class="meta">Generated {_esc(payload['generated_at'])}</p>

<h2>1. Detection Summary</h2>
<table>
<tr><th>Field</th><th>Value</th></tr>
<tr><td>Spill ID</td><td>{_esc(s['spill_id'])}</td></tr>
<tr><td>Location</td><td>{_esc(s['location'])}</td></tr>
<tr><td>Detection date</td><td>{_esc(s['detection_date'])}</td></tr>
<tr><td>Estimated affected area</td><td>{_esc(_fmt_km2(s.get('estimated_affected_area_km2')))} km²</td></tr>
<tr><td>Detection confidence</td><td>{_esc(_fmt_pct(s.get('detection_confidence')))}</td></tr>
<tr><td>Severity</td><td>{_esc(s.get('severity'))} <span class="badge">{_esc(s.get('severity'))}</span></td></tr>
<tr><td>Satellite source</td><td>{_esc(s.get('satellite_source'))}</td></tr>
</table>

<h2>2. Spill Map</h2>
<p>Centroid: {_esc(s['location'])} (see payload for full geometry and reference overlay geometries).</p>

<h2>3. Environmental Impact</h2>
<p>Nearest coast: {_esc(nearest.get('name') if nearest else 'n/a')} — {_esc(nearest.get('distance_km') if nearest else 'n/a')} km</p>
<p>Marine protected areas affected: {_esc(env_impact.get('marine_protected_areas_affected'))}</p>
<ul>{marine_lines}</ul>

<h2>4. Fisheries Impact</h2>
<p>Affected zones: {_esc(fish_impact.get('fisheries_affected_count'))} of {_esc(fish_impact.get('fisheries_total_count'))}</p>
<ul>{fish_lines}</ul>

<h2>5. Nearby Vessel Information</h2>
{vessel_lines}

<h2>6. Possible Cause Analysis</h2>
{cause_lines}

<h2>7. Relevant Supporting Data</h2>
<h3>Environmental metadata</h3>
<ul>{supporting}</ul>
<h3>GIS dataset status</h3>
<table><tr><th>Dataset</th><th>Loaded</th><th>Demo</th></tr>
{''.join(f"<tr><td>{_esc(d['key'])}</td><td>{d['loaded']}</td><td>{d['is_demo']}</td></tr>" for d in payload['supporting_data']['dataset_status'])}
</table>

<footer>NEERNETRA — Automated Report Generation. Data sourced from the NEERNETRA database.</footer>
</body></html>"""


def render_area_html(payload: dict) -> str:
    sec = payload["report_sections"]
    scope = payload["area_scope"]
    vessel = payload["vessel_intelligence_summary"]
    cause = payload["cause_distribution"]

    sev_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{v}</td></tr>" for k, v in sec["severity_distribution"].items()
    )
    region_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{v}</td></tr>" for k, v in sec["region_distribution"].items()
    )
    trend_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{v}</td></tr>" for k, v in sec["temporal_trends"]["by_month"].items()
    ) or "<tr><td colspan=2>No monthly data.</td></tr>"

    fish_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{v}</td></tr>"
        for k, v in payload["fisheries_impact_summary"]["affected_fishery_zone_counts"].items()
    ) or "<tr><td colspan=2>No fisheries zones affected.</td></tr>"

    spill_rows = "".join(
        f"<tr><td>{_esc(x['id'])}</td><td>{_esc(x['name'])}</td><td>{_esc(x['detection_date'])}</td>"
        f"<td>{_esc(x['severity'])}</td><td>{_esc(_fmt_km2(x['area_km2']))}</td><td>{_esc(_fmt_pct(x['confidence']))}</td></tr>"
        for x in payload["spills_in_scope"]
    )

    vessel_lines = _render_vessel_intelligence(vessel, area=True)
    cause_lines = _render_cause_analysis(cause, area=True)

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{_esc(payload['title'])}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:1000px;padding:0 1rem;color:#1e293b}}
h1{{color:#0f172a;border-bottom:2px solid #0369a1;padding-bottom:.4rem}}
h2{{color:#0c4a6e;margin-top:1.8rem;border-bottom:1px solid #e2e8f0;padding-bottom:.2rem}}
table{{border-collapse:collapse;width:100%;margin:.5rem 0}}
th,td{{border:1px solid #cbd5e1;padding:.45rem .6rem;text-align:left;font-size:.95rem}}
th{{background:#f1f5f9}}
.meta{{color:#475569;font-size:.9rem}}
.note{{background:#fef9c3;border-left:4px solid #eab308;padding:.6rem .9rem;margin:1rem 0;font-size:.9rem}}
footer{{margin-top:3rem;color:#64748b;font-size:.8rem;border-top:1px solid #e2e8f0;padding-top:.6rem}}
</style></head><body>
<h1>{_esc(payload['title'])}</h1>
<p class="meta">Generated {_esc(payload['generated_at'])}</p>

<h2>1. Overview</h2>
<table>
<tr><th>Number of detected spills</th><td>{_esc(sec['number_of_detected_spills'])}</td></tr>
<tr><th>Total affected area</th><td>{_esc(_fmt_km2(sec['total_affected_area_km2']))} km²</td></tr>
<tr><th>Scope</th><td>bbox: {_esc(scope.get('bbox') or 'all')}, since: {_esc(scope.get('since') or 'beginning')}</td></tr>
</table>

<h2>2. Spill Distribution by Severity</h2>
<table><tr><th>Severity</th><th>Count</th></tr>{sev_rows or '<tr><td colspan=2>No data.</td></tr>'}</table>

<h2>3. Spill Distribution by Region</h2>
<table><tr><th>Region (quadrant)</th><th>Count</th></tr>{region_rows or '<tr><td colspan=2>No data.</td></tr>'}</table>

<h2>4. Temporal Trends</h2>
<table><tr><th>Month</th><th>Count</th></tr>{trend_rows}</table>
<p>Earliest detection: {_esc(sec['temporal_trends']['earliest'])} — Latest: {_esc(sec['temporal_trends']['latest'])}</p>

<h2>5. Environmental Impact Summary</h2>
<p>Marine protected areas impacted (total): {_esc(payload['environmental_impact_summary']['marine_protected_areas_impacted_total'])}</p>
<p class="note">{_esc(payload['environmental_impact_summary'].get('note'))}</p>

<h2>6. Fisheries Impact Summary</h2>
<table><tr><th>Fishery zone</th><th>Spills affecting it</th></tr>{fish_rows}</table>
<p class="note">{_esc(payload['fisheries_impact_summary'].get('note'))}</p>

<h2>7. Vessel Intelligence Summary</h2>
{vessel_lines}

<h2>8. Cause Distribution</h2>
{cause_lines}

<h2>9. Spills in Scope</h2>
<table>
<tr><th>ID</th><th>Name</th><th>Detection</th><th>Severity</th><th>Area (km²)</th><th>Confidence</th></tr>
{spill_rows}
</table>

<footer>NEERNETRA — Automated Report Generation. Data sourced from the NEERNETRA database.</footer>
</body></html>"""


def _render_vessel_intelligence(vessel: dict, area: bool = False) -> str:
    """Render the Dark Vessel Intelligence section of a report.

    Handles both formats:
      * spill reports  -> a per-observation findings list (flag_status etc.)
      * area reports   -> an aggregated summary (counts + flagged ids)

    If the provider returned not_available, an explicit note is shown. Findings
    are rendered with cautious, investigative wording (flagged vessels,
    potential association, requires investigation).
    """
    if not vessel or vessel.get("status") == "not_available":
        reason = vessel.get("reason") if vessel else None
        return (
            f'<p class="note">Vessel intelligence not available: {_esc(reason or "Dark Vessel Intelligence module unavailable")}</p>'
        )

    if area:
        count = vessel.get("flagged_vessel_count", 0)
        total = vessel.get("potential_associations_total", 0)
        ids = vessel.get("flagged_vessel_ids", [])
        rows = "".join(
            f"<tr><td>{_esc(v_id)}</td></tr>" for v_id in ids
        ) or "<tr><td colspan=1>None.</td></tr>"
        note = _esc(vessel.get("note") or "")
        return (
            f"<p><strong>Flagged vessels (potential association):</strong> {_esc(count)}</p>"
            f"<p>Total potential associations across spills: {_esc(total)}</p>"
            f"<table><tr><th>Flagged vessel id</th></tr>{rows}</table>"
            + (f'<p class="note">{note}</p>' if note else "")
        )

    findings = vessel.get("findings", [])
    if not findings:
        return "<p>No vessels observed within proximity of this spill.</p>"

    flagged = [f for f in findings if f.get("flag_status") != "CLEAR"]
    rows = "".join(
        _vessel_finding_row(f) for f in findings
    ) or "<tr><td colspan=8>No findings.</td></tr>"

    return (
        f"<p>Vessels observed within proximity: {_esc(len(findings))}. "
        f"<strong>Flagged for investigation: {_esc(len(flagged))}</strong>. "
        "Flagging indicates a potential association with the spill and does not assert responsibility.</p>"
        "<table>"
        "<tr><th>Vessel</th><th>Observed location</th><th>Time</th><th>Dist. (km)</th>"
        "<th>Tracking status</th><th>Flag status</th><th>Conf.</th><th>Conclusion</th></tr>"
        f"{rows}"
        "</table>"
    )


def _vessel_finding_row(f: dict) -> str:
    observed = f.get("observed", {})
    vessel_label = f.get("vessel_name") or f.get("vessel_id") or "Unknown"
    lat = observed.get("latitude")
    lng = observed.get("longitude")
    loc = _coord(lat, lng) if lat is not None and lng is not None else "n/a"
    flag = f.get("flag_status", "CLEAR")
    return (
        f"<tr>"
        f"<td>{_esc(vessel_label)}</td>"
        f"<td>{_esc(loc)}</td>"
        f"<td>{_esc(observed.get('time') or 'n/a')}</td>"
        f"<td>{_esc(f.get('distance_from_spill_km'))}</td>"
        f"<td>{_esc(f.get('tracking_status'))}</td>"
        f"<td>{_esc(flag)}</td>"
        f"<td>{_esc(_fmt_pct(f.get('confidence')))}</td>"
        f"<td>{_esc(f.get('conclusion') or '')}</td>"
        f"</tr>"
    )


def _render_cause_analysis(cause: dict, area: bool = False) -> str:
    """Render the Oil Spill Cause Analysis section of a report.

    Spill reports render the evaluated possible cause (category, confidence,
    supporting factors, uncertainty, evidence used); area reports render the
    aggregated cause distribution. Findings are presented as *possible* causes,
    never confirmed determinations.
    """
    if not cause or cause.get("status") == "not_available":
        reason = cause.get("reason") if cause else None
        return (
            f'<p class="note">Cause analysis not available: {_esc(reason or "Cause Analysis module unavailable")}</p>'
        )

    if area:
        dist = cause.get("distribution", {})
        rows = "".join(
            f"<tr><td>{_esc(k)}</td><td>{v}</td></tr>" for k, v in dist.items()
        ) or "<tr><td colspan=2>No cause assessments available.</td></tr>"
        return (
            f"<p>Analysed {_esc(cause.get('analysed'))} of {_esc(cause.get('total'))} spills.</p>"
            "<table><tr><th>Possible cause</th><th>Count</th></tr>"
            f"{rows}</table>"
            + (f'<p class="note">{_esc(cause.get("note") or "")}</p>' if cause.get("note") else "")
        )

    category = cause.get("possible_cause")
    if not category:
        return "<p>Cause analysis produced no determination.</p>"

    factors = "".join(f"<li>{_esc(x)}</li>" for x in cause.get("supporting_factors", [])) or "<li>None.</li>"
    uncertainty = "".join(f"<li>{_esc(x)}</li>" for x in cause.get("uncertainty", [])) or "<li>No additional uncertainty noted.</li>"
    evidence = "".join(f"<li>{_esc(x)}</li>" for x in cause.get("evidence_used", [])) or "<li>No evidence recorded.</li>"

    return f"""
    <p><strong>Possible cause:</strong> {_esc(category)}</p>
    <p>Confidence (strength of evidence): {_esc(_fmt_pct(cause.get('confidence')))} <span class="badge">{_esc(cause.get('confidence_level'))}</span></p>
    <h3>Supporting factors</h3><ul>{factors}</ul>
    <h3>Uncertainty</h3><ul>{uncertainty}</ul>
    <h3>Evidence used</h3><ul>{evidence}</ul>
    <p class="note">{_esc(cause.get('note') or 'Possible cause inferred from available evidence; not a confirmed determination.')}</p>
    """


# ---------------------------------------------------------------------------
# Persistence + public API used by routes
# ---------------------------------------------------------------------------
def _to_summary(report: Report) -> dict:
    return {
        "id": report.id,
        "report_type": report.report_type,
        "title": report.title,
        "spill_id": report.spill_id,
        "status": report.status,
        "created_at": _fmt_date(report.created_at),
    }


def _to_detail(report: Report) -> dict:
    detail = _to_summary(report)
    detail["payload"] = json.loads(report.payload) if report.payload else None
    detail["html"] = report.html
    detail["error_detail"] = report.error_detail
    detail["area_params"] = json.loads(report.area_params) if report.area_params else None
    return detail


def generate_spill_report(db: Session, spill_id: int) -> Report:
    payload = build_spill_report_payload(db, spill_id)
    return _store(db, "spill", payload, spill_id=spill_id, html=render_spill_html(payload))


def generate_area_report(db: Session, bbox: str | None, since: str | None) -> Report:
    payload = build_area_report_payload(db, bbox, since)
    area_params = {"bbox": bbox, "since": since}
    return _store(db, "area", payload, area_params=area_params, html=render_area_html(payload))


def _store(db: Session, report_type: str, payload: dict, spill_id=None, area_params=None, html=None) -> Report:
    try:
        report = Report(
            report_type=report_type,
            title=payload.get("title"),
            spill_id=spill_id,
            area_params=json.dumps(area_params) if area_params else None,
            status="GENERATED",
            payload=json.dumps(payload, default=str),
            html=html,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        # Assign the real report id back into the payload and persist it.
        payload["report_id"] = report.id
        report.payload = json.dumps(payload, default=str)
        db.commit()
        db.refresh(report)
        return report
    except Exception as exc:  # pragma: no cover - defensive persistence guard
        db.rollback()
        report = Report(
            report_type=report_type,
            title=payload.get("title"),
            spill_id=spill_id,
            area_params=json.dumps(area_params) if area_params else None,
            status="ERROR",
            error_detail=str(exc),
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report


def list_reports(db: Session) -> list[dict]:
    stmt = select(Report).order_by(Report.created_at.desc())
    return [_to_summary(r) for r in db.execute(stmt).scalars().all()]


def get_report(db: Session, report_id: int) -> dict:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail=f"Report {report_id} not found")
    return _to_detail(report)
