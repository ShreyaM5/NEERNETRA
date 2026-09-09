from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from backend.app.database import Base


class OilSpill(Base):
    __tablename__ = "oil_spills"

    id = Column(Integer, primary_key=True, index=True)
    detection_time = Column(DateTime, nullable=False, index=True)
    name = Column(String, nullable=True)

    # Centroid coordinates (WGS84)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Geometry as GeoJSON text (MultiPolygon / Polygon / Point)
    geometry = Column(Text, nullable=True)

    area_km2 = Column(Float, nullable=True)
    severity = Column(String, nullable=True)
    satellite_source = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)

    # Free-form environmental metadata (JSON text)
    environment = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
