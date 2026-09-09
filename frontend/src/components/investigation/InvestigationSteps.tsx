import { useState } from "react";
import type { SpillDetail } from "../../types/spill";
import type { ImpactAssessment } from "../../types/intel";
import type { VesselFinding } from "../../types/vessel";
import {
  formatArea,
  formatConfidence,
  formatCoordinate,
  formatDate,
} from "../../utils/format";
import { generateSpillReport } from "../../services/reportService";
import { EnvironmentSection, FisheriesSection } from "../map/SpillIntelSections";
import { SectionLabel, Field } from "./Shared";

export function SpillOverviewSection({ detail }: { detail: SpillDetail }) {
  const env = detail.environment as Record<string, unknown> | null | undefined;
  return (
    <div>
      <Field label="Spill ID" value={`#${detail.id}`} />
      <Field label="Detection Date" value={formatDate(detail.detection_time)} />
      <Field
        label="Location"
        value={
          <>
            {formatCoordinate(detail.latitude, true)}, {formatCoordinate(detail.longitude, false)}
          </>
        }
      />
      <Field label="Estimated Affected Area" value={formatArea(detail.area_km2)} />
      <Field label="Detection Confidence" value={formatConfidence(detail.confidence)} />
      {detail.satellite_source && <Field label="Satellite Source" value={detail.satellite_source} />}

      {env && Object.keys(env).length > 0 && (
        <div>
          <SectionLabel>Environmental Reading</SectionLabel>
          <Field label="Wind" value={`${env["wind_knots"] ?? "—"} kt (${env["wind_direction"] ?? "—"})`} />
          <Field label="Current" value={`${env["current_knots"] ?? "—"} kt`} />
          <Field label="Sea State" value={String(env["sea_state"] ?? "—")} />
          <Field label="Water Temp" value={`${env["water_temp_c"] ?? "—"} °C`} />
          <Field label="Wave Height" value={`${env["wave_height_m"] ?? "—"} m`} />
        </div>
      )}
    </div>
  );
}

interface ReportSectionProps {
  spillId: number;
  onContinueToImpact: () => void;
}

export function ReportSection({ spillId, onContinueToImpact }: ReportSectionProps) {
  const [reportState, setReportState] = useState<
    | { status: "idle" | "generating" }
    | { status: "done"; reportId: number; htmlUrl: string }
    | { status: "error"; message: string }
  >({ status: "idle" });

  const handleGenerate = () => {
    setReportState({ status: "generating" });
    generateSpillReport(spillId)
      .then((res) =>
        setReportState({
          status: "done",
          reportId: res.report_id,
          htmlUrl: `/api/reports/${res.report_id}/html`,
        })
      )
      .catch((err) => setReportState({ status: "error", message: err.message }));
  };

  return (
    <div>
      <p style={{ fontSize: 13, color: "#475569", lineHeight: 1.5 }}>
        The automated report packages everything examined so far — detection, vessel
        intelligence, cause analysis — into a ready-made document for stakeholders.
      </p>

      <button
        onClick={handleGenerate}
        disabled={reportState.status === "generating"}
        style={{
          width: "100%",
          padding: "10px 12px",
          borderRadius: 6,
          border: "none",
          background: "#0369a1",
          color: "#fff",
          fontWeight: 600,
          cursor: "pointer",
          fontSize: 13,
          opacity: reportState.status === "generating" ? 0.6 : 1,
        }}
      >
        {reportState.status === "generating" ? "Generating report…" : "Generate Individual Spill Report"}
      </button>

      {reportState.status === "done" && (
        <div
          style={{
            marginTop: 10,
            border: "1px solid #bbf7d0",
            background: "#f0fdf4",
            borderRadius: 6,
            padding: "10px 12px",
            fontSize: 13,
            color: "#166534",
          }}
        >
          <strong>Report #{reportState.reportId} generated.</strong>{" "}
          <a href={reportState.htmlUrl} target="_blank" rel="noreferrer" style={{ color: "#0369a1" }}>
            Open HTML ↗
          </a>
          <div style={{ marginTop: 8 }}>
            <button
              onClick={onContinueToImpact}
              style={{
                border: "1px solid #0f766e",
                background: "#0f766e",
                color: "#fff",
                borderRadius: 6,
                padding: "6px 12px",
                cursor: "pointer",
                fontSize: 12.5,
                fontWeight: 600,
              }}
            >
              Now assess the impact →
            </button>
          </div>
        </div>
      )}

      {reportState.status === "error" && (
        <div style={{ marginTop: 10, fontSize: 12, color: "#b91c1c" }}>{reportState.message}</div>
      )}
    </div>
  );
}

interface ImpactSectionProps {
  impact: ImpactAssessment | undefined;
  loading: boolean;
  error: string | null;
}

