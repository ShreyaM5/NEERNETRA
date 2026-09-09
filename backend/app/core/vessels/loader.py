"""Loaders for vessel-tracking reference datasets.

Vessel intelligence is built from one or more independent datasets. Each dataset
represents a distinct source of vessel information (e.g. satellite-observed
positions, AIS tracking reports). Keeping them as separate loader-registered
datasets makes the Dark Vessel Intelligence module modular: additional vessel
datasets can be added later simply by registering a file and (optionally) adding
a normalisation adapter - no change to the analysis engine itself is required.

Datasets are stored as GeoJSON FeatureCollections under
``backend/app/data/vessels/``. Each feature represents a vessel observation with
source-specific properties. Missing datasets are handled gracefully: a missing
file yields an empty dataset with ``loaded=False`` rather than an error.
"""
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shapely.geometry import shape

VESSELS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "vessels"

# Registered vessel datasets. Each maps a logical key used by the analysis
# engine to the on-disk GeoJSON filename. To integrate an additional vessel
# dataset, add it here and provide an appropriate feature normaliser in
# vessel_service so the engine can consume it uniformly.
DATASETS = {
    "satellite_observations": "satellite_observations.geojson",
    "ais_tracking": "ais_tracking.geojson",
}

# Datasets shipped as representative/demo data rather than authoritative feeds.
DEMO_DATASETS = {
    "satellite_observations",
    "ais_tracking",
}


@dataclass
class VesselFeature:
    """A single parsed vessel record from a vessel dataset.

    The loader stores the uninterpreted properties along with the raw shapely
    geometry; interpretation (normalisation) is left to the analysis engine so
    the loader stays agnostic of source schema.
    """

    id: str
    properties: dict[str, Any]
    geometry: Any  # shapely geometry (typically a Point)


@dataclass
class VesselDataset:
    key: str
    loaded: bool
    is_demo: bool
    features: list[VesselFeature]


def _blank(key: str) -> VesselDataset:
    return VesselDataset(key=key, loaded=False, is_demo=key in DEMO_DATASETS, features=[])


def load_dataset(key: str) -> VesselDataset:
    """Load a single vessel dataset into shapely features.

    Returns an empty VesselDataset with ``loaded=False`` if the file is
    missing, unreadable, or malformed, so callers never crash on absent data.
    """
    if key not in DATASETS:
        return _blank(key)

    path = VESSELS_DIR / DATASETS[key]
    if not path.exists():
        return _blank(key)

    try:
        with path.open("r", encoding="utf-8") as f:
            fc = json.load(f)
        features: list[VesselFeature] = []
        if fc.get("type") == "FeatureCollection":
            for i, feat in enumerate(fc.get("features", [])):
                props = feat.get("properties", {})
                geom = shape(feat.get("geometry"))
                features.append(
                    VesselFeature(
                        id=str(props.get("id", f"{key}-{i}")),
                        properties=props,
                        geometry=geom,
                    )
                )
        return VesselDataset(key=key, loaded=True, is_demo=key in DEMO_DATASETS, features=features)
    except (json.JSONDecodeError, KeyError, ValueError, TypeError):
        return _blank(key)


def load_all() -> dict[str, VesselDataset]:
    """Load every registered vessel dataset, keyed by dataset name."""
    return {key: load_dataset(key) for key in DATASETS}
