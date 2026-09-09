import type {
  GenerateResponse,
  ReportDetailItem,
  ReportListResponse,
} from "../types/report";

import { API_BASE } from "./apiBase";

const BASE = `${API_BASE}/api/reports`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export function generateSpillReport(spillId: number): Promise<GenerateResponse> {
  return request<GenerateResponse>("/spill", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ spill_id: spillId }),
  });
}

export function generateAreaReport(bbox?: string, since?: string): Promise<GenerateResponse> {
  return request<GenerateResponse>("/area", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ bbox: bbox ?? null, since: since ?? null }),
  });
}

export function fetchReports(): Promise<ReportListResponse> {
  return request<ReportListResponse>("");
}

export function fetchReport(id: number): Promise<ReportDetailItem> {
  return request<ReportDetailItem>(`/${id}`);
}
