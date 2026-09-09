"""Shared geospatial utilities for NEERNETRA backend services.

All geospatial calculations are kept server-side and independent of the
frontend. Coordinates are handled in WGS84 (lon/lat degrees). Because shapely
operates in 2D euclidean space, distance- and area-dependent operations that
need metric units are performed in a local equirectangular projection anchored
at the feature centroid to keep MVP implementations simple and portable.
"""
import math
from typing import Any

from shapely.geometry import Point, shape
from shapely.ops import transform

EARTH_RADIUS_KM = 6371.0088


# ---------------------------------------------------------------------------
# Point / distance helpers
# ---------------------------------------------------------------------------
def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres between two WGS84 points."""
    rlat1, rlon1, rlat2, rlon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlat = rlat2 - rlat1
    dlon = rlon2 - rlon1
    a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def point_km(lat: float, lon: float) -> Point:
    return Point(lon, lat)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def geojson_to_geometry(geojson: Any):
    """Convert a GeoJSON geometry dict to a shapely geometry (or None)."""
    if not geojson:
        return None
    try:
        return shape(geojson)
    except (ValueError, TypeError, KeyError):
        return None


def geometry_to_geojson(geometry: Any) -> Any:
    """Convert a shapely geometry back to a GeoJSON-compatible dict."""
    if geometry is None:
        return None
    return geometry.__geo_interface__


def geometry_centroid_latlng(geometry: Any) -> tuple[float, float] | None:
    """Return (lat, lng) centroid of a shapely geometry, or None."""
    if geometry is None:
        return None
    try:
        centroid = geometry.centroid
        return (centroid.y, centroid.x)
    except Exception:
        return None


def geometry_area_km2(geometry: Any) -> float | None:
    """Approximate area of a shapely geometry in km^2."""
    if geometry is None or geometry.is_empty:
        return None
    anchor = geometry.centroid
    approx = transform(_scale_to_metric(anchor.y), geometry)
    # Transform produces metres; convert to km^2.
    return approx.area / 1_000_000.0


def _scale_to_metric(center_lat: float):
    """Return a transformer from degrees to local metres about a latitude."""
    lat_rad = math.radians(center_lat)
    m_per_deg_lat = 111_320.0
    m_per_deg_lon = 111_320.0 * math.cos(lat_rad)

    def transformer(x, y):
        return (x * m_per_deg_lon, y * m_per_deg_lat)

    return transformer


def create_buffer_km(geometry: Any, radius_km: float, anchor_lat: float | None = None) -> Any:
    """Buffer a geometry by `radius_km` in local metric space."""
    if geometry is None or geometry.is_empty:
        return None
    if anchor_lat is None:
        c = geometry_centroid_latlng(geometry)
        anchor_lat = c[0] if c else 0.0

    to_metric = _scale_to_metric(anchor_lat)
    from_metric = _inverse_scale(anchor_lat)

    metric = transform(to_metric, geometry)
    buffered = metric.buffer(radius_km * 1000.0)
    return transform(from_metric, buffered)


def _inverse_scale(center_lat: float):
    lat_rad = math.radians(center_lat)
    m_per_deg_lat = 111_320.0
    m_per_deg_lon = 111_320.0 * math.cos(lat_rad)

    def transformer(x, y):
        return (x / m_per_deg_lon, y / m_per_deg_lat)

    return transformer


def distance_km(geometry_a: Any, geometry_b: Any, anchor_lat: float | None = None) -> float | None:
    """Minimum distance in km between two geometries (local metric projection)."""
    if geometry_a is None or geometry_b is None or geometry_a.is_empty or geometry_b.is_empty:
        return None
    if anchor_lat is None:
        c1 = geometry_centroid_latlng(geometry_a)
        c2 = geometry_centroid_latlng(geometry_b)
        anchor_lat = (c1[0] + c2[0]) / 2.0 if c1 and c2 else 0.0
    to_metric = _scale_to_metric(anchor_lat)
    dist_m = transform(to_metric, geometry_a).distance(transform(to_metric, geometry_b))
    return dist_m / 1000.0
