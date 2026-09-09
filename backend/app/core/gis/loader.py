"""Loaders for lightweight GIS reference datasets.

Datasets are stored as GeoJSON FeatureCollections under `backend/app/data/gis/`.
Loaders return shapely geometries with their associated properties so that all
geospatial analysis stays server-side and independent of the frontend.

The MVP ships with representative/demo datasets. Missing datasets are handled
gracefully: `load_dataset` returns an empty collection and records availability
in `dataset_status` so consumers can distinguish real data from absence.
"""
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shapely.geometry import shape

GIS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "gis"

DATASETS = {
    "fisheries_zones": "fisheries_zones.geojson",
    "coastal_regions": "coastal_regions.geojson",
    "marine_areas": "marine_areas.geojson",
}

# Datasets that are reference/demo data rather than authoritative GIS sources.
DEMO_DATASETS = {
    "fisheries_zones",
    "coastal_regions",
    "marine_areas",
}


@dataclass
class GisFeature:
    id: str
    name: str
    properties: dict[str, Any]
    geometry: Any  # shapely geometry


@dataclass
class GisDataset:
    key: str
    loaded: bool
    is_demo: bool
    features: list[GisFeature]


def load_dataset(key: str) -> GisDataset:
    """Load a single GeoJSON dataset into shapely features.

    Returns an empty GisDataset with loaded=False if the file is missing,
    unreadable, or malformed, so callers never crash on absent data.
    """
    if key not in DATASETS:
        return GisDataset(key=key, loaded=False, is_demo=key in DEMO_DATASETS, features=[])

    path = GIS_DIR / DATASETS[key]
    if not path.exists():
        return GisDataset(key=key, loaded=False, is_demo=key in DEMO_DATASETS, features=[])

    try:
        with path.open("r", encoding="utf-8") as f:
            fc = json.load(f)
        features = []
        if fc.get("type") == "FeatureCollection":
            for feat in fc.get("features", []):
                props = feat.get("properties", {})
                geom = shape(feat.get("geometry"))
                features.append(
                    GisFeature(
                        id=str(props.get("id", f"{key}-{len(features)}")),
                        name=str(props.get("name", props.get("id", "Unnamed"))),
                        properties=props,
                        geometry=geom,
                    )
                )
        return GisDataset(key=key, loaded=True, is_demo=key in DEMO_DATASETS, features=features)
    except (json.JSONDecodeError, KeyError, ValueError, TypeError):
        return GisDataset(key=key, loaded=False, is_demo=key in DEMO_DATASETS, features=[])


def load_all() -> dict[str, GisDataset]:
    """Load every known dataset, returning a dict keyed by dataset name."""
    return {key: load_dataset(key) for key in DATASETS}
