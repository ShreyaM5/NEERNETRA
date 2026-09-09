from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class SpillSummary(BaseModel):
    """Lightweight spill representation for map markers/list views."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: Optional[str] = None
    detection_time: str
    latitude: float
    longitude: float
    area_km2: Optional[float] = None
    severity: Optional[str] = None
    confidence: Optional[float] = None


class SpillDetail(SpillSummary):
    """Full spill representation including geometry and environmental data."""

    geometry: Optional[Any] = None
    satellite_source: Optional[str] = None
    environment: Optional[Any] = None
    impact: Optional[Any] = None


class SpillListResponse(BaseModel):
    spills: list[SpillSummary]
    count: int
