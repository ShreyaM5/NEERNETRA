export interface CauseAnalysisData {
  status: string;
  spill_id: number;
  possible_cause: string;
  possible_cause_key: string;
  confidence?: number | null;
  confidence_level?: string | null;
  supporting_factors: unknown[];
  uncertainty: unknown[];
  evidence_used: unknown[];
  candidate_scores: Record<string, number>;
  category_lookup: Record<string, string>;
  note?: string | null;
}

export interface CauseDistributionEntry {
  spill_id: number;
  possible_cause: string;
  possible_cause_key: string;
  confidence?: number | null;
  confidence_level?: string | null;
}

export interface CauseDistribution {
  status: string;
  total: number;
  analysed: number;
  distribution: Record<string, number>;
  distribution_by_key: Record<string, number>;
  entries: CauseDistributionEntry[];
  note?: string | null;
}

export interface CauseListResponse {
  assessments: CauseAnalysisData[];
  count: number;
}
