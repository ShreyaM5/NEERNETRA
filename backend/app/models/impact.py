from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Text

from backend.app.database import Base


class ImpactAssessment(Base):
    """Persisted JSON impact assessment for a single oil spill."""

    __tablename__ = "impact_assessments"

    id = Column(Integer, primary_key=True, index=True)
    spill_id = Column(Integer, ForeignKey("oil_spills.id"), nullable=False, unique=True, index=True)
    # Full assessment payload as JSON text
    data = Column(Text, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    # Indicative of whether all GIS datasets were available at computation time
    data_complete = Column(Integer, default=0)
