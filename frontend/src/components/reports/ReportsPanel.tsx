import { useCallback, useEffect, useState } from "react";
import type {
  ReportAdvanced,
  ReportDetailItem,
  ReportSummaryItem,
} from "../../types/report";
import {
  fetchReport,
  fetchReports,
  generateAreaReport,
  generateSpillReport,
} from "../../services/reportService";

interface ReportsPanelProps {
  spillOptions: { id: number; name?: string | null }[];
}

type View = "list" | "preview";

export function ReportsPanel({ spillOptions }: ReportsPanelProps) {
  const [reports, setReports] = useState<ReportSummaryItem[]>([]);
  const [selectedSpillId, setSelectedSpillId] = useState<number | "">("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [view, setView] = useState<View>("list");
  const [preview, setPreview] = useState<ReportDetailItem | null>(null);

  const load = useCallback(() => {
    fetchReports()
      .then((res) => setReports(res.reports))
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function makeSpill() {
    if (selectedSpillId === "") return;
    setError(null);
    setBusy("spill");
    try {
      const res = await generateSpillReport(Number(selectedSpillId));
      setReports((prev) => [res.detail, ...prev]);
      setPreview(res.detail);
      setView("preview");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy("");
    }
  }

  async function makeArea() {
    setError(null);
    setBusy("area");
    try {
      const res = await generateAreaReport();
      setReports((prev) => [res.detail, ...prev]);
      setPreview(res.detail);
      setView("preview");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy("");
    }
  }

  async function openReport(id: number) {
    setError(null);
    setBusy(String(id));
    try {
      const detail = await fetchReport(id);
      setPreview(detail);
      setView("preview");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy("");
    }
  }

  if (view === "preview" && preview) {
    return (
      <div style={{ padding: "1.5rem", maxWidth: 1100, margin: "0 auto" }}>
        <div style={{ marginBottom: 12, display: "flex", gap: 8, alignItems: "center" }}>
          <button onClick={() => setView("list")} style={btnStyle}>← Back to reports</button>
          <button onClick={() => window.open(`/api/reports/${preview.id}/html`, "_blank")} style={btnStyle}>
            Open HTML ↗
          </button>
        </div>
        {preview.payload && <ReportStats payload={preview.payload} />}
        {error && <ErrorNote error={error} />}
        {preview.html && (
          <div
            style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: "1rem", background: "#fff" }}
            dangerouslySetInnerHTML={{ __html: preview.html }}
          />
        )}
      </div>
    );
  }

  return (
    <div style={{ padding: "1.5rem", maxWidth: 1100, margin: "0 auto", fontFamily: "system-ui, sans-serif" }}>
      <h1 style={{ color: "#0f172a" }}>Report Generation</h1>
      <p style={{ color: "#475569" }}>
        Generate automated reports from live application data. Two report types are available.
      </p>

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", margin: "1.2rem 0" }}>
        {/* Individual spill report */}
        <div style={cardStyle}>
          <h3>Individual Spill Report</h3>
          <p style={{ color: "#475569", fontSize: 13 }}>
            Detailed analysis of a single detected oil spill, including detection
            summary, environmental &amp; fisheries impact, and supporting data.
          </p>
          <select
            value={selectedSpillId}
            onChange={(e) => setSelectedSpillId(e.target.value === "" ? "" : Number(e.target.value))}
            style={selectStyle}
          >
            <option value="">Select a spill…</option>
            {spillOptions.map((s) => (
              <option key={s.id} value={s.id}>
                #{s.id} — {s.name ?? `Spill ${s.id}`}
              </option>
            ))}
          </select>
          <button
            onClick={makeSpill}
            disabled={busy !== "" || selectedSpillId === ""}
            style={{ ...btnStyle, ...dangerStyle, opacity: busy !== "" || selectedSpillId === "" ? 0.5 : 1 }}
          >
            {busy === "spill" ? "Generating…" : "Generate Spill Report"}
          </button>
        </div>

        {/* Area-wise report */}
        <div style={cardStyle}>
          <h3>Area-wise Spill Analysis</h3>
          <p style={{ color: "#475569", fontSize: 13 }}>
            Aggregate summary across all detected spills: count, total affected
            area, distribution, temporal trends, and impact summaries.
          </p>
          <button
            onClick={makeArea}
            disabled={busy !== ""}
            style={{ ...btnStyle, ...dangerStyle, opacity: busy !== "" ? 0.5 : 1 }}
          >
            {busy === "area" ? "Generating…" : "Generate Area Report"}
          </button>
        </div>
      </div>

      {error && <ErrorNote error={error} />}

      <h2 style={{ borderBottom: "2px solid #0369a1", paddingBottom: 6, color: "#0c4a6e" }}>
        Generated Reports ({reports.length})
      </h2>
      {reports.length === 0 ? (
        <p style={{ color: "#64748b" }}>No reports generated yet.</p>
      ) : (
        <table style={{ borderCollapse: "collapse", width: "100%", marginTop: 8 }}>
          <thead>
            <tr style={{ background: "#f1f5f9", textAlign: "left" }}>
              <th style={thStyle}>ID</th>
              <th style={thStyle}>Type</th>
              <th style={thStyle}>Title</th>
              <th style={thStyle}>Status</th>
              <th style={thStyle}>Created</th>
              <th style={thStyle}></th>
            </tr>
          </thead>
          <tbody>
            {reports.map((r) => (
              <tr key={r.id}>
                <td style={tdStyle}>{r.id}</td>
                <td style={tdStyle}>{r.report_type}</td>
                <td style={tdStyle}>{r.title}</td>
                <td style={tdStyle}>
                  <span
                    style={{
                      padding: "2px 8px",
                      borderRadius: 999,
                      color: "#fff",
                      fontSize: 12,
                      background: r.status === "GENERATED" ? "#16a34a" : "#dc2626",
                    }}
                  >
                    {r.status}
                  </span>
                </td>
                <td style={tdStyle}>{new Date(r.created_at).toLocaleString()}</td>
                <td style={tdStyle}>
                  <button onClick={() => openReport(r.id)} disabled={busy !== ""} style={btnStyle}>
                    {busy === String(r.id) ? "…" : "View"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function ReportStats({ payload }: { payload: ReportAdvanced }) {
  const sections = payload.report_sections ?? {};
  const scope = payload.area_scope;

  return (
    <div
      style={{
        border: "1px solid #e2e8f0",
        borderRadius: 8,
        padding: "1rem",
        margin: "0 0 1rem",
        background: "#f8fafc",
      }}
    >
      <div style={{ fontWeight: 600, color: "#0f172a" }}>
        {payload.title} <span style={{ color: "#64748b", fontWeight: 400 }}>(#{payload.report_id})</span>
      </div>
      <div style={{ fontSize: 13, color: "#475569", marginTop: 4 }}>
        {payload.report_type === "spill" ? (
          <>
            Spill #{sections.spill_id} — {sections.location} — affected area{" "}
            {formatArea(sections.estimated_affected_area_km2)} — confidence{" "}
            {sections.detection_confidence != null ? `${Math.round(Number(sections.detection_confidence) * 100)}%` : "n/a"}
          </>
        ) : (
          `${sections.number_of_detected_spills ?? 0} spills, total affected area ${formatArea(
            sections.total_affected_area_km2
          )}${scope ? ` (scope: ${scope.spill_count} spills)` : ""}`
        )}
      </div>
    </div>
  );
}

function formatArea(value: unknown): string {
  if (value === null || value === undefined) return "n/a";
  return `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })} km²`;
}

function ErrorNote({ error }: { error: string }) {
  return (
    <div
      style={{
        background: "#fef2f2",
        color: "#b91c1c",
        border: "1px solid #fecaca",
        borderRadius: 6,
        padding: "8px 12px",
        margin: "12px 0",
        fontSize: 13,
      }}
    >
      {error}
    </div>
  );
}

const btnStyle: React.CSSProperties = {
  border: "1px solid #cbd5e1",
  background: "#fff",
  borderRadius: 6,
  padding: "6px 12px",
  cursor: "pointer",
  fontSize: 13,
};
const dangerStyle: React.CSSProperties = {
  background: "#0369a1",
  color: "#fff",
  border: "none",
  padding: "8px 14px",
  marginTop: 8,
};
const cardStyle: React.CSSProperties = {
  border: "1px solid #e2e8f0",
  borderRadius: 8,
  padding: "1rem",
  flex: "1 1 280px",
  background: "#fff",
};
const selectStyle: React.CSSProperties = {
  width: "100%",
  padding: "6px 8px",
  borderRadius: 6,
  border: "1px solid #cbd5e1",
  margin: "8px 0",
};
const thStyle: React.CSSProperties = { border: "1px solid #cbd5e1", padding: "6px 8px" };
const tdStyle: React.CSSProperties = { border: "1px solid #cbd5e1", padding: "6px 8px", fontSize: 13 };
