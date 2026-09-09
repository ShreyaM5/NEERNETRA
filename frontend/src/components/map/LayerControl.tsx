import { BASE_LAYERS, type BaseLayerKey } from "./baseLayers";

export type { BaseLayerKey };

interface LayerControlProps {
  baseLayer: BaseLayerKey;
  onBaseLayerChange: (key: BaseLayerKey) => void;
  showSpills: boolean;
  onShowSpillsChange: (show: boolean) => void;
  showVessels: boolean;
  onShowVesselsChange: (show: boolean) => void;
  showFlow: boolean;
  onShowFlowChange: (show: boolean) => void;
}

export function LayerControl({
  baseLayer,
  onBaseLayerChange,
  showSpills,
  onShowSpillsChange,
  showVessels,
  onShowVesselsChange,
  showFlow,
  onShowFlowChange,
}: LayerControlProps) {
  return (
    <div
      style={{
        position: "absolute",
        top: 10,
        right: 10,
        zIndex: 1000,
        background: "#ffffff",
        border: "1px solid #e2e8f0",
        borderRadius: 8,
        padding: "10px 12px",
        boxShadow: "0 2px 8px rgba(0,0,0,0.15)",
        fontFamily: "system-ui, sans-serif",
        fontSize: 13,
        minWidth: 170,
      }}
    >
      <strong style={{ display: "block", marginBottom: 8 }}>Map Layers</strong>
      <div style={{ marginBottom: 4 }}>Basemap:</div>
      <div style={{ display: "flex", flexDirection: "column", gap: 4, marginBottom: 10 }}>
        {BASE_LAYERS.map((layer) => (
          <label key={layer.key} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <input
              type="radio"
              name="basemap"
              checked={baseLayer === layer.key}
              onChange={() => onBaseLayerChange(layer.key)}
            />
            {layer.label}
          </label>
        ))}
      </div>
      <label style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
        <input
          type="checkbox"
          checked={showSpills}
          onChange={(e) => onShowSpillsChange(e.target.checked)}
        />
        Show spills
      </label>
      <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <input
          type="checkbox"
          checked={showVessels}
          onChange={(e) => onShowVesselsChange(e.target.checked)}
        />
        Show vessels
      </label>
      <label
        style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 6 }}
        title="Representative monsoon winds & surface currents (modelled)"
      >
        <input
          type="checkbox"
          checked={showFlow}
          onChange={(e) => onShowFlowChange(e.target.checked)}
        />
        Wind &amp; currents <span style={{ opacity: 0.6 }}>(modelled)</span>
      </label>
    </div>
  );
}
