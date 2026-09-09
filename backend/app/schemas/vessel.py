from typing import Any, Optional

from pydantic import BaseModel, Field


class VesselObserved(BaseModel):
    latitude: float
    longitude: float
    time: Optional[str] = None


class VesselFinding(BaseModel):
    """One investigated satellite observation near a spill."""

    vessel_id: Optional[str] = None
    vessel_name: Optional[str] = None
    mmsi: Optional[str] = None
    observed: VesselObserved
    distance_from_spill_km: Optional[float] = None
    tracking_status: str
    flag_status: str
    confidence: Optional[float] = None
    conclusion: str
    evidence: list[Any] = []


class FlaggedCase(BaseModel):
    """A persisted flagged-vessel case."""

    id: int
    spill_id: int
    vessel_id: Optional[str] = None
    vessel_name: Optional[str] = None
    mmsi: Optional[str] = None
    observed: VesselObserved
    distance_from_spill_km: Optional[float] = None
    tracking_status: str
    flag_status: str
    confidence: Optional[float] = None
    evidence: list[Any] = []
    created_at: Optional[str] = None


class DatasetStatus(BaseModel):
    key: str
    loaded: bool
    is_demo: bool
    feature_count: int


class VesselIntelligenceResponse(BaseModel):
    status: str
    spill_id: int
    count: int
    flagged_count: int
    potential_association_count: int
    findings: list[VesselFinding]
    dataset_status: list[DatasetStatus]
    methodology_notes: list[str]


class FlaggedVesselListResponse(BaseModel):
    cases: list[FlaggedCase]
    count: int


class ProximityParam(BaseModel):
    proximity_km: float = Field(default=50.0, ge=1.0, le=500.0, description="Spill-proximity radius (km) within which observations are evaluated")
