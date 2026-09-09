import { useEffect, useState } from "react";
import { MapView } from "./components/map/MapView";
import { ReportsPanel } from "./components/reports/ReportsPanel";
import { fetchSpills } from "./services/mapService";
import { HEADER_HEIGHT } from "./components/investigation/Shared";

type View = "map" | "reports";

export default function App() {
  const [view, setView] = useState<View>("map");
  const [spillOptions, setSpillOptions] = useState<{ id: number; name?: string | null }[]>([]);

  useEffect(() => {
    fetchSpills()
      .then((res) => setSpillOptions(res.spills.map((s) => ({ id: s.id, name: s.name }))))
      .catch(() => {});
  }, []);

  return (
    <div
      style={{
        fontFamily: "system-ui, sans-serif",
        height: "100vh",
        display: "flex",
        flexDirection: "column",
        background: "#f8fafc",
      }}
    >
      {/* Persistent header */}
      <header
        style={{
          height: HEADER_HEIGHT,
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 18px",
          background: "rgba(8, 28, 46, 0.96)",
          color: "#fff",
          boxShadow: "0 2px 8px rgba(0,0,0,0.25)",
          zIndex: 3000,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 20 }}>🌊</span>
          <div>
            <div style={{ fontWeight: 700, fontSize: 15, letterSpacing: 0.4 }}>
              NEERNETRA
            </div>
            <div style={{ fontSize: 11, color: "#93c5fd" }}>
              India Maritime Oil Spill Intelligence
            </div>
          </div>
        </div>

        <nav style={{ display: "flex", gap: 4 }}>
          {(["map", "reports"] as View[]).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              style={{
                border: "none",
                borderRadius: 6,
                padding: "8px 16px",
                cursor: "pointer",
                fontSize: 13,
                fontWeight: 600,
                background: view === v ? "#0369a1" : "transparent",
                color: view === v ? "#fff" : "#cbd5e1",
              }}
            >
              {v === "map" ? "Investigation Map" : "Reports"}
            </button>
          ))}
        </nav>
      </header>

      {/* Content */}
      <div style={{ flex: 1, minHeight: 0, minWidth: 0 }}>
        {view === "map" ? (
          <MapView />
        ) : (
          <div style={{ height: "100%", overflowY: "auto" }}>
            <ReportsPanel spillOptions={spillOptions} />
          </div>
        )}
      </div>
    </div>
  );
}