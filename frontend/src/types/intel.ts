import type { SpillDetail } from "./spill";
import type { VesselIntelligence } from "./vessel";
import type { CauseAnalysisData } from "./cause";

export interface CoastFinding {
  id: string;
  name: string;
  country?: string | null;
  coast_type?: string | null;
  distance_km: number;
  latitude: number;
  longitude: number;
  source: string;
}

export interface FisheriesFinding {
  id: string;
  name: string;
  zone_type?: string | null;
  primary_catch?: string[] | null;
  estimated_annual_value_usd?: number | null;
  distance_km?: number | null;
  affected_by_buffer_km?: number | null;
  intersects_spill: boolean;
  potential_impact: string;
  source: string;
}

export interface MarineAreaFinding {
  id: string;
  name: string;
  management_level?: string | null;
  ecosystem?: string | null;
  distance_km?: number | null;
  intersects_spill: boolean;
  source: string;
}

export interface ImpactAssessment {
  spill: {
    spill_id: number;
    name?: string | null;
    centroid?: { latitude: number; longitude: number };
    area_km2?: number | null;
    area_source?: string | null;
  };
  buffers_km: { radius_km: number; source: string }[];
  coasts: {
    source: string;
    count: number;
    nearest?: CoastFinding | null;
    findings: CoastFinding[];
  };
  fisheries: {
    source: string;
    count: number;
    affected_count: number;
    findings: FisheriesFinding[];
  };
  marine_areas: {
    source: string;
    count: number;
    affected_count: number;
    findings: MarineAreaFinding[];
  };
  dataset_status: { key: string; loaded: boolean; is_demo: boolean; feature_count: number }[];
  methodology_notes: string[];
}

export interface SpillIntelBundle {
  spill_id: number;
  spill_detail: SpillDetail;
  impact: ImpactAssessment;
  vessel_intelligence: VesselIntelligence;
  cause_analysis: CauseAnalysisData;
}
