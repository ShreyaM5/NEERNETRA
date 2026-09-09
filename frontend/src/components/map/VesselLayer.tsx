import { Marker, Polyline, Tooltip } from "react-leaflet";
import L from "leaflet";
import type { SpillIntelBundle } from "../../types/intel";
import type { VesselFinding } from "../../types/vessel";

interface VesselLayerProps {
  intel: SpillIntelBundle | null;
  selectedVessel: VesselFinding | null;
  onSelectVessel: (vessel: VesselFinding) => void;
}

function shortName(v: VesselFinding): string {
  const name = v.vessel_name ?? v.vessel_id;
  if (!name) return "VSL";
  return name.length > 7 ? `${name.slice(0, 6)}…` : name;
}

function vesselIcon(v: VesselFinding, selected: boolean): L.DivIcon {
  const flagged = v.flag_status !== "CLEAR";
  const color = flagged ? "#dc2626" : "#16a34a";
  const conf = v.confidence != null ? `${Math.round(v.confidence * 100)}%` : "?";
  return L.divIcon({
    className: "",
    iconSize: [46, 46],
    iconAnchor: [23, 23],
    html: `<div style="width:46px;height:46px;border-radius:50%;
        background:${color};color:#fff;cursor:pointer;
        display:flex;flex-direction:column;align-items:center;justify-content:center;
        font-family:system-ui,sans-serif;font-weight:700;line-height:1.15;
        border:${selected ? "3px solid #0f172a" : "2px solid #fff"};
        box-shadow:0 1px 6px rgba(0,0,0,0.45);">
        <span style="font-size:10px">${shortName(v)}</span>
        <span style="font-size:12px">${conf}</span>
      </div>`,
  });
}

/**
 * Renders observed vessels (with their confidence score) around the selected
 * spill. Flagged vessels are highlighted in red and linked to the spill by a
 * dashed "association" line so the spatial relationship - spread distance and
 * potential involvement - is visible directly on the map. Clicking a vessel
 * opens its details in the investigation panel.
 */
export function VesselLayer({ intel, selectedVessel, onSelectVessel }: VesselLayerProps) {
  const findings = intel?.vessel_intelligence?.findings ?? [];
  const spillLat = intel?.spill_detail?.latitude;
  const spillLng = intel?.spill_detail?.longitude;

  const withPosition = findings.filter(
    (f) => f.observed?.latitude != null && f.observed?.longitude != null
  );

  if (withPosition.length === 0) return null;

  return (
    <>
      {/* Association lines from the spill to flagged vessels */}
      {spillLat != null &&
        spillLng != null &&
        withPosition
          .filter((f) => f.flag_status !== "CLEAR")
          .map((f, i) => (
            <Polyline
              key={`line-${f.vessel_id ?? i}`}
              positions={[
                [spillLat, spillLng],
                [f.observed!.latitude!, f.observed!.longitude!],
              ]}
              pathOptions={{ color: "#dc2626", weight: 1.5, dashArray: "6 6", opacity: 0.75 }}
            />
          ))}

      {withPosition.map((f, i) => (
        <Marker
          key={`${f.vessel_id ?? "vessel"}-${i}`}
          position={[f.observed!.latitude!, f.observed!.longitude!]}
          icon={vesselIcon(f, selectedVessel === f)}
          eventHandlers={{ click: () => onSelectVessel(f) }}
        >
          <Tooltip direction="top" offset={[0, -24]}>
            <strong>{f.vessel_name ?? f.vessel_id ?? "Unidentified vessel"}</strong>
            <br />
            Flag: {f.flag_status.replace(/_/g, " ")}
            <br />
            Confidence:{" "}
            {f.confidence != null ? `${Math.round(f.confidence * 100)}%` : "n/a"}
            {f.distance_from_spill_km != null && (
              <>
                <br />
                Distance from spill: {f.distance_from_spill_km} km
              </>
            )}
          </Tooltip>
        </Marker>
      ))}
    </>
  );
}