from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from backend.app.database import Base


class FlaggedVessel(Base):
    """A persisted Dark Vessel Intelligence case.

    Represents a vessel whose satellite-observed behaviour warrants further
    investigation (e.g. observed near an oil spill without corresponding
    tracking information). Terminology is intentionally investigative: the case
    only flags a *potential association* between a vessel and a spill, it never
    asserts responsibility.
    """

    __tablename__ = "flagged_vessels"

    id = Column(Integer, primary_key=True, index=True)
    spill_id = Column(Integer, nullable=False, index=True)

    # Vessel identifier if available (IMO / MMSI / name).
    vessel_id = Column(String, nullable=True)
    vessel_name = Column(String, nullable=True)
    mmsi = Column(String, nullable=True)

    # Observed (satellite) location and timestamp.
    observed_latitude = Column(Float, nullable=False)
    observed_longitude = Column(Float, nullable=False)
    observed_at = Column(DateTime, nullable=False)

    # Spatial proximity to the associated spill.
    distance_from_spill_km = Column(Float, nullable=False)

    # Relative to the tracked (AIS) picture.
    tracking_status = Column(String, nullable=False)  # e.g. "tracked" | "no_ais"

    # Investigative flag / confidence.
    flag_status = Column(String, nullable=False)  # e.g. "FLAGGED" | "REQUIRES_INVESTIGATION"
    confidence = Column(Float, nullable=True)

    # Supporting evidence (JSON text).
    evidence = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
