export type ReportType = "spill" | "area";
export type ReportStatus = "GENERATED" | "ERROR";

import type { VesselIntelligence, VesselIntelligenceSummary } from "./vessel";
import type { CauseAnalysisData, CauseDistribution } from "./cause";

export interface ReportSummaryItem {
  id: number;
  report_type: ReportType;
  title?: string | null;
  spill_id?: number | null;
  status: ReportStatus;
  created_at: string;
}

export interface ReportAdvanced {
  report_type: ReportType;
  report_id?: number | null;
  title: string;
  generated_at: string;
  area_scope?: {
    bbox?: string | null;
    since?: string | null;
    spill_count: number;
  };
  report_sections: Record<string, unknown>;
  spill_map?: unknown;
  environmental_impact?: unknown;
  fisheries_impact?: unknown;
  vessel_intelligence?: VesselIntelligence | null;
  cause_analysis?: CauseAnalysisData | null;
  environmental_impact_summary?: unknown;
  fisheries_impact_summary?: unknown;
  vessel_intelligence_summary?: VesselIntelligenceSummary | null;
  cause_distribution?: CauseDistribution | null;
  supporting_data?: unknown;
  spills_in_scope?: unknown[];
}

export interface ReportDetailItem extends ReportSummaryItem {
  payload?: ReportAdvanced | null;
  html?: string | null;
  error_detail?: string | null;
}

export interface ReportListResponse {
  reports: ReportSummaryItem[];
  count: number;
}

export interface GenerateResponse {
  report_id: number;
  status: ReportStatus;
  detail: ReportDetailItem;
}
