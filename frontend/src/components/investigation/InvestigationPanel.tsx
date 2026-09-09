import { useEffect, useState } from "react";
import type { SpillDetail } from "../../types/spill";
import type { SpillIntelBundle } from "../../types/intel";
import type { VesselFinding } from "../../types/vessel";
import { severityColor, formatCoordinate } from "../../utils/format";
import {
  STAGES,
  STAGE_COLORS,
  STAGE_CHIP_LABELS,
  type StageKey,
} from "./Shared";
import {
  VesselsSection,
  CauseSection,
} from "../map/SpillIntelSections";
import {
  SpillOverviewSection,
  ReportSection,
  ImpactSection,
  VesselDetailCard,
} from "./InvestigationSteps";

interface InvestigationPanelProps {
  detail: SpillDetail;
  intel: SpillIntelBundle | null;
  intelLoading: boolean;
  intelError: string | null;
  selectedVessel: VesselFinding | null;
  onClearVessel: () => void;
  onClose: () => void;
}

const CONTENT_STAGES: StageKey[] = ["spill", "vessel", "cause", "report", "impact"];

const NEXT_LABEL: Partial<Record<StageKey, string>> = {
  spill: "Continue to Vessel Intelligence →",
  vessel: "Continue to Cause Analysis →",
  cause: "Continue to Report →",
  report: "Continue to Impact →",
};

