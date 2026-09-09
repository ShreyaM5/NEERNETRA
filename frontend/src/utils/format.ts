import type { Severity } from "../types/spill";

const SEVERITY_COLORS: Record<Severity, string> = {
  LOW: "#3b82f6",
  MEDIUM: "#f59e0b",
  HIGH: "#f97316",
  CRITICAL: "#ef4444",
};

export function severityColor(severity?: string | null): string {
  if (severity && severity in SEVERITY_COLORS) {
    return SEVERITY_COLORS[severity as Severity];
  }
  return "#6b7280";
}

export function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatArea(km2?: number | null): string {
  if (km2 === null || km2 === undefined) return "—";
  return `${km2.toLocaleString(undefined, { maximumFractionDigits: 2 })} km²`;
}

export function formatConfidence(conf?: number | null): string {
  if (conf === null || conf === undefined) return "—";
  return `${Math.round(conf * 100)}%`;
}

export function formatCoordinate(value: number, isLat: boolean): string {
  const hemisphere = isLat ? (value >= 0 ? "N" : "S") : value >= 0 ? "E" : "W";
  return `${Math.abs(value).toFixed(4)}° ${hemisphere}`;
}
