import type { MapBounds, SpillDetail, SpillListResponse } from "../types/spill";
import type { SpillIntelBundle } from "../types/intel";

import { API_BASE } from "./apiBase";

const BASE = `${API_BASE}/api`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export function fetchSpills(bbox?: string): Promise<SpillListResponse> {
  const query = bbox ? `?bbox=${encodeURIComponent(bbox)}` : "";
  return request<SpillListResponse>(`/map/spills${query}`);
}

export function fetchSpillDetail(id: number): Promise<SpillDetail> {
  return request<SpillDetail>(`/map/spills/${id}`);
}

export function fetchSpillIntel(id: number): Promise<SpillIntelBundle> {
  return request<SpillIntelBundle>(`/map/spills/${id}/intel`);
}

export function fetchBounds(): Promise<MapBounds> {
  return request<MapBounds>("/map/bounds");
}
