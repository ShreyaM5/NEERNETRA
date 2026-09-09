from typing import Any, Optional

from pydantic import BaseModel


class CauseAnalysisData(BaseModel):
    """A possible-cause assessment for a single spill."""

    status: str
    spill_id: int
    possible_cause: str
    possible_cause_key: str
    confidence: Optional[float] = None
    confidence_level: Optional[str] = None
    supporting_factors: list[Any] = []
    uncertainty: list[Any] = []
    evidence_used: list[Any] = []
    candidate_scores: dict[str, float] = {}
    category_lookup: dict[str, str] = {}
    note: Optional[str] = None


class CauseDistribution(BaseModel):
    """Aggregated cause distribution across a set of spills."""

    status: str
    total: int
    analysed: int
    distribution: dict[str, int] = {}
    distribution_by_key: dict[str, int] = {}
    entries: list[Any] = []
    note: Optional[str] = None


class CauseListResponse(BaseModel):
    assessments: list[CauseAnalysisData]
    count: int