export function ImpactSection({ impact, loading, error }: ImpactSectionProps) {
  if (loading) return <p style={{ color: "#64748b", fontSize: 13 }}>Loading impact assessment…</p>;
  if (error) return <p style={{ color: "#b91c1c", fontSize: 13 }}>Error: {error}</p>;
  if (!impact) return <p style={{ color: "#64748b", fontSize: 13 }}>No impact assessment yet.</p>;

  const coasts = impact.coasts;
  const fisheries = impact.fisheries;
  const marine = impact.marine_areas;

  return (
    <div>
      <div
        style={{
          border: "1px solid #99f6e4",
          background: "#f0fdfa",
          borderRadius: 8,
          padding: "12px 14px",
          marginBottom: 8,
        }}
      >
        <div style={{ fontWeight: 700, fontSize: 13, color: "#115e59", marginBottom: 6 }}>
          IMPACT VERDICT — spill #{impact.spill.spill_id}
        </div>
        <VerdictRow label="Est. affected area" value={formatArea(impact.spill.area_km2)} />
        <VerdictRow
          label="Nearest coast"
          value={coasts.nearest ? `${coasts.nearest.name} — ${coasts.nearest.distance_km} km` : "n/a"}
        />
        <VerdictRow label="Coastal features" value={`${coasts.count} in buffer context`} />
        <VerdictRow
          label="Fisheries zones affected"
          value={`${fisheries.affected_count} of ${fisheries.count}`}
        />
        <VerdictRow
          label="Marine protected areas affected"
          value={`${marine.affected_count} of ${marine.count}`}
        />
        <VerdictRow
          label="Assessment buffer radii"
          value={impact.buffers_km.map((b) => `${b.radius_km} km`).join(" · ")}
        />
      </div>

      <p style={{ fontSize: 12.5, color: "#475569", lineHeight: 1.5 }}>
        This stage presents the environmental and fisheries consequences of the
        detected spill — the outcome of the full investigation, ready for planning
        a response.
      </p>

      <EnvironmentSection impact={impact} loading={loading} error={error} />
      <FisheriesSection impact={impact} loading={loading} error={error} />
    </div>
  );
}

function VerdictRow({ label, value }: { label: string; value: string }) {
  return (
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        gap: 12,
        fontSize: 12.5,
        padding: "3px 0",
        borderBottom: "1px solid #ccfbf1",
      }}
    >
      <span style={{ color: "#475569" }}>{label}</span>
      <strong style={{ textAlign: "right", color: "#134e4a" }}>{value}</strong>
    </div>
  );
}

export function VesselDetailCard({
  vessel,
  onClose,
}: {
  vessel: VesselFinding;
  onClose: () => void;
}) {
  const flagged = vessel.flag_status !== "CLEAR";
  return (
    <div
      style={{
        border: `1px solid ${flagged ? "#fecaca" : "#cbd5e1"}`,
        background: flagged ? "#fef2f2" : "#f8fafc",
        borderRadius: 8,
        padding: "10px 12px",
        marginTop: 10,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
        <span style={{ fontSize: 11, color: "#64748b", textTransform: "uppercase", letterSpacing: 0.4 }}>
          Selected from map
        </span>
        <button
          onClick={onClose}
          style={{ border: "none", background: "transparent", cursor: "pointer", color: "#94a3b8", fontSize: 16, lineHeight: 1 }}
          aria-label="Clear vessel selection"
        >
          ×
        </button>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
        <strong style={{ fontSize: 15 }}>
          {vessel.vessel_name ?? vessel.vessel_id ?? "Unidentified vessel"}
        </strong>
        <span
          style={{
            padding: "1px 8px",
            borderRadius: 999,
            fontSize: 11,
            fontWeight: 700,
            color: "#fff",
            background: flagged ? "#dc2626" : "#16a34a",
          }}
        >
          {vessel.flag_status.replace(/_/g, " ")}
        </span>
      </div>

      <div style={{ marginTop: 8, fontSize: 12.5, color: "#334155" }}>
        {vessel.mmsi && <DetailRow label="MMSI" value={vessel.mmsi} />}
        <DetailRow label="Tracking" value={vessel.tracking_status.replace(/_/g, " ")} />
        {vessel.distance_from_spill_km != null && (
          <DetailRow label="Distance from spill" value={`${vessel.distance_from_spill_km} km`} />
        )}
        <DetailRow
          label="Confidence"
          value={vessel.confidence != null ? `${Math.round(vessel.confidence * 100)}%` : "n/a"}
        />
        {vessel.observed?.time && <DetailRow label="Observed" value={String(vessel.observed.time)} />}
      </div>

      {vessel.conclusion && (
        <p style={{ fontSize: 12.5, color: "#475569", marginTop: 8, lineHeight: 1.5 }}>
          {vessel.conclusion}
        </p>
      )}

      {(vessel.evidence?.length ?? 0) > 0 && (
        <div style={{ marginTop: 6 }}>
          <div style={{ fontSize: 10.5, textTransform: "uppercase", letterSpacing: 0.4, color: "#94a3b8", marginBottom: 3 }}>
            Evidence
          </div>
          <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: "#475569" }}>
            {(vessel.evidence ?? []).map((e, i) => (
              <li key={i}>{String(e)}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", gap: 8, padding: "2px 0" }}>
      <span style={{ color: "#64748b" }}>{label}</span>
      <strong style={{ textAlign: "right" }}>{value}</strong>
    </div>
  );
}