import { useCallback, useEffect, useState } from "react";
import type {
  GeoJSONGeometry,
  SpillDetail,
  SpillSummary,
} from "../types/spill";
import { fetchSpillDetail, fetchSpills } from "../services/mapService";

interface UseSpillsResult {
  spills: SpillSummary[];
  geometries: Record<number, GeoJSONGeometry | null | undefined>;
  selected: SpillDetail | null;
  loading: boolean;
  error: string | null;
  selectSpill: (id: number) => void;
  clearSelection: () => void;
  refresh: () => void;
}

export function useSpills(): UseSpillsResult {
  const [spills, setSpills] = useState<SpillSummary[]>([]);
  const [geometries, setGeometries] = useState<
    Record<number, GeoJSONGeometry | null | undefined>
  >({});
  const [selected, setSelected] = useState<SpillDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(() => {
    setLoading(true);
    setError(null);
    fetchSpills()
      .then((res) => {
        setSpills(res.spills);
        // Fetch geometries for all spills so polygons can be rendered.
        return Promise.all(
          res.spills.map((s) =>
            fetchSpillDetail(s.id)
              .then((d) => ({ id: s.id, geometry: d.geometry ?? null }))
              .catch(() => ({ id: s.id, geometry: null }))
          )
        );
      })
      .then((geoEntries) => {
        const map: Record<number, GeoJSONGeometry | null | undefined> = {};
        geoEntries.forEach((e) => (map[e.id] = e.geometry));
        setGeometries(map);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const selectSpill = useCallback((id: number) => {
    setSelected(null);
    fetchSpillDetail(id)
      .then(setSelected)
      .catch((err) => setError(err.message));
  }, []);

  const clearSelection = useCallback(() => setSelected(null), []);

  return {
    spills,
    geometries,
    selected,
    loading,
    error,
    selectSpill,
    clearSelection,
    refresh,
  };
}
