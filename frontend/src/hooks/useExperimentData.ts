import { useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type {
  HealthResponse,
  ResistancePatternsResponse,
  SensitivityResponse,
} from "../types/api.generated";

export interface ExperimentDataState {
  health: HealthResponse | null;
  metadata: Record<string, any> | null;
  metrics: Record<string, any> | null;
  calibration: Record<string, any> | null;
  sensitivity: SensitivityResponse | null;
  patterns: ResistancePatternsResponse | null;
  loading: boolean;
  error: string | null;
  artifactsReady: boolean;
}

export function useExperimentData(): ExperimentDataState {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [metadata, setMetadata] = useState<Record<string, any> | null>(null);
  const [metrics, setMetrics] = useState<Record<string, any> | null>(null);
  const [calibration, setCalibration] = useState<Record<string, any> | null>(null);
  const [sensitivity, setSensitivity] = useState<SensitivityResponse | null>(null);
  const [patterns, setPatterns] = useState<ResistancePatternsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      apiClient.getHealth(),
      apiClient.getMetadata(),
      apiClient.getMetrics(),
      apiClient.getCalibration(),
      apiClient.getSensitivity(),
      apiClient.getPatterns(),
    ])
      .then(([h, md, mt, cal, sens, pat]) => {
        if (cancelled) return;
        setHealth(h);
        setMetadata(md.metadata ?? null);
        setMetrics(mt.metrics ?? null);
        setCalibration(cal.calibration ?? null);
        setSensitivity(sens);
        setPatterns(pat);
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const artifactsReady = Boolean(health?.artifacts_ready && metrics && calibration);

  return {
    health,
    metadata,
    metrics,
    calibration,
    sensitivity,
    patterns,
    loading,
    error,
    artifactsReady,
  };
}
