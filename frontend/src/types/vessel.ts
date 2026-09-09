export interface VesselObserved {
  latitude: number | null;
  longitude: number | null;
  time?: string | null;
}

export interface VesselFinding {
  vessel_id?: string | null;
  vessel_name?: string | null;
  mmsi?: string | null;
  observed: VesselObserved;
  distance_from_spill_km?: number | null;
  tracking_status: string;
  flag_status: string;
  confidence?: number | null;
  conclusion: string;
  evidence: unknown[];
}

export interface VesselDatasetStatus {
  key: string;
  loaded: boolean;
  is_demo: boolean;
  feature_count: number;
}

export interface VesselIntelligence {
  status: string;
  spill_id: number;
  count: number;
  flagged_count: number;
  potential_association_count: number;
  findings: VesselFinding[];
  dataset_status: VesselDatasetStatus[];
  methodology_notes: string[];
}

export interface VesselIntelligenceSummary {
  status: string;
  flagged_vessel_count: number;
  potential_associations_total: number;
  flagged_vessel_ids?: string[];
  note?: string;
}

export interface FlaggedCase {
  id: number;
  spill_id: number;
  vessel_id?: string | null;
  vessel_name?: string | null;
  mmsi?: string | null;
  observed: VesselObserved;
  distance_from_spill_km?: number | null;
  tracking_status: string;
  flag_status: string;
  confidence?: number | null;
  evidence: unknown[];
  created_at?: string | null;
}

export interface FlaggedVesselListResponse {
  cases: FlaggedCase[];
  count: number;
}
