import { useMemo } from "react";
import { CircleMarker, Polygon } from "react-leaflet";
import type { LatLngExpression, PathOptions } from "leaflet";
import type { SpillSummary, GeoJSONGeometry } from "../../types/spill";
import { severityColor } from "../../utils/format";

interface SpillLayerProps {
  spills: SpillSummary[];
  geometries: Record<number, GeoJSONGeometry | null | undefined>;
  selectedId?: number | null;
  onSelect: (id: number) => void;
}

function geometryToLatLngs(geom: GeoJSONGeometry): LatLngExpression[] | null {
  if (!geom || !geom.coordinates) return null;
  if (geom.type === "Polygon") {
    const ring = (geom.coordinates as number[][][])[0];
    if (!ring) return null;
    // GeoJSON order is [lng, lat]; Leaflet wants [lat, lng]
    return ring.map(([lng, lat]) => [lat, lng] as LatLngExpression);
  }
  return null;
}

function polygonOptions(severity?: string | null, selected?: boolean): PathOptions {
  const color = severityColor(severity);
  return {
    color,
    weight: selected ? 3 : 2,
    fillColor: color,
    fillOpacity: selected ? 0.45 : 0.25,
  };
}

export function SpillLayer({
  spills,
  geometries,
  selectedId,
  onSelect,
}: SpillLayerProps) {
  const layerItems = useMemo(
    () =>
      spills.map((spill) => {
        const latlngs = geometries[spill.id]
          ? geometryToLatLngs(geometries[spill.id]!)
          : null;
        return { spill, latlngs };
      }),
    [spills, geometries]
  );

  return (
    <>
      {layerItems.map(({ spill, latlngs }) => {
        const selected = selectedId === spill.id;
        const color = severityColor(spill.severity);

        if (latlngs && latlngs.length >= 3) {
          return (
            <Polygon
              key={`poly-${spill.id}`}
              positions={latlngs}
              pathOptions={polygonOptions(spill.severity, selected)}
              eventHandlers={{ click: () => onSelect(spill.id) }}
            />
          );
        }

        // Fallback: circle marker at centroid when no polygon available
        return (
          <CircleMarker
            key={`marker-${spill.id}`}
            center={[spill.latitude, spill.longitude] as LatLngExpression}
            radius={selected ? 11 : 8}
            pathOptions={{
              color,
              fillColor: color,
              fillOpacity: 0.6,
              weight: selected ? 3 : 1,
            }}
            eventHandlers={{ click: () => onSelect(spill.id) }}
          />
        );
      })}
    </>
  );
}
