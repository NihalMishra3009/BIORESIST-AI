import React, { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { apiClient } from "../api/client";
import type { PredictionSummaryRow } from "../types/api.generated";
import { ExpandableDetails } from "../components/ui/ExpandableDetails";
import { InfoTooltip } from "../components/ui/InfoTooltip";
import { ScientificChart } from "../components/ui/ScientificChart";
import { SectionHeader } from "../components/ui/SectionHeader";
import { StatusBadge } from "../components/ui/StatusBadge";

interface ReliabilityAuditModuleProps {
  metrics: Record<string, any>;
  calibration: Record<string, any>;
  initialMarkerFilter?: string | null;
  onSelectSample: (bioSampleId: string) => void;
}

const SPLIT_LABELS: Record<string, string> = {
  test_lineage_disjoint: "Lineage-Disjoint Test (Primary)",
  val_calibration: "Validation / Calibration",
  unknown_lineage_audit: "Unknown-Lineage Audit (Secondary)",
  all: "All Evaluated Splits",
};

export const ReliabilityAuditModule: React.FC<ReliabilityAuditModuleProps> = ({
  metrics,
  calibration,
  initialMarkerFilter,
  onSelectSample,
}) => {
  const [reason, setReason] = useState<string>("any");
  const [split, setSplit] = useState<string>("test_lineage_disjoint");
  const [markerFilter, setMarkerFilter] = useState<string>(initialMarkerFilter ?? "");
  const [queueRows, setQueueRows] = useState<PredictionSummaryRow[]>([]);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    if (initialMarkerFilter) {
      setMarkerFilter(initialMarkerFilter);
      setReason("");
    }
  }, [initialMarkerFilter]);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getPredictions({
        split,
        review_reason: reason || undefined,
        comp_marker_vs_ast: markerFilter || undefined,
        limit: 40,
      })
      .then((res) => {
        if (cancelled) return;
        setQueueRows(res.items);
        setTotal(res.total_matching);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [split, reason, markerFilter]);

  // Keep statistical charts and audit validation locked to the selected split (fallback to test_lineage_disjoint only when Queue filter == 'all')
  const evalSplit = split === "all" ? "test_lineage_disjoint" : split;
  const evalSplitLabel = SPLIT_LABELS[evalSplit] ?? evalSplit;
  const evalN = metrics.metrics_by_split?.[evalSplit]?.random_forest?.n ?? "";

  const rfDiag = ((calibration.reliability_diagrams?.[evalSplit]?.rf_calibrated ?? []) as Array<{
    mean_predicted_prob: number | null;
    fraction_positive: number | null;
    count: number;
  }>).filter((b) => b.mean_predicted_prob !== null && b.fraction_positive !== null);

  const lrDiag = ((calibration.reliability_diagrams?.[evalSplit]?.lr_calibrated ?? []) as Array<{
    mean_predicted_prob: number | null;
    fraction_positive: number | null;
    count: number;
  }>).filter((b) => b.mean_predicted_prob !== null && b.fraction_positive !== null);

  const auditRf = metrics.audit_validation?.[evalSplit]?.random_forest ?? {};
  const auditLr = metrics.audit_validation?.[evalSplit]?.logistic_regression ?? {};
  const thresholds = calibration.frozen_thresholds ?? {};

  const toPoints = (pts: typeof rfDiag) =>
    pts
      .map(
        (p) =>
          `${(p.mean_predicted_prob! * 220 + 40).toFixed(1)},${(220 - p.fraction_positive! * 190).toFixed(1)}`,
      )
      .join(" ");

  return (
    <div className="space-y-8 animate-fade-in">
      <SectionHeader
        eyebrow="Evaluation · Reliability Audit"
        title="Calibration, Flag Validation & Review Queue"
        description="Audits Probability Uncertainty, Outside Training Distribution (OOD) profiles, and Data-Quality concerns separately, and validates whether flagged isolates concentrate prediction errors."
        rightSlot={
          <div className="flex flex-col items-end gap-1">
            <label htmlFor="rel-split-select" className="text-[10px] uppercase tracking-wider text-[#94A3B8]">
              Active Audit Dataset
            </label>
            <select
              id="rel-split-select"
              aria-label="Queue split"
              value={split}
              onChange={(e) => setSplit(e.target.value)}
              className="rounded-xl border border-[#35D6C5]/35 bg-[#111C2E] px-3.5 py-2 text-xs font-medium text-[#F2F5F7] focus:border-[#35D6C5] focus:outline-none"
            >
              <option value="test_lineage_disjoint">Lineage-Disjoint Test (Primary)</option>
              <option value="unknown_lineage_audit">Unknown-Lineage Audit (Secondary)</option>
              <option value="val_calibration">Validation / Calibration</option>
              <option value="all">Queue Only: All Splits</option>
            </select>
          </div>
        }
      />

      {/* Active Context Banner */}
      <div className="rounded-xl border border-[#35D6C5]/30 bg-[#111C2E] px-5 py-3.5 text-xs text-[#94A3B8]">
        <strong className="text-[#F2F5F7]">
          Statistical Audit Context: {evalSplitLabel}{evalN ? ` (n=${evalN})` : ""}
        </strong>
        {split === "all" && " · Review Queue table below spans all 10,092 cohort isolates."}
        <span className="block mt-1">
          A <strong className="text-[#F2F5F7]">Reliable prediction</strong> badge means no reliability flag fired — it does not guarantee clinical accuracy. A <strong className="text-[#F2F5F7]">Data-quality concern</strong> highlights missing metadata (such as a missing quantitative MIC) or assembly metrics for review; missing MIC does not automatically indicate an incorrect AST result.
        </span>
      </div>

      {/* 3 Independent Review Categories */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-4 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="font-semibold text-[#F2F5F7] flex items-center">
              1. Probability Uncertainty
              <InfoTooltip termKey="Calibration" showDetail />
            </span>
            <StatusBadge variant="needs_review">Needs review</StatusBadge>
          </div>
          <p className="text-[#94A3B8] leading-relaxed">
            Calibrated probability falls within the validation-frozen uncertain zone near the decision cutoff.
          </p>
        </div>

        <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-4 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="font-semibold text-[#F2F5F7] flex items-center">
              2. Outside Training Distribution (OOD)
              <InfoTooltip termKey="OOD" showDetail />
            </span>
            <StatusBadge variant="ood">Outside training distribution</StatusBadge>
          </div>
          <p className="text-[#94A3B8] leading-relaxed">
            Genomic AMR profile differs substantially from the training distribution (nearest-neighbor L1 distance or rare tet marker).
          </p>
        </div>

        <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-4 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="font-semibold text-[#F2F5F7] flex items-center">
              3. Data-Quality Concerns
              <InfoTooltip termKey="Review Flag" showDetail />
            </span>
            <StatusBadge variant="data_quality">Data-quality concern</StatusBadge>
          </div>
          <p className="text-[#94A3B8] leading-relaxed">
            Relevant AST or assembly metadata requires review (missing MIC, legacy fallback label, &gt;300 contigs, low N50, or CheckM warning).
          </p>
        </div>
      </div>

      {/* Technical Frozen Thresholds tucked in ExpandableDetails */}
      <ExpandableDetails
        title="Validation-Frozen Thresholds & Calibration Details"
        subtitle="Selected strictly on val_calibration before test evaluation"
      >
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs font-mono text-[#94A3B8]">
          <div>
            <div className="font-sans font-semibold text-[#F2F5F7] mb-1">Logistic Regression (Platt)</div>
            <div>Decision τ = {thresholds.logistic_regression?.decision_threshold}</div>
            <div>
              Uncertain = [{thresholds.logistic_regression?.uncertainty_low}, {thresholds.logistic_regression?.uncertainty_high}]
            </div>
          </div>
          <div>
            <div className="font-sans font-semibold text-[#F2F5F7] mb-1">Random Forest (Isotonic)</div>
            <div>Decision τ = {thresholds.random_forest?.decision_threshold}</div>
            <div>
              Uncertain = [{thresholds.random_forest?.uncertainty_low}, {thresholds.random_forest?.uncertainty_high}]
            </div>
          </div>
          <div>
            <div className="font-sans font-semibold text-[#F2F5F7] mb-1">Genomic OOD Envelope</div>
            <div>L1 Distance ≥ {thresholds.ood?.ood_l1_distance_threshold ?? 8} genes</div>
            <div>Rare tet marker &lt; {thresholds.ood?.rare_tet_marker_min_train_count ?? 3} Train isolates</div>
          </div>
        </div>
      </ExpandableDetails>

      {/* Primary Visuals Synchronized to `evalSplit` */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5">
          <ScientificChart
            title={`Calibration Reliability Diagram — ${evalSplitLabel}`}
            subtitle={`10 uniform probability bins${evalN ? ` (n=${evalN})` : ""}.`}
            legend={
              <div className="flex gap-3 text-[11px] text-[#94A3B8]">
                <span className="flex items-center gap-1"><span className="h-0.5 w-3 bg-[#B7F34A] inline-block" /> RF</span>
                <span className="flex items-center gap-1"><span className="h-0.5 w-3 bg-[#35D6C5] inline-block" /> LR</span>
              </div>
            }
          >
            <svg viewBox="0 0 290 250" className="w-full max-w-xs mx-auto">
              <line x1="40" y1="220" x2="260" y2="220" stroke="#475569" strokeWidth="1" />
              <line x1="40" y1="30" x2="40" y2="220" stroke="#475569" strokeWidth="1" />
              <line x1="40" y1="220" x2="260" y2="30" stroke="#64748b" strokeDasharray="4 4" strokeWidth="1" />
              {rfDiag.length > 1 && (
                <polyline fill="none" stroke="#B7F34A" strokeWidth="2.5" points={toPoints(rfDiag)} />
              )}
              {lrDiag.length > 1 && (
                <polyline fill="none" stroke="#35D6C5" strokeWidth="2" points={toPoints(lrDiag)} />
              )}
              <text x="115" y="242" fontSize="10" fill="#94A3B8">Mean Predicted P</text>
              <text x="14" y="150" fontSize="10" fill="#94A3B8" transform="rotate(-90 14 150)">
                Observed Resistant
              </text>
            </svg>
          </ScientificChart>
        </div>

        <div className="lg:col-span-7">
          <ScientificChart
            title={`Flagged vs. Unflagged Error Rates — ${evalSplitLabel}`}
            subtitle="One-sided Fisher exact test evaluating whether errors concentrate in flagged isolates."
            detailsTitle="View Logistic Regression Audit Validation"
            detailsContent={
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                {["flag_prob_uncertain", "flag_ood_genomic", "flag_data_quality", "flag_any_review"].map((k) => {
                  const r = auditLr[k];
                  return r ? (
                    <div key={k} className="rounded-lg bg-[#0B1220] p-2.5 border border-white/10">
                      <div className="text-[10px] text-[#94A3B8]">{k.replace("flag_", "")}</div>
                      <div className="mt-1 text-[#35D6C5]">
                        {r.errors_flagged}/{r.n_flagged} ({(r.error_rate_flagged * 100).toFixed(1)}%)
                      </div>
                      <div className="text-[10px] text-[#94A3B8]">p={r.fisher_one_sided_p}</div>
                    </div>
                  ) : null;
                })}
              </div>
            }
          >
            <div className="space-y-3">
              {[
                ["flag_prob_uncertain", "1. Probability Uncertainty"],
                ["flag_ood_genomic", "2. Outside Training Distribution"],
                ["flag_data_quality", "3. Data-Quality Concern"],
                ["flag_any_review", "Combined Any Review Flag"],
              ].map(([k, label]) => {
                const rRf = auditRf[k];
                if (!rRf) return null;
                return (
                  <div key={k} className="rounded-lg bg-[#0B1220] border border-white/[0.08] p-3 text-xs space-y-1.5">
                    <div className="flex flex-wrap justify-between gap-2">
                      <span className="font-medium text-[#F2F5F7]">{label}</span>
                      <span className="font-mono text-[11px] text-[#35D6C5]">p = {rRf.fisher_one_sided_p}</span>
                    </div>
                    <div className="flex justify-between font-mono text-[11px] text-[#94A3B8]">
                      <span>
                        Flagged: <strong className="text-amber-300">{rRf.errors_flagged}/{rRf.n_flagged} ({(rRf.error_rate_flagged * 100).toFixed(1)}%)</strong>
                      </span>
                      <span>
                        Unflagged: <strong className="text-[#F2F5F7]">{rRf.errors_unflagged}/{rRf.n_unflagged} ({(rRf.error_rate_unflagged * 100).toFixed(1)}%)</strong>
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </ScientificChart>
        </div>
      </div>

      {/* Interactive Review Queue */}
      <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] overflow-hidden">
        <div className="p-5 border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-[#F2F5F7]">
              Review Queue ({total.toLocaleString()} matching isolates)
            </h3>
            <p className="text-xs text-[#94A3B8]">
              Open any isolate in Sample Analysis to examine its AST reference, SHAP drivers, and warning details.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <select
              aria-label="Review reason filter"
              value={reason}
              onChange={(e) => {
                setReason(e.target.value);
                setMarkerFilter("");
              }}
              className="rounded-xl border border-white/[0.08] bg-[#0B1220] px-3 py-1.5 text-[#F2F5F7]"
            >
              <option value="any">Any Review Flag</option>
              <option value="prob_uncertain">1. Probability Uncertainty</option>
              <option value="ood_genomic">2. Outside Training Distribution</option>
              <option value="data_quality">3. Data-Quality Concern</option>
              <option value="unknown_lineage">Unknown Lineage</option>
              <option value="">All Isolates</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-[#172438]/50 text-[#94A3B8] border-b border-white/[0.08]">
              <tr>
                <th className="p-3.5">BioSample ID</th>
                <th className="p-3.5">Lab AST</th>
                <th className="p-3.5">RF Cal Prob</th>
                <th className="p-3.5">Status Classification</th>
                <th className="p-3.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.05]">
              {queueRows.map((r) => (
                <tr key={`${r.BioSample_ID}-${r.assembly_ID}`}>
                  <td className="p-3.5 font-mono font-semibold text-[#F2F5F7]">{r.BioSample_ID}</td>
                  <td className="p-3.5 font-mono text-[#94A3B8]">{r.harmonized_label}</td>
                  <td className="p-3.5 font-mono text-[#35D6C5]">{(r.p_cal_rf * 100).toFixed(1)}%</td>
                  <td className="p-3.5">
                    <div className="flex flex-wrap gap-1.5">
                      {!r.flag_any_review_rf && !r.flag_ood_genomic && !r.flag_data_quality && (
                        <StatusBadge variant="reliable">Reliable prediction</StatusBadge>
                      )}
                      {r.flag_prob_uncertain_rf && <StatusBadge variant="needs_review">Needs review</StatusBadge>}
                      {r.flag_ood_genomic && (
                        <StatusBadge variant="ood">Outside training distribution</StatusBadge>
                      )}
                      {r.flag_data_quality && <StatusBadge variant="data_quality">Data-quality concern</StatusBadge>}
                    </div>
                  </td>
                  <td className="p-3.5 text-right">
                    <button
                      type="button"
                      onClick={() => onSelectSample(r.BioSample_ID)}
                      className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-[#172438] px-2.5 py-1 text-xs font-medium text-[#35D6C5] hover:border-[#35D6C5]/40 cursor-pointer"
                    >
                      <span>Open</span>
                      <ArrowRight className="h-3 w-3" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};