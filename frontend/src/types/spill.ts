export type Severity = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface GeoJSONGeometry {
  type: string;
  coordinates: unknown;
}

export interface SpillSummary {
  id: number;
  name?: string | null;
  detection_time: string;
  latitude: number;
  longitude: number;
  area_km2?: number | null;
  severity?: string | null;
  confidence?: number | null;
}

export interface ImpactSummary {
  spill: {
    spill_id: number;
    name?: string | null;
    area_km2?: number | null;
    area_source?: string | null;
  };
  coasts?: {
    count: number;
    nearest?: { name: string; distance_km: number } | null;
  };
  fisheries?: {
    count: number;
    affected_count: number;
  };
  marine_areas?: {
    count: number;
    affected_count: number;
  };
}

export interface SpillDetail extends SpillSummary {
  geometry?: GeoJSONGeometry | null;
  satellite_source?: string | null;
  environment?: Record<string, unknown> | null;
  impact?: ImpactSummary | null;
}

export interface SpillListResponse {
  spills: SpillSummary[];
  count: number;
}

export interface MapBounds {
  minLat: number;
  maxLat: number;
  minLng: number;
  maxLng: number;
}
