from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from backend.app.database import Base


class CauseAssessment(Base):
    """Persisted oil-spill cause analysis for a single spill.

    Stores the evaluated cause category together with the confidence,
    supporting factors, uncertainty, and the evidence used. Cause analysis is
    investigative and probabilistic - a category is a *possible* cause inferred
    from available evidence, never asserted as confirmed fact. Where evidence is
    insufficient the category is recorded as "Unknown/Insufficient Evidence".
    """

    __tablename__ = "cause_assessments"

    id = Column(Integer, primary_key=True, index=True)
    spill_id = Column(Integer, nullable=False, unique=True, index=True)

    possible_cause = Column(String, nullable=False)  # category label
    category = Column(String, nullable=False)        # machine key (e.g. "vessel_related")
    confidence = Column(Float, nullable=True)        # 0..1 strength of evidence
    confidence_level = Column(String, nullable=True) # e.g. "high" | "medium" | "low"

    # Full assessment payload (factors, uncertainty, evidence) as JSON text
    data = Column(Text, nullable=False)

    generated_at = Column(DateTime, default=datetime.utcnow)
