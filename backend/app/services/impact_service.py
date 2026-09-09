"""Environmental & Fisheries Impact Analysis service.

Computes structured, geospatially-derived impact information for an oil spill:
distance to coasts, interaction with fisheries zones and marine protected areas,
and buffer-radius envelopes. All geometry math happens server-side (Shapely).

Data provenance principle: every finding carries a `source` field so consumers
can clearly distinguish:
  - "gis"        -> direct spatial relationship computed from GIS datasets
  - "detection"  -> value derived from the satellite detection record itself
  - "model"      -> model/estimation-derived value (e.g. buffer envelopes)
  - "estimated"  -> estimated economic/sensitivity figures from reference data

Missing datasets are handled gracefully: they are reported in `dataset_status`
and the affected section is returned empty rather than erroring.
"""
import json
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.core import geo
from backend.app.core.gis.loader import load_all
from backend.app.models.impact import ImpactAssessment
from backend.app.models.spill import OilSpill

DEFAULT_BUFFER_KM = [5, 10, 25, 50]


def _round(value, ndigits=2):
    return round(value, ndigits) if value is not None else None


class ImpactAnalyzer:
    def __init__(self, spill: OilSpill):
        self.spill = spill
        geometry_json = self._parse_geometry(spill.geometry)
        self.geometry = geo.geojson_to_geometry(geometry_json) if geometry_json else None
        self.centroid = geo.geometry_centroid_latlng(self.geometry) if self.geometry else (spill.latitude, spill.longitude)
        self.datasets = load_all()

    @staticmethod
    def _parse_geometry(value):
        """Geometry is stored as GeoJSON text; parse to a dict or None."""
        if not value:
            return None
        if isinstance(value, dict):
            return value
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return None

    # ------------------------------------------------------------------ #
    # Spill reference
    # ------------------------------------------------------------------ #
    def spill_reference(self) -> dict:
        computed_area = geo.geometry_area_km2(self.geometry) if self.geometry else None
        source = "detection" if self.spill.area_km2 is not None else ("model" if computed_area else "unavailable")
        area = self.spill.area_km2 if self.spill.area_km2 is not None else computed_area
        return {
            "spill_id": self.spill.id,
            "name": self.spill.name,
            "centroid": {"latitude": self.centroid[0], "longitude": self.centroid[1]},
            "area_km2": _round(area),
            "area_source": source,
        }

    def dataset_status(self) -> list[dict]:
        return [
            {
                "key": key,
                "loaded": ds.loaded,
                "is_demo": ds.is_demo,
                "feature_count": len(ds.features),
            }
            for key, ds in self.datasets.items()
        ]

    # ------------------------------------------------------------------ #
    # Coasts (distance to nearest coastal reference points)
    # ------------------------------------------------------------------ #
    def coasts(self) -> dict:
        ds = self.datasets["coastal_regions"]
        if not ds.loaded or not ds.features:
            return {
                "source": "gsi_unavailable",
                "count": 0,
                "nearest": None,
                "findings": [],
            }

        findings = []
        for feature in ds.features:
            point = feature.geometry
            dist = geo.haversine_km(self.centroid[0], self.centroid[1], point.y, point.x)
            findings.append(
                {
                    "id": feature.id,
                    "name": feature.name,
                    "country": feature.properties.get("country"),
                    "coast_type": feature.properties.get("coast_type"),
                    "distance_km": _round(dist),
                    "latitude": _round(point.y),
                    "longitude": _round(point.x),
                    "source": "gis",
                }
            )

        findings.sort(key=lambda f: f["distance_km"])
        return {
            "source": "gis",
            "count": len(findings),
            "nearest": findings[0] if findings else None,
            "findings": findings,
        }

    # ------------------------------------------------------------------ #
    # Fisheries zones
    # ------------------------------------------------------------------ #
    def fisheries(self) -> dict:
        ds = self.datasets["fisheries_zones"]
        if not ds.loaded or not ds.features:
            return {
                "source": "gis_unavailable",
                "count": 0,
                "affected_count": 0,
                "findings": [],
            }

        # Pre-compute spill buffer envelopes once, anchored at the spill centroid.
        buffers = {
            radius: geo.create_buffer_km(self.geometry, radius, self.centroid[0])
            if self.geometry
            else None
            for radius in DEFAULT_BUFFER_KM
        }

        findings = []
        for feature in ds.features:
            zone = feature.geometry
            dist = geo.distance_km(self.geometry, zone, self.centroid[0]) if self.geometry else None

            intersects = bool(self.geometry and self.geometry.intersects(zone))
            affected_buffer = None
            if not intersects and self.geometry:
                for radius in DEFAULT_BUFFER_KM:
                    envelope = buffers[radius]
                    if envelope and envelope.intersects(zone):
                        affected_buffer = float(radius)
                        break

            potential_impact = (
                "direct_intersection" if intersects else
                ("within_buffer" if affected_buffer is not None else "none")
            )

            findings.append(
                {
                    "id": feature.id,
                    "name": feature.name,
                    "zone_type": feature.properties.get("zone_type"),
                    "primary_catch": feature.properties.get("primary_catch", []),
                    "estimated_annual_value_usd": feature.properties.get("estimated_annual_value_usd"),
                    "distance_km": _round(dist),
                    "affected_by_buffer_km": affected_buffer,
                    "intersects_spill": intersects,
                    "potential_impact": potential_impact,
                    "source": "estimated",
                }
            )

        findings.sort(key=lambda f: (f["distance_km"] is not None, f["distance_km"] if f["distance_km"] is not None else float("inf")))
        affected = [f for f in findings if f["potential_impact"] != "none"]
        return {
            "source": "estimated",
            "count": len(findings),
            "affected_count": len(affected),
            "findings": findings,
        }

    # ------------------------------------------------------------------ #
    # Marine protected / ecologically important areas
    # ------------------------------------------------------------------ #
    def marine_areas(self) -> dict:
        ds = self.datasets["marine_areas"]
        if not ds.loaded or not ds.features:
            return {
                "source": "gis_unavailable",
                "count": 0,
                "affected_count": 0,
                "findings": [],
            }

        findings = []
        for feature in ds.features:
            area = feature.geometry
            dist = geo.distance_km(self.geometry, area, self.centroid[0]) if self.geometry else None
            intersects = bool(self.geometry and self.geometry.intersects(area))
            findings.append(
                {
                    "id": feature.id,
                    "name": feature.name,
                    "management_level": feature.properties.get("management_level"),
                    "ecosystem": feature.properties.get("ecosystem"),
                    "distance_km": _round(dist),
                    "intersects_spill": intersects,
                    "source": "gis",
                }
            )

        findings.sort(key=lambda f: (f["distance_km"] is not None, f["distance_km"] if f["distance_km"] is not None else float("inf")))
        affected = [f for f in findings if f["intersects_spill"]]
        return {
            "source": "gis",
            "count": len(findings),
            "affected_count": len(affected),
            "findings": findings,
        }

    # ------------------------------------------------------------------ #
    # Assemble full assessment
    # ------------------------------------------------------------------ #
    def assess(self) -> dict:
        methodology_notes = [
            "Spill area 'area_source' reflects the satellite-detected value when present, otherwise a model-derived estimate from the spill geometry.",
            "Buffer envelopes are model-derived (estimated) and do not imply confirmed contamination.",
            "Fisheries zone economic figures are reference/estimated values, not verified loss calculations.",
            "GIS reference datasets are representative/demo data for the MVP unless otherwise indicated in dataset_status.",
        ]
        if not self.geometry:
            methodology_notes.insert(
                0,
                "Spill geometry was unavailable; centroid-based distances used and buffer intersections skipped.",
            )

        return {
            "spill": self.spill_reference(),
            "buffers_km": [{"radius_km": r, "source": "model"} for r in DEFAULT_BUFFER_KM],
            "coasts": self.coasts(),
            "fisheries": self.fisheries(),
            "marine_areas": self.marine_areas(),
            "dataset_status": self.dataset_status(),
            "methodology_notes": methodology_notes,
        }


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------
def reference_layers() -> dict:
    """Return GIS reference layer geometries for the frontend map.

    Each layer contains its GeoJSON features plus metadata flags (loaded/demo)
    so the map client can render and label the overlay accurately.
    """
    datasets = load_all()
    payload = {}
    for key, ds in datasets.items():
        features = []
        for feature in ds.features:
            features.append(
                {
                    "id": feature.id,
                    "name": feature.name,
                    "properties": feature.properties,
                    "geometry": geo.geometry_to_geojson(feature.geometry),
                }
            )
        payload[key] = {
            "loaded": ds.loaded,
            "is_demo": ds.is_demo,
            "count": len(features),
            "features": features,
        }
    payload["meta"] = {
        "note": "GIS reference layers (fisheries zones, coastal regions, marine areas). Demo data unless noted.",
    }
    return payload


def compute_and_store(db: Session, spill_id: int) -> dict:
    spill = db.get(OilSpill, spill_id)
    if spill is None:
        raise HTTPException(status_code=404, detail=f"Spill {spill_id} not found")

    analyzer = ImpactAnalyzer(spill)
    assessment = analyzer.assess()

    all_loaded = all(ds["loaded"] for ds in assessment["dataset_status"])
    stored = db.query(ImpactAssessment).filter(ImpactAssessment.spill_id == spill_id).first()
    if stored is None:
        stored = ImpactAssessment(spill_id=spill_id)
        db.add(stored)
    stored.data = json.dumps(assessment)
    stored.data_complete = 1 if all_loaded else 0
    stored.generated_at = datetime.utcnow()
    db.commit()
    db.refresh(stored)
    return assessment


def get_assessment(db: Session, spill_id: int) -> dict:
    """Return the persisted assessment, computing it if absent."""
    stored = db.query(ImpactAssessment).filter(ImpactAssessment.spill_id == spill_id).first()
    if stored is not None:
        return json.loads(stored.data)
    return compute_and_store(db, spill_id)
