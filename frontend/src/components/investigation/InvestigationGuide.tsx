import {
  STAGES,
  STAGE_COLORS,
  STAGE_CHIP_LABELS,
  StagePill,
} from "./Shared";

interface InvestigationGuideProps {
  spillCount: number;
}

export function InvestigationGuide({ spillCount }: InvestigationGuideProps) {
  return (
    <div
      style={{
        height: "100%",
        overflowY: "auto",
        padding: "18px 20px",
        fontFamily: "system-ui, sans-serif",
        background: "#ffffff",
      }}
    >
      <div
        style={{
          background: "linear-gradient(135deg, #0c4a6e, #155e75)",
          color: "#fff",
          borderRadius: 10,
          padding: "16px 18px",
          marginBottom: 16,
        }}
      >
        <div style={{ fontSize: 17, fontWeight: 700, letterSpacing: 0.3 }}>
          NEERNETRA
        </div>
        <div style={{ fontSize: 12.5, opacity: 0.9, marginTop: 2, lineHeight: 1.4 }}>
          Maritime oil spill intelligence dashboard for the Indian Ocean — Arabian
          Sea, Bay of Bengal and Lakshadweep waters.
        </div>
      </div>

      <p style={{ fontSize: 13, color: "#334155", lineHeight: 1.55, marginBottom: 12 }}>
        Select any detected spill on the map to start an investigation. Each spill is
        examined through five connected modules before its impact is assessed:
      </p>

      {/* Workflow journey */}
      <div
        style={{
          border: "1px solid #e2e8f0",
          borderRadius: 8,
          padding: "12px 14px",
          marginBottom: 16,
        }}
      >
        <div style={{ fontSize: 11, color: "#94a3b8", textTransform: "uppercase", letterSpacing: 0.5, marginBottom: 10 }}>
          Investigation workflow · {spillCount} spill{spillCount === 1 ? "" : "s"} detected
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {STAGES.map((s, i) => {
            const color = STAGE_COLORS[s.key];
            return (
              <div key={s.key} style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <span
                  style={{
                    width: 22,
                    height: 22,
                    minWidth: 22,
                    borderRadius: 6,
                    background: color,
                    color: "#fff",
                    fontSize: 12,
                    fontWeight: 700,
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  {s.step}
                </span>
                <span style={{ fontSize: 13, fontWeight: 600, color: "#0f172a", width: 150 }}>
                  {STAGE_CHIP_LABELS[s.key]}
                </span>
                <span style={{ fontSize: 11.5, color: "#64748b", flex: 1 }}>{s.module}</span>
                {i < STAGES.length - 1 && <span style={{ color: "#cbd5e1" }}>→</span>}
              </div>
            );
          })}
        </div>
      </div>

      {/* Five core USPs */}
      <div style={{ fontSize: 11, color: "#94a3b8", textTransform: "uppercase", letterSpacing: 0.5, marginBottom: 8 }}>
        Five core modules
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 16 }}>
        <ModuleChip label="Interactive Map" color={STAGE_COLORS.map} />
        <ModuleChip label="Env & Fisheries Impact" color={STAGE_COLORS.impact} />
        <ModuleChip label="Automated Reports" color={STAGE_COLORS.report} />
        <ModuleChip label="Dark Vessel Intelligence" color={STAGE_COLORS.vessel} />
        <ModuleChip label="Cause Analysis" color={STAGE_COLORS.cause} />
      </div>

      {/* CTA */}
      <div
        style={{
          border: "1px dashed #94a3b8",
          borderRadius: 8,
          padding: "14px 16px",
          textAlign: "center",
          background: "#f8fafc",
        }}
      >
        <div style={{ fontSize: 14, fontWeight: 700, color: "#0f172a" }}>
          Click a spill on the map to start
        </div>
        <div style={{ fontSize: 12, color: "#475569", marginTop: 4 }}>
          Step through Vessel Intelligence → Cause Analysis → Report → Impact.
        </div>
      </div>

      <div style={{ marginTop: 16 }}>
        <StagePill stage={STAGES[0]} />
      </div>
    </div>
  );
}

function ModuleChip({ label, color }: { label: string; color: string }) {
  return (
    <span
      style={{
        background: `${color}14`,
        border: `1px solid ${color}55`,
        color,
        borderRadius: 999,
        padding: "4px 12px",
        fontSize: 12,
        fontWeight: 600,
      }}
    >
      {label}
    </span>
  );
}