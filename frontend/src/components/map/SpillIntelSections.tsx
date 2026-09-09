import type { ImpactAssessment } from "../../types/intel";
import type { VesselIntelligence } from "../../types/vessel";
import type { CauseAnalysisData } from "../../types/cause";
import { SectionLabel } from "../investigation/Shared";

interface SectionProps {
  impact: ImpactAssessment | undefined;
  loading: boolean;
  error: string | null;
}

export function EnvironmentSection({ impact, loading, error }: SectionProps) {
  if (loading) return <p style={{ color: "#64748b", fontSize: 13 }}>Loading environmental impact…</p>;
  if (error) return <p style={{ color: "#b91c1c", fontSize: 13 }}>Error: {error}</p>;
  if (!impact) return <p style={{ color: "#64748b", fontSize: 13 }}>No impact data yet.</p>;

  const coasts = impact.coasts;
  const marine = impact.marine_areas;

  return (
    <div>
      <SectionLabel>Coastal Proximity</SectionLabel>
      {coasts.nearest ? (
        <p style={{ fontSize: 13, marginBottom: 8 }}>
          Nearest coast: <strong>{coasts.nearest.name}</strong> (
          {coasts.nearest.coast_type}) — {coasts.nearest.distance_km} km
        </p>
      ) : (
        <p style={{ fontSize: 13 }}>No coastal reference data available.</p>
      )}

      <SectionLabel>Marine Protected Areas</SectionLabel>
      {marine.findings.length === 0 ? (
        <p style={{ fontSize: 13 }}>No marine protected area data.</p>
      ) : (
        <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
          {marine.findings.map((m) => (
            <li key={m.id} style={{ marginBottom: 6 }}>
              <strong>{m.name}</strong> ({m.ecosystem}) —{" "}
              {m.intersects_spill ? "INTERSECTS spill" : `${m.distance_km} km`}
            </li>
          ))}
        </ul>
      )}

      <SectionLabel>Buffer Radii (km)</SectionLabel>
      <p style={{ fontSize: 13 }}>{impact.buffers_km.map((b) => b.radius_km).join(" · ")}</p>

      {impact.methodology_notes && impact.methodology_notes.length > 0 && (
        <>
          <SectionLabel>Methodology Notes</SectionLabel>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "#475569" }}>
            {impact.methodology_notes.map((n, i) => (
              <li key={i} style={{ marginBottom: 4 }}>
                {n}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

export function FisheriesSection({ impact, loading, error }: SectionProps) {
  if (loading) return <p style={{ color: "#64748b", fontSize: 13 }}>Loading fisheries impact…</p>;
  if (error) return <p style={{ color: "#b91c1c", fontSize: 13 }}>Error: {error}</p>;
  if (!impact) return <p style={{ color: "#64748b", fontSize: 13 }}>No impact data yet.</p>;

  const fisheries = impact.fisheries;

  return (
    <div>
      <p style={{ fontSize: 13 }}>
        Affected zones: <strong>{fisheries.affected_count}</strong> of {fisheries.count}
      </p>

      {fisheries.findings.length === 0 ? (
        <p style={{ fontSize: 13 }}>No fisheries zone data.</p>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 8, fontSize: 12.5 }}>
          <thead>
            <tr style={{ background: "#f1f5f9", textAlign: "left" }}>
              <th style={thStyle}>Zone</th>
              <th style={thStyle}>Impact</th>
              <th style={thStyle}>Dist</th>
            </tr>
          </thead>
          <tbody>
            {fisheries.findings.map((f) => (
              <tr key={f.id}>
                <td style={tdStyle}>{f.name}</td>
                <td style={tdStyle}>
                  <span style={impactColor(f.potential_impact)}>
                    {f.potential_impact.replace(/_/g, " ")}
                  </span>
                </td>
                <td style={tdStyle}>{f.distance_km ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export function VesselsSection({
  vessels,
  loading,
  error,
}: {
  vessels: VesselIntelligence | undefined;
  loading: boolean;
  error: string | null;
}) {
  if (loading) return <p style={{ color: "#64748b", fontSize: 13 }}>Loading vessel intelligence…</p>;
  if (error) return <p style={{ color: "#b91c1c", fontSize: 13 }}>Error: {error}</p>;
  if (!vessels) return <p style={{ color: "#64748b", fontSize: 13 }}>No vessel intelligence yet.</p>;

  const findings = vessels.findings ?? [];

  return (
    <div>
      <p style={{ fontSize: 13 }}>
        Vessels observed: {findings.length} ·{" "}
        <strong>Flagged for investigation: {vessels.flagged_count ?? 0}</strong>
      </p>
      <p style={{ fontSize: 12, color: "#475569" }}>
        Flagging indicates a potential association with the spill; vessels are not
        asserted to be responsible.
      </p>

      {findings.length === 0 ? (
        <p style={{ fontSize: 13 }}>No vessels observed within proximity of this spill.</p>
      ) : (
        findings.map((f, i) => (
          <div
            key={i}
            style={{
              border: "1px solid #e2e8f0",
              borderRadius: 6,
              padding: "8px 10px",
              marginTop: 8,
              background: "#fff",
            }}
          >
            <div style={{ fontWeight: 600, fontSize: 13 }}>
              {f.vessel_name ?? f.vessel_id ?? "Unidentified vessel"}
              <span style={{ marginLeft: 8, ...flagColor(f.flag_status) }}>
                {f.flag_status.replace(/_/g, " ")}
              </span>
            </div>
            <div style={{ fontSize: 12, color: "#475569", marginTop: 4 }}>
              {f.distance_from_spill_km != null && <>Distance from spill: {f.distance_from_spill_km} km · </>}
              Tracking: {f.tracking_status.replace(/_/g, " ")}
            </div>
            {f.conclusion && <div style={{ fontSize: 12, marginTop: 4 }}>{f.conclusion}</div>}
          </div>
        ))
      )}
    </div>
  );
}

export function CauseSection({
  cause,
  loading,
  error,
}: {
  cause: CauseAnalysisData | undefined;
  loading: boolean;
  error: string | null;
}) {
  if (loading) return <p style={{ color: "#64748b", fontSize: 13 }}>Loading cause analysis…</p>;
  if (error) return <p style={{ color: "#b91c1c", fontSize: 13 }}>Error: {error}</p>;
  if (!cause) return <p style={{ color: "#64748b", fontSize: 13 }}>No cause analysis yet.</p>;

  return (
    <div>
      <div
        style={{
          borderLeft: "4px solid #0369a1",
          background: "#f0f9ff",
          padding: "10px 12px",
          borderRadius: 6,
          marginBottom: 12,
        }}
      >
        <div style={{ fontWeight: 600, fontSize: 14 }}>{cause.possible_cause}</div>
        <div style={{ fontSize: 12, color: "#475569", marginTop: 4 }}>
          Strength of evidence: {cause.confidence != null ? `${Math.round(cause.confidence * 100)}%` : "n/a"} (
          {cause.confidence_level ?? "n/a"})
        </div>
      </div>

      <SectionLabel>Supporting Factors</SectionLabel>
      <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
        {(cause.supporting_factors ?? []).map((f, i) => (
          <li key={i} style={{ marginBottom: 4 }}>
            {String(f)}
          </li>
        ))}
      </ul>

      <SectionLabel>Uncertainty</SectionLabel>
      <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "#475569" }}>
        {(cause.uncertainty ?? []).map((u, i) => (
          <li key={i} style={{ marginBottom: 4 }}>
            {String(u)}
          </li>
        ))}
      </ul>

      <SectionLabel>Evidence Used</SectionLabel>
      <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "#475569" }}>
        {(cause.evidence_used ?? []).map((e, i) => (
          <li key={i} style={{ marginBottom: 4 }}>
            {String(e)}
          </li>
        ))}
      </ul>

      {cause.note && (
        <p
          style={{
            fontSize: 11,
            background: "#fef9c3",
            borderLeft: "4px solid #eab308",
            padding: "6px 8px",
            borderRadius: 4,
            marginTop: 10,
          }}
        >
          {cause.note}
        </p>
      )}
    </div>
  );
}

const thStyle: React.CSSProperties = { border: "1px solid #cbd5e1", padding: "5px 7px" };
const tdStyle: React.CSSProperties = { border: "1px solid #cbd5e1", padding: "5px 7px" };

function impactColor(impact: string): React.CSSProperties {
  switch (impact) {
    case "direct_intersection":
      return { color: "#b91c1c", fontWeight: 600 };
    case "within_buffer":
      return { color: "#b45309", fontWeight: 600 };
    default:
      return { color: "#166534" };
  }
}

function flagColor(flag: string): React.CSSProperties {
  if (flag === "CLEAR") return { color: "#166534", fontWeight: 600 };
  return { color: "#b91c1c", fontWeight: 600 };
}