export function InvestigationPanel({
  detail,
  intel,
  intelLoading,
  intelError,
  selectedVessel,
  onClearVessel,
  onClose,
}: InvestigationPanelProps) {
  const [step, setStep] = useState<StageKey>("spill");

  // A newly selected spill always starts the investigation at the Spill stage.
  useEffect(() => {
    setStep("spill");
  }, [detail.id]);

  // Selecting a vessel on the map opens the Vessel Intelligence stage for it.
  useEffect(() => {
    if (selectedVessel) setStep("vessel");
  }, [selectedVessel]);

  const contentIdx = CONTENT_STAGES.indexOf(step);
  const prevStage: StageKey | null = contentIdx > 0 ? CONTENT_STAGES[contentIdx - 1] : null;
  const nextKey: StageKey | null =
    contentIdx >= 0 && contentIdx < CONTENT_STAGES.length - 1
      ? CONTENT_STAGES[contentIdx + 1]
      : null;

  const impact = intel?.impact;
  const vessels = intel?.vessel_intelligence;
  const cause = intel?.cause_analysis;
  const isFinal = step === "impact";

  const activeColor = STAGE_COLORS[step];

  return (
    <div
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        background: "#ffffff",
        fontFamily: "system-ui, sans-serif",
      }}
    >
      {/* Panel header */}
      <div style={{ padding: "14px 16px 10px", borderBottom: "1px solid #e2e8f0" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <div style={{ fontSize: 12, color: "#64748b", textTransform: "uppercase", letterSpacing: 0.4 }}>
              Investigation · Spill #{detail.id}
            </div>
            <div style={{ fontWeight: 700, fontSize: 16, color: "#0f172a", marginTop: 2 }}>
              {detail.name ?? `Oil Spill #${detail.id}`}
            </div>
            <div style={{ fontSize: 12, color: "#475569", marginTop: 2 }}>
              {formatCoordinate(detail.latitude, true)}, {formatCoordinate(detail.longitude, false)}
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            {detail.severity && (
              <span
                style={{
                  padding: "2px 10px",
                  borderRadius: 999,
                  fontSize: 11,
                  fontWeight: 700,
                  color: "#fff",
                  background: severityColor(detail.severity),
                }}
              >
                {detail.severity.toUpperCase()}
              </span>
            )}
            <button
              onClick={onClose}
              style={{
                border: "none",
                background: "transparent",
                fontSize: 20,
                cursor: "pointer",
                color: "#64748b",
                lineHeight: 1,
              }}
              aria-label="Close investigation"
            >
              ×
            </button>
          </div>
        </div>

        {/* Workflow stepper */}
        <div style={{ marginTop: 10, borderTop: "1px solid #eef2f7", paddingTop: 10 }}>
          <div style={{ fontSize: 11, color: "#94a3b8", textTransform: "uppercase", letterSpacing: 0.5, marginBottom: 6 }}>
            Investigation workflow
          </div>
          <div style={{ display: "flex", gap: 4 }}>
            {STAGES.map((s) => {
              const isActive = s.key === step;
              const isMap = s.key === "map";
              const color = STAGE_COLORS[s.key];
              const shownIdx = CONTENT_STAGES.indexOf(s.key);
              return (
                <button
                  key={s.key}
                  title={s.module}
                  onClick={() => (isMap ? onClose() : setStep(s.key))}
                  style={{
                    flex: 1,
                    minWidth: 0,
                    border: "none",
                    borderRadius: 6,
                    padding: "5px 2px",
                    cursor: "pointer",
                    fontSize: 11,
                    fontWeight: 700,
                    background: isActive
                      ? color
                      : isMap
                        ? "#e2e8f0"
                        : shownIdx === -1
                          ? "#e2e8f0"
                          : "#f1f5f9",
                    color: isActive ? "#fff" : color,
                    opacity: isActive ? 1 : 0.9,
                  }}
                >
                  {STAGE_CHIP_LABELS[s.key]}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Stage body */}
      <div style={{ flex: 1, overflowY: "auto", padding: "6px 16px 14px" }}>
        <div style={{ borderLeft: `3px solid ${activeColor}`, background: "#f8fafc", borderRadius: 6, padding: "8px 12px", margin: "10px 0 12px" }}>
          <strong style={{ fontSize: 13.5, color: "#0f172a" }}>
            {STAGES.find((s) => s.key === step)?.module}
          </strong>
          <div style={{ fontSize: 12, color: "#64748b" }}>{stageBlurb(step)}</div>
        </div>

        {step === "spill" && <SpillOverviewSection detail={detail} />}

        {step === "vessel" && (
          <div>
            {selectedVessel && (
              <VesselDetailCard vessel={selectedVessel} onClose={onClearVessel} />
            )}
            <VesselsSection vessels={vessels} loading={intelLoading} error={intelError} />
            <NoteBox>
              Flagged vessels feed the cause analysis in the next stage — a vessel near a
              spill without consistent tracking is prioritised for investigation.
            </NoteBox>
          </div>
        )}

        {step === "cause" && (
          <div>
            <CauseSection cause={cause} loading={intelLoading} error={intelError} />
            <NoteBox>
              Documented in the automated report at the next stage.
            </NoteBox>
          </div>
        )}

        {step === "report" && (
          <ReportSection
            spillId={detail.id}
            onContinueToImpact={() => setStep("impact")}
          />
        )}

        {step === "impact" && (
          <div>
            {impact ? (
              <ImpactSection impact={impact} loading={intelLoading} error={intelError} />
            ) : (
              <p style={{ color: "#64748b", fontSize: 13 }}>Loading impact assessment…</p>
            )}
            <NoteBox>
              The environmental &amp; fisheries impact is the final stage of the
              investigation — how the detected spill affects the area.
            </NoteBox>
          </div>
        )}
      </div>

      {/* Footer nav */}
      <div
        style={{
          padding: "10px 16px",
          borderTop: "1px solid #e2e8f0",
          background: "#f8fafc",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 8,
        }}
      >
        <button
          onClick={() => prevStage && setStep(prevStage)}
          disabled={!prevStage}
          style={{
            border: "1px solid #cbd5e1",
            background: "#fff",
            borderRadius: 6,
            padding: "7px 12px",
            cursor: prevStage ? "pointer" : "not-allowed",
            fontSize: 12.5,
            fontWeight: 600,
            color: prevStage ? "#334155" : "#cbd5e1",
            opacity: prevStage ? 1 : 0.6,
          }}
        >
          ← Back
        </button>

        {isFinal ? (
          <div
            style={{
              flex: 1,
              textAlign: "right",
              fontSize: 12.5,
              fontWeight: 600,
              color: "#0f766e",
            }}
          >
            ✓ Investigation complete
          </div>
        ) : (
          <button
            onClick={() => nextKey && setStep(nextKey)}
            style={{
              flex: 1,
              textAlign: "center",
              border: "none",
              background: activeColor,
              color: "#fff",
              borderRadius: 6,
              padding: "8px 12px",
              cursor: "pointer",
              fontSize: 12.5,
              fontWeight: 600,
            }}
          >
            {NEXT_LABEL[step] ?? "Continue →"}
          </button>
        )}
      </div>
    </div>
  );
}

function stageBlurb(step: StageKey): string {
  switch (step) {
    case "spill":
      return "Detection record and environmental reading for this spill.";
    case "vessel":
      return "Dark vessel intelligence — vessels near the spill and their tracking status.";
    case "cause":
      return "Possible cause assessed from the available evidence.";
    case "report":
      return "Automated, ready-to-share document covering the investigation.";
    case "impact":
      return "Environmental and fisheries consequences of the spill.";
    default:
      return "";
  }
}

function NoteBox({ children }: { children: React.ReactNode }) {
  return (
    <p
      style={{
        marginTop: 12,
        fontSize: 11.5,
        color: "#475569",
        background: "#f8fafc",
        borderLeft: "3px solid #cbd5e1",
        padding: "6px 10px",
        borderRadius: 4,
        lineHeight: 1.5,
      }}
    >
      {children}
    </p>
  );
}