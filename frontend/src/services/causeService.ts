import type { CauseAnalysisData, CauseListResponse } from "../types/cause";

import { API_BASE } from "./apiBase";

const BASE = `${API_BASE}/api/cause`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export function analyzeCause(spillId: number): Promise<CauseAnalysisData> {
  return request<CauseAnalysisData>(`/analyze/${spillId}`, { method: "POST" });
}

export function fetchCause(spillId: number): Promise<CauseAnalysisData> {
  return request<CauseAnalysisData>(`/${spillId}`);
}

export function fetchCauseList(limit: number = 100): Promise<CauseListResponse> {
  return request<CauseListResponse>(`?limit=${limit}`);
}
