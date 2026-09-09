export type StageKey = "map" | "spill" | "vessel" | "cause" | "report" | "impact";

export interface StageInfo {
  key: StageKey;
  step: number;
  label: string;
  module: string;
  final?: boolean;
}

/**
 * The NEERNETRA investigation workflow. Each stage maps to a core USP:
 *
 *   Map     -> Interactive Map (entry point)
 *   Spill   -> detection record for a single spill
 *   Vessel  -> Dark Vessel Intelligence
 *   Cause   -> Oil Spill Cause Analysis
 *   Report  -> Automated Report Generation
 *   Impact  -> Environmental & Fisheries Impact (final stage)
 */
export const STAGES: StageInfo[] = [
  { key: "map", step: 0, label: "Map", module: "Interactive Map" },
  { key: "spill", step: 1, label: "Spill", module: "Spill Detection" },
  { key: "vessel", step: 2, label: "Vessel Intelligence", module: "Dark Vessel Intelligence" },
  { key: "cause", step: 3, label: "Cause Analysis", module: "Oil Spill Cause Analysis" },
  { key: "report", step: 4, label: "Report", module: "Automated Report Generation" },
  { key: "impact", step: 5, label: "Impact", module: "Environmental & Fisheries Impact", final: true },
];

export const STAGE_COLORS: Record<StageKey, string> = {
  map: "#0369a1",
  spill: "#4f46e5",
  vessel: "#b91c1c",
  cause: "#b45309",
  report: "#7c3aed",
  impact: "#0f766e",
};

export const STAGE_CHIP_LABELS: Record<StageKey, string> = {
  map: "Map",
  spill: "Spill",
  vessel: "Vessel",
  cause: "Cause",
  report: "Report",
  impact: "Impact",
};

export function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <div
      style={{
        fontSize: 11,
        textTransform: "uppercase",
        letterSpacing: 0.5,
        color: "#64748b",
        margin: "6px 0 10px",
        borderTop: "1px solid #e2e8f0",
        paddingTop: 10,
      }}
    >
      {children}
    </div>
  );
}

export function IntelStatus({ loading, error }: { loading: boolean; error: string | null }) {
  return (
    <div style={{ marginTop: 10, fontSize: 12 }}>
      {loading && <p style={{ color: "#64748b" }}>Loading module intelligence…</p>}
      {error && !loading && <p style={{ color: "#b91c1c" }}>Intel error: {error}</p>}
    </div>
  );
}

export function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div style={{ marginBottom: 10 }}>
      <div
        style={{
          fontSize: 11,
          textTransform: "uppercase",
          letterSpacing: 0.5,
          color: "#64748b",
          marginBottom: 2,
        }}
      >
        {label}
      </div>
      <div style={{ fontSize: 14, fontWeight: 500 }}>{value}</div>
    </div>
  );
}

export function StagePill({ stage }: { stage: StageInfo }) {
  const color = STAGE_COLORS[stage.key];
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        background: `${color}14`,
        border: `1px solid ${color}55`,
        color,
        borderRadius: 999,
        padding: "3px 12px",
        fontSize: 12,
        fontWeight: 600,
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <span
        style={{
          width: 18,
          height: 18,
          borderRadius: 999,
          background: color,
          color: "#fff",
          fontSize: 11,
          fontWeight: 700,
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        {stage.step}
      </span>
      <span>
        {stage.label}
      </span>
    </div>
  );
}

export const RAIL_BG = "#f8fafc";
export const RAIL_WIDTH = 420;
export const HEADER_HEIGHT = 56;