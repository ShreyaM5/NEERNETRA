"""Seed the database with sample oil spill records for the Interactive Map MVP."""
import json
import math
from datetime import datetime, timedelta

from backend.app.database import Base, SessionLocal, engine
from backend.app.models.spill import OilSpill


def _polygon_geojson(center_lat: float, center_lng: float, radius_deg: float, points: int = 24) -> dict:
    """Generate a rough circular polygon (approximating a spill extent)."""
    coords = []
    for i in range(points):
        angle = 2 * math.pi * i / points
        lat = center_lat + radius_deg * math.cos(angle) * 1.4
        lng = center_lng + radius_deg * math.sin(angle)
        coords.append([round(lng, 6), round(lat, 6)])
    coords.append(coords[0])
    return {"type": "Polygon", "coordinates": [coords]}


def _ellipse_area_km2(radius_deg: float) -> float:
    """Rough area estimate of the polygon (km^2) for demo purposes."""
    return round((radius_deg * 111.0) ** 2 * math.pi, 2)


def sample_spills() -> list[dict]:
    now = datetime.utcnow()
    return [
        {
            "name": "Arabian Sea - Off Kandla Port (Gujarat)",
            "detection_time": now - timedelta(days=1, hours=3),
            "latitude": 22.55,
            "longitude": 69.35,
            "radius_deg": 0.04,
            "severity": "HIGH",
            "satellite_source": "Sentinel-1 SAR",
            "confidence": 0.91,
            "environment": {
                "wind_knots": 16,
                "wind_direction": "SW",
                "current_knots": 1.1,
                "sea_state": "Moderate",
                "water_temp_c": 26.1,
                "wave_height_m": 1.8,
            },
        },
        {
            "name": "Arabian Sea - Mumbai High Field",
            "detection_time": now - timedelta(days=3),
            "latitude": 19.1,
            "longitude": 72.05,
            "radius_deg": 0.035,
            "severity": "MEDIUM",
            "satellite_source": "Sentinel-1 SAR",
            "confidence": 0.82,
            "environment": {
                "wind_knots": 12,
                "wind_direction": "SW",
                "current_knots": 0.9,
                "sea_state": "Slight",
                "water_temp_c": 27.4,
                "wave_height_m": 1.0,
            },
        },
        {
            "name": "Lakshadweep Sea - Off Kochi",
            "detection_time": now - timedelta(days=5, hours=8),
            "latitude": 9.62,
            "longitude": 76.1,
            "radius_deg": 0.03,
            "severity": "LOW",
            "satellite_source": "Sentinel-1 SAR",
            "confidence": 0.74,
            "environment": {
                "wind_knots": 10,
                "wind_direction": "SW",
                "current_knots": 0.8,
                "sea_state": "Slight",
                "water_temp_c": 28.1,
                "wave_height_m": 0.9,
            },
        },
        {
            "name": "Gulf of Mannar - Near Tuticorin",
            "detection_time": now - timedelta(days=2),
            "latitude": 9.05,
            "longitude": 78.9,
            "radius_deg": 0.03,
            "severity": "MEDIUM",
            "satellite_source": "Sentinel-1 SAR",
            "confidence": 0.79,
            "environment": {
                "wind_knots": 11,
                "wind_direction": "SW",
                "current_knots": 0.6,
                "sea_state": "Calm",
                "water_temp_c": 28.6,
                "wave_height_m": 0.6,
            },
        },
        {
            "name": "Bay of Bengal - Off Visakhapatnam",
            "detection_time": now - timedelta(hours=9),
            "latitude": 17.2,
            "longitude": 83.45,
            "radius_deg": 0.05,
            "severity": "CRITICAL",
            "satellite_source": "Sentinel-1 SAR",
            "confidence": 0.88,
            "environment": {
                "wind_knots": 20,
                "wind_direction": "SW",
                "current_knots": 1.4,
                "sea_state": "Rough",
                "water_temp_c": 27.0,
                "wave_height_m": 2.3,
            },
        },
    ]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(OilSpill).count() > 0:
            print("Database already seeded; skipping.")
            return

        for s in sample_spills():
            polygon = _polygon_geojson(s["latitude"], s["longitude"], s["radius_deg"])
            spill = OilSpill(
                name=s["name"],
                detection_time=s["detection_time"],
                latitude=s["latitude"],
                longitude=s["longitude"],
                geometry=json.dumps(polygon),
                area_km2=_ellipse_area_km2(s["radius_deg"]),
                severity=s["severity"],
                satellite_source=s["satellite_source"],
                confidence=s["confidence"],
                environment=json.dumps(s["environment"]),
            )
            db.add(spill)
        db.commit()
        print(f"Seeded {len(sample_spills())} sample oil spills.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
