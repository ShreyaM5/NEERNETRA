from typing import Any, Optional

from pydantic import BaseModel


class SpillReference(BaseModel):
    spill_id: int
    name: Optional[str] = None
    centroid: dict[str, float]
    area_km2: Optional[float] = None
    area_source: str = "detection"


class BufferZone(BaseModel):
    radius_km: float
    source: str = "model"


class CoastFinding(BaseModel):
    id: str
    name: str
    country: Optional[str] = None
    coast_type: Optional[str] = None
    distance_km: float
    latitude: float
    longitude: float
    source: str = "gis"


class FisheriesZoneFinding(BaseModel):
    id: str
    name: str
    zone_type: Optional[str] = None
    primary_catch: list[str] = []
    estimated_annual_value_usd: Optional[float] = None
    distance_km: Optional[float] = None
    affected_by_buffer_km: Optional[float] = None
    intersects_spill: bool = False
    potential_impact: str = "none"
    source: str = "estimated"


class MarineAreaFinding(BaseModel):
    id: str
    name: str
    management_level: Optional[str] = None
    ecosystem: Optional[str] = None
    distance_km: Optional[float] = None
    intersects_spill: bool = False
    source: str = "gis"


class DatasetStatus(BaseModel):
    key: str
    loaded: bool
    is_demo: bool
    feature_count: int


class ImpactAssessmentData(BaseModel):
    spill: SpillReference
    buffers_km: list[BufferZone]
    coasts: dict[str, Any]
    fisheries: dict[str, Any]
    marine_areas: dict[str, Any]
    dataset_status: list[DatasetStatus]
    methodology_notes: list[str]
