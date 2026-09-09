import { useEffect, useMemo, useState } from "react";
import { MapContainer, TileLayer, useMap } from "react-leaflet";
import L from "leaflet";
import { useSpills } from "../../hooks/useSpills";
import { useSpillIntel } from "../../hooks/useSpillIntel";
import { SpillLayer } from "./SpillLayer";
import { VesselLayer } from "./VesselLayer";
import { FlowOverlay } from "./FlowLayer";
import { LayerControl, type BaseLayerKey } from "./LayerControl";
import { BASE_LAYERS, getBaseLayer } from "./baseLayers";
import { generateAreaReport } from "../../services/reportService";
import { API_BASE } from "../../services/apiBase";
import type { VesselFinding } from "../../types/vessel";
import { InvestigationPanel } from "../investigation/InvestigationPanel";
import { InvestigationGuide } from "../investigation/InvestigationGuide";
import { RAIL_BG, RAIL_WIDTH } from "../investigation/Shared";

const DEFAULT_CENTER: [number, number] = [18, 74];
const DEFAULT_ZOOM = 4;

interface FitBoundsProps {
  spills: { latitude: number; longitude: number }[];
  selected: { latitude: number; longitude: number } | null;
}

function FitBounds({ spills, selected }: FitBoundsProps) {
  const map = useMap();

  useEffect(() => {
    if (selected) {
      map.flyTo([selected.latitude, selected.longitude], 8, { duration: 0.6 });
      return;
    }
    if (spills.length === 0) return;
    const bounds = L.latLngBounds(
      spills.map((s) => [s.latitude, s.longitude] as [number, number])
    );
    map.flyToBounds(bounds, { padding: [40, 40] });
  }, [spills, selected, map]);

  return null;
}

