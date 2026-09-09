import { useCallback, useEffect, useState } from "react";
import type { SpillIntelBundle } from "../types/intel";
import { fetchSpillIntel } from "../services/mapService";

interface UseSpillIntelResult {
  intel: SpillIntelBundle | null;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

/**
 * Fetches the consolidated intelligence bundle for a selected spill.
 *
 * The bundle (impact + dark-vessel intelligence + cause analysis) is assembled
 * server-side by the intel service, so this hook remains a thin consumer and
 * does not duplicate cross-module orchestration.
 */
export function useSpillIntel(spillId: number | null): UseSpillIntelResult {
  const [intel, setIntel] = useState<SpillIntelBundle | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    (id: number | null) => {
      if (id == null) {
        setIntel(null);
        setLoading(false);
        setError(null);
        return;
      }
      setLoading(true);
      setError(null);
      fetchSpillIntel(id)
        .then((data) => setIntel(data))
        .catch((err) => setError(err.message))
        .finally(() => setLoading(false));
    },
    []
  );

  useEffect(() => {
    setIntel(null);
    load(spillId);
  }, [spillId, load]);

  const refresh = useCallback(() => load(spillId), [spillId, load]);

  return { intel, loading, error, refresh };
}
