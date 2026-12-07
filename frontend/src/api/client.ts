import type {
  CalibrationResponse,
  HealthResponse,
  MetricsResponse,
  PredictionsPageResponse,
  ReadinessResponse,
  ResistancePatternsResponse,
  RunMetadataResponse,
  SampleEvidenceReportResponse,
  SensitivityResponse,
} from "../types/api.generated";
import { API_CONFIG } from "./config";

async function fetchJson<T>(path: string): Promise<T> {
  const resp = await fetch(`${API_CONFIG.baseUrl}${path}`);
  if (!resp.ok) {
    throw new Error(`API ${resp.status}: ${resp.statusText}`);
  }
  return (await resp.json()) as T;
}

export const apiClient = {
  getHealth: () => fetchJson<HealthResponse>("/api/health"),
  getReady: () => fetchJson<ReadinessResponse>("/api/ready"),
  getMetadata: () => fetchJson<RunMetadataResponse>("/api/runs/latest/metadata"),
  getMetrics: () => fetchJson<MetricsResponse>("/api/runs/latest/metrics"),
  getCalibration: () => fetchJson<CalibrationResponse>("/api/runs/latest/calibration"),
  getSensitivity: () => fetchJson<SensitivityResponse>("/api/runs/latest/sensitivity"),
  getPatterns: () => fetchJson<ResistancePatternsResponse>("/api/runs/latest/patterns"),
  getPredictions: (params: {
    split?: string;
    review_reason?: string;
    comp_rf_vs_ast?: string;
    comp_marker_vs_ast?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }) => {
    const q = new URLSearchParams();
    if (params.split) q.set("split", params.split);
    if (params.review_reason) q.set("review_reason", params.review_reason);
    if (params.comp_rf_vs_ast) q.set("comp_rf_vs_ast", params.comp_rf_vs_ast);
    if (params.comp_marker_vs_ast) q.set("comp_marker_vs_ast", params.comp_marker_vs_ast);
    if (params.search) q.set("search", params.search);
    if (params.limit !== undefined) q.set("limit", String(params.limit));
    if (params.offset !== undefined) q.set("offset", String(params.offset));
    return fetchJson<PredictionsPageResponse>(`/api/runs/latest/predictions?${q.toString()}`);
  },
  getSampleReport: (bioSampleId: string, assemblyId?: string) => {
    const q = assemblyId ? `?assembly_id=${encodeURIComponent(assemblyId)}` : "";
    return fetchJson<SampleEvidenceReportResponse>(
      `/api/runs/latest/samples/${encodeURIComponent(bioSampleId)}${q}`,
    );
  },
};