export function MapView() {
  const { spills, geometries, selected, loading, error, selectSpill, clearSelection } =
    useSpills();
  const { intel, loading: intelLoading, error: intelError } = useSpillIntel(selected?.id ?? null);
  const [selectedVessel, setSelectedVessel] = useState<VesselFinding | null>(null);
  const [baseLayer, setBaseLayer] = useState<BaseLayerKey>(() =>
    BASE_LAYERS.some((l) => l.key === "mapbox-satellite") ? "mapbox-satellite" : "satellite"
  );
  const [showSpills, setShowSpills] = useState(true);
  const [showVessels, setShowVessels] = useState(true);
  const [showFlow, setShowFlow] = useState(true);
  const [areaReport, setAreaReport] = useState<
    | { status: "idle" | "generating" }
    | { status: "done"; htmlUrl: string }
    | { status: "error"; message: string }
  >({ status: "idle" });

  // A changed spill clears the vessel-selection highlight.
  useEffect(() => {
    setSelectedVessel(null);
  }, [selected?.id]);

  const base = useMemo(() => getBaseLayer(baseLayer), [baseLayer]);

  const handleAreaReport = () => {
    setAreaReport({ status: "generating" });
    generateAreaReport()
      .then((res) => setAreaReport({ status: "done", htmlUrl: `${API_BASE}/api/reports/${res.report_id}/html` }))
      .catch((err) => setAreaReport({ status: "error", message: err.message }));
  };

  return (
    <div
      style={{
        display: "flex",
        height: "100%",
        width: "100%",
        background: RAIL_BG,
        fontFamily: "system-ui, sans-serif",
      }}
    >
      {/* Investigation rail - left side */}
      <aside
        style={{
          width: RAIL_WIDTH,
          minWidth: RAIL_WIDTH,
          height: "100%",
          display: "flex",
          flexDirection: "column",
          borderRight: "1px solid #e2e8f0",
          background: RAIL_BG,
        }}
      >
        {/* Spill selector - always available so a spill can be chosen directly */}
        <div
          style={{
            padding: "10px 14px",
            borderBottom: "1px solid #e2e8f0",
            background: "#ffffff",
          }}
        >
          <div
            style={{
              fontSize: 11,
              textTransform: "uppercase",
              letterSpacing: 0.5,
              color: "#94a3b8",
              marginBottom: 6,
            }}
          >
            Select a detected spill
          </div>
          <select
            value={selected?.id ?? ""}
            onChange={(e) => {
              if (e.target.value !== "") {
                setSelectedVessel(null);
                selectSpill(Number(e.target.value));
              }
            }}
            style={{
              width: "100%",
              padding: "7px 8px",
              borderRadius: 6,
              border: "1px solid #cbd5e1",
              fontSize: 13,
              background: "#fff",
            }}
          >
            <option value="">Choose a spill…</option>
            {spills.map((s) => (
              <option key={s.id} value={s.id}>
                #{s.id} — {s.name ?? `Spill ${s.id}`}
              </option>
            ))}
          </select>
          <div style={{ fontSize: 11, color: "#94a3b8", marginTop: 6 }}>
            or click a spill or vessel on the map
          </div>
        </div>

        {/* Rail content */}
        <div style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
          {selected ? (
            <InvestigationPanel
              detail={selected}
              intel={intel}
              intelLoading={intelLoading}
              intelError={intelError}
              selectedVessel={selectedVessel}
              onClearVessel={() => setSelectedVessel(null)}
              onClose={clearSelection}
            />
          ) : (
            <InvestigationGuide spillCount={spills.length} />
          )}
        </div>
      </aside>

      {/* Map region - primary entry point */}
      <div style={{ flex: 1, position: "relative", minWidth: 0 }}>
        <MapContainer
          center={DEFAULT_CENTER}
          zoom={DEFAULT_ZOOM}
          zoomControl={true}
          style={{ width: "100%", height: "100%" }}
        >
          <TileLayer url={base.url} attribution={base.attribution} />
          {showSpills && (
            <SpillLayer
              spills={spills}
              geometries={geometries}
              selectedId={selected?.id}
              onSelect={(id) => {
                setSelectedVessel(null);
                selectSpill(id);
              }}
            />
          )}
          {showVessels && (
            <VesselLayer
              intel={intel}
              selectedVessel={selectedVessel}
              onSelectVessel={setSelectedVessel}
            />
          )}
          <FlowOverlay enabled={showFlow} />
          <FitBounds spills={spills} selected={selected} />
        </MapContainer>

        <LayerControl
          baseLayer={baseLayer}
          onBaseLayerChange={setBaseLayer}
          showSpills={showSpills}
          onShowSpillsChange={setShowSpills}
          showVessels={showVessels}
          onShowVesselsChange={setShowVessels}
          showFlow={showFlow}
          onShowFlowChange={setShowFlow}
        />

        {/* Area-wise report action (aggregates multiple spills) */}
        <div
          style={{
            position: "absolute",
            bottom: 10,
            right: 10,
            zIndex: 1000,
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-end",
            gap: 6,
          }}
        >
          <button
            onClick={handleAreaReport}
            disabled={areaReport.status === "generating"}
            style={{
              border: "none",
              borderRadius: 6,
              padding: "8px 14px",
              cursor: "pointer",
              fontSize: 12.5,
              fontWeight: 600,
              background: "#0369a1",
              color: "#fff",
              boxShadow: "0 2px 8px rgba(0,0,0,0.25)",
              opacity: areaReport.status === "generating" ? 0.6 : 1,
            }}
          >
            {areaReport.status === "generating" ? "Generating…" : "Generate Area Report"}
          </button>
          {areaReport.status === "done" && (
            <div
              style={{
                background: "#fff",
                border: "1px solid #e2e8f0",
                borderRadius: 6,
                padding: "6px 10px",
                fontSize: 12,
              }}
            >
              Area report generated.{" "}
              <a href={areaReport.htmlUrl} target="_blank" rel="noreferrer" style={{ color: "#0369a1" }}>
                Open HTML ↗
              </a>
            </div>
          )}
          {areaReport.status === "error" && (
            <div
              style={{
                background: "#fef2f2",
                color: "#b91c1c",
                border: "1px solid #fecaca",
                borderRadius: 6,
                padding: "6px 10px",
                fontSize: 12,
              }}
            >
              {areaReport.message}
            </div>
          )}
        </div>

        {/* Flow legend - modelled monsoon wind & currents */}
        {showFlow && (
          <div
            style={{
              position: "absolute",
              top: 10,
              left: 50,
              zIndex: 1000,
              background: "rgba(255,255,255,0.92)",
              border: "1px solid #e2e8f0",
              borderRadius: 6,
              padding: "6px 10px",
              fontSize: 11.5,
              color: "#334155",
              fontFamily: "system-ui, sans-serif",
              lineHeight: 1.5,
            }}
          >
            <div style={{ fontWeight: 600, marginBottom: 2 }}>Wind &amp; currents</div>
            <div>
              <span
                style={{
                  display: "inline-block",
                  width: 14,
                  height: 3,
                  borderRadius: 2,
                  background: "hsla(52, 95%, 58%, 0.9)",
                  marginRight: 6,
                  verticalAlign: "middle",
                }}
              />
              Wind (modelled) — longer stroke = stronger
            </div>
            <div>
              <span
                style={{
                  display: "inline-block",
                  width: 14,
                  height: 3,
                  borderRadius: 2,
                  background: "hsla(196, 92%, 64%, 0.9)",
                  marginRight: 6,
                  verticalAlign: "middle",
                }}
              />
              Current (modelled)
            </div>
            <div style={{ opacity: 0.65 }}>Representative SW-monsoon circulation</div>
          </div>
        )}

        {loading && (
          <div
            style={{
              position: "absolute",
              bottom: 10,
              left: 10,
              zIndex: 1000,
              background: "rgba(255,255,255,0.9)",
              border: "1px solid #e2e8f0",
              borderRadius: 6,
              padding: "6px 12px",
              fontSize: 12.5,
            }}
          >
            Loading spills…
          </div>
        )}

        {error && (
          <div
            style={{
              position: "absolute",
              bottom: 10,
              left: 10,
              zIndex: 1000,
              background: "#fef2f2",
              color: "#b91c1c",
              border: "1px solid #fecaca",
              borderRadius: 6,
              padding: "6px 12px",
              fontSize: 12.5,
            }}
          >
            Error loading spills: {error}
          </div>
        )}
      </div>
    </div>
  );
}