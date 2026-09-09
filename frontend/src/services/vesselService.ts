import type {
  FlaggedVesselListResponse,
  VesselIntelligence,
} from "../types/vessel";

import { API_BASE } from "./apiBase";

const BASE = `${API_BASE}/api/vessels`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export function analyzeVesselIntelligence(
  spillId: number,
  proximityKm: number = 50
): Promise<VesselIntelligence> {
  return request<VesselIntelligence>(`/analyze/${spillId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ proximity_km: proximityKm }),
  });
}

export function fetchFlaggedVessels(spillId: number): Promise<FlaggedVesselListResponse> {
  return request<FlaggedVesselListResponse>(`/flagged/${spillId}`);
}
