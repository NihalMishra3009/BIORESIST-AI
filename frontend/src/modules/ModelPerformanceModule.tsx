import React, { useState } from "react";
import { ExpandableDetails } from "../components/ui/ExpandableDetails";
import { InfoTooltip } from "../components/ui/InfoTooltip";
import { MetricCard } from "../components/ui/MetricCard";
import { ScientificChart } from "../components/ui/ScientificChart";
import { SectionHeader } from "../components/ui/SectionHeader";

interface ModelPerformanceModuleProps {
  metrics: Record<string, any>;
  calibration?: Record<string, any> | null;
}

type SplitKey = "test_lineage_disjoint" | "val_calibration" | "unknown_lineage_audit";
type DetailTab = "overview" | "ci" | "confusion" | "calibration" | "errors";

const SPLIT_META: Record<
  SplitKey,
  {
    label: string;
    roleBadge: string;
    badgeClass: string;
    note: string;
  }
> = {
  test_lineage_disjoint: {
    label: "Lineage-Disjoint Test",
    roleBadge: "PRIMARY HELD-OUT EVALUATION",
    badgeClass: "border-[#35D6C5]/40 bg-[#35D6C5]/15 text-[#35D6C5]",
    note: "Held-out NCBI SNP-cluster-disjoint test isolates with 1,000-resample cluster-aware bootstrap 95% CIs. Never combined with Unknown-Lineage Audit.",
  },
  val_calibration: {
    label: "Validation / Calibration",
    roleBadge: "CALIBRATION & THRESHOLD TUNING SET",
    badgeClass: "border-amber-400/40 bg-amber-400/10 text-amber-300",
    note: "Validation partition used strictly to select Platt/Isotonic calibrators and freeze decision/uncertainty thresholds before test evaluation.",
  },
  unknown_lineage_audit: {
    label: "Unknown-Lineage Audit",
    roleBadge: "SECONDARY UNCLUSTERED AUDIT",
    badgeClass: "border-purple-400/40 bg-purple-400/10 text-purple-300",
    note: "Isolates lacking NCBI PDS_acc SNP clusters; audited separately with isolate-level bootstrap CIs and never mixed into Lineage-Disjoint Test metrics.",
  },
};

export const ModelPerformanceModule: React.FC<ModelPerformanceModuleProps> = ({
  metrics,
  calibration,
}) => {
  const [split, setSplit] = useState<SplitKey>("test_lineage_disjoint");
  const [detailTab, setDetailTab] = useState<DetailTab>("overview");

  const bySplit = (metrics.metrics_by_split ?? {}) as Record<string, Record<string, any>>;
  const data = bySplit[split];

  if (!data) {
    return <div className="text-sm text-[#94A3B8]">Awaiting experiment output</div>;
  }

  const rule = data.rule_baseline ?? {};
  const lr = data.logistic_regression ?? {};
  const rf = data.random_forest ?? {};
  const activeN = rf.n ?? lr.n ?? rule.n ?? 0;
  const activeMeta = SPLIT_META[split];

  const getSplitN = (k: SplitKey) =>
    bySplit[k]?.random_forest?.n ?? bySplit[k]?.logistic_regression?.n ?? bySplit[k]?.rule_baseline?.n;

  const fmtPct = (v?: number) => (v !== undefined ? `${(v * 100).toFixed(2)}%` : "—");
  const fmtNum = (v?: number) => (v !== undefined ? v.toFixed(4) : "—");
  const fmtCi = (ci?: number[]) =>
    ci && ci.length === 2 ? `[${ci[0].toFixed(3)}, ${ci[1].toFixed(3)}]` : "—";

  // Reliability diagram bins strictly matching the currently selected split
  const splitDiag = (calibration?.reliability_diagrams?.[split] ?? {}) as Record<
    string,
    Array<{ mean_predicted_prob: number | null; fraction_positive: number | null; count: number }>
  >;
  const rfDiag = (splitDiag.rf_calibrated ?? []).filter(
    (b) => b.mean_predicted_prob !== null && b.fraction_positive !== null,
  );
  const lrDiag = (splitDiag.lr_calibrated ?? []).filter(
    (b) => b.mean_predicted_prob !== null && b.fraction_positive !== null,
  );
  const toPoints = (pts: typeof rfDiag) =>
    pts
      .map(
        (p) =>
          `${(p.mean_predicted_prob! * 220 + 40).toFixed(1)},${(220 - p.fraction_positive! * 190).toFixed(1)}`,
      )
      .join(" ");

  return (
    <div className="space-y-6 animate-fade-in">
      <SectionHeader
        eyebrow="Evaluation · Model Performance"
        title="Model Comparison & Lineage-Aware Evaluation"
        description="Compares Logistic Regression and Random Forest against the antibiotic-specific Rule-Based Baseline. Lineage-Disjoint Test (primary) and Unknown-Lineage Audit (secondary) are always reported separately."
        rightSlot={
          <div className="flex flex-col items-end gap-1">
            <label htmlFor="eval-split-select" className="text-[10px] uppercase tracking-wider text-[#94A3B8]">
              Active Evaluation Dataset
            </label>
            <select
              id="eval-split-select"
              aria-label="Evaluation partition"
              value={split}
              onChange={(e) => setSplit(e.target.value as SplitKey)}
              className="rounded-xl border border-[#35D6C5]/35 bg-[#111C2E] px-3.5 py-2 text-xs font-medium text-[#F2F5F7] focus:border-[#35D6C5] focus:outline-none"
            >
              <option value="test_lineage_disjoint">
                Lineage-Disjoint Test (Primary{getSplitN("test_lineage_disjoint") ? `, n=${getSplitN("test_lineage_disjoint")}` : ""})
              </option>
              <option value="unknown_lineage_audit">
                Unknown-Lineage Audit (Secondary{getSplitN("unknown_lineage_audit") ? `, n=${getSplitN("unknown_lineage_audit")}` : ""})
              </option>
              <option value="val_calibration">
                Validation / Calibration ({getSplitN("val_calibration") ? `n=${getSplitN("val_calibration")}` : "tuning"})
              </option>
            </select>
          </div>
        }
      />

      {/* Visible Dataset Context Banner Above Every Metric & Chart */}
      <div
        role="region"
        aria-label="Active dataset context"
        className="rounded-xl bg-[#111C2E] border border-[#35D6C5]/30 px-5 py-4 flex flex-wrap items-center justify-between gap-4"
      >
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className={`rounded-md border px-2 py-0.5 text-[10px] font-semibold tracking-wider ${activeMeta.badgeClass}`}>
              {activeMeta.roleBadge}
            </span>
            <h2 className="text-sm font-semibold text-[#F2F5F7]">
              {activeMeta.label} —{" "}
              <span className="font-mono text-[#35D6C5]">n = {Number(activeN).toLocaleString()} isolates</span>
            </h2>
          </div>
          <p className="text-xs text-[#94A3B8]">{activeMeta.note}</p>
        </div>
        <div className="text-right font-mono text-[11px] text-[#94A3B8]">
          <div>CI Method: {rf.ci_method ?? "bootstrap_1000"}</div>
          <div>
            {metrics.organism ?? "Escherichia coli"} · {metrics.antibiotic_name ?? "tetracycline"}
          </div>
        </div>
      </div>

      {/* Headline Metrics Bound to Active Split */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <MetricCard
          label={`Rule-Based Baseline (${activeMeta.label})`}
          value={fmtPct(rule.balanced_accuracy)}
          sublabel={`n=${rule.n ?? activeN} · MCC ${fmtNum(rule.mcc)} · VME ${fmtPct(rule.very_major_error_rate)}`}
          tooltipKey="Balanced Accuracy"
          accent="neutral"
        />
        <MetricCard
          label={`Logistic Regression (${activeMeta.label})`}
          value={fmtPct(lr.balanced_accuracy)}
          sublabel={`n=${lr.n ?? activeN} · MCC ${fmtNum(lr.mcc)} · PR-AUC ${fmtNum(lr.pr_auc)}`}
          tooltipKey="Balanced Accuracy"
          accent="teal"
        />
        <MetricCard
          label={`Random Forest (${activeMeta.label})`}
          value={fmtPct(rf.balanced_accuracy)}
          sublabel={`n=${rf.n ?? activeN} · MCC ${fmtNum(rf.mcc)} · PR-AUC ${fmtNum(rf.pr_auc)}`}
          tooltipKey="Balanced Accuracy"
          accent="lime"
        />
      </div>

      {/* Progressive Disclosure Tabs (all strictly synchronized to `split`) */}
      <div className="inline-flex flex-wrap rounded-xl border border-white/[0.08] bg-[#111C2E] p-1 text-xs">
        {(
          [
            ["overview", "Core Comparison"],
            ["ci", "Detailed Metrics & 95% CIs"],
            ["confusion", "Confusion Matrices"],
            ["calibration", "Calibration"],
            ["errors", "Error Analysis"],
          ] as Array<[DetailTab, string]>
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setDetailTab(id)}
            className={`rounded-lg px-3 py-1.5 font-medium transition-colors cursor-pointer ${
              detailTab === id ? "bg-[#172438] text-[#35D6C5]" : "text-[#94A3B8] hover:text-[#F2F5F7]"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Tab 1: Core Comparison */}
      {detailTab === "overview" && (
        <ScientificChart
          title={`Core Metrics — ${activeMeta.label} (n=${activeN})`}
          subtitle="0.00–1.00 normalized axis comparing sensitivity, specificity, balanced accuracy, and MCC."
          legend={
            <div className="flex items-center gap-4 text-[11px] text-[#94A3B8]">
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-xs bg-slate-400 inline-block" /> Rule</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-xs bg-[#35D6C5] inline-block" /> LR</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-xs bg-[#B7F34A] inline-block" /> RF</span>
            </div>
          }
        >
          <div className="space-y-4">
            {[
              { key: "balanced_accuracy", label: "Balanced Accuracy", tip: "Balanced Accuracy" },
              { key: "sensitivity", label: "Sensitivity (Recall)", tip: "Sensitivity" },
              { key: "specificity", label: "Specificity", tip: "Specificity" },
              { key: "mcc", label: "MCC", tip: "MCC" },
            ].map(({ key, label, tip }) => (
              <div key={key} className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-[#F2F5F7] font-medium flex items-center">
                    {label}
                    <InfoTooltip termKey={tip} showDetail />
                  </span>
                  <span className="font-mono text-[11px] text-[#94A3B8]">
                    Rule {fmtNum(rule[key])} · LR {fmtNum(lr[key])} · RF {fmtNum(rf[key])}
                  </span>
                </div>
                <div className="space-y-1">
                  {[
                    { k: "Rule", v: rule[key], cls: "bg-slate-400" },
                    { k: "LR", v: lr[key], cls: "bg-[#35D6C5]" },
                    { k: "RF", v: rf[key], cls: "bg-[#B7F34A]" },
                  ].map((b) => (
                    <div key={b.k} className="h-1.5 w-full rounded-full bg-[#0B1220] overflow-hidden">
                      <div
                        className={`h-full rounded-full animate-bar ${b.cls}`}
                        style={{ width: `${Math.max(0, Math.min(100, Number(b.v ?? 0) * 100))}%` }}
                      />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </ScientificChart>
      )}

      {/* Tab 2: Detailed Metrics & CIs */}
      {detailTab === "ci" && (
        <ScientificChart
          title={`Complete Metrics with 95% Confidence Intervals — ${activeMeta.label} (n=${activeN})`}
          subtitle={`Bootstrap resampling strategy: ${rf.ci_method ?? "bootstrap_1000"}`}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-white/[0.08] text-[#94A3B8]">
                <tr>
                  <th className="py-2.5 pr-4">Model</th>
                  <th className="py-2.5 pr-4">Bal. Acc (95% CI)</th>
                  <th className="py-2.5 pr-4">Sensitivity (95% CI)</th>
                  <th className="py-2.5 pr-4">Specificity (95% CI)</th>
                  <th className="py-2.5 pr-4">MCC (95% CI)</th>
                  <th className="py-2.5">PR-AUC (95% CI)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.05] font-mono">
                {[
                  { label: "Rule Baseline", m: rule },
                  { label: "Logistic Regression", m: lr },
                  { label: "Random Forest", m: rf },
                ].map(({ label, m }) => (
                  <tr key={label}>
                    <td className="py-3 pr-4 font-sans font-semibold text-[#F2F5F7]">{label}</td>
                    <td className="py-3 pr-4 text-[#F2F5F7]">
                      {fmtNum(m.balanced_accuracy)} <span className="text-[#94A3B8]">{fmtCi(m.balanced_accuracy_ci95)}</span>
                    </td>
                    <td className="py-3 pr-4 text-[#35D6C5]">
                      {fmtNum(m.sensitivity)} <span className="text-[#94A3B8]">{fmtCi(m.sensitivity_ci95)}</span>
                    </td>
                    <td className="py-3 pr-4 text-[#B7F34A]">
                      {fmtNum(m.specificity)} <span className="text-[#94A3B8]">{fmtCi(m.specificity_ci95)}</span>
                    </td>
                    <td className="py-3 pr-4 text-[#F2F5F7]">
                      {fmtNum(m.mcc)} <span className="text-[#94A3B8]">{fmtCi(m.mcc_ci95)}</span>
                    </td>
                    <td className="py-3 text-[#F2F5F7]">
                      {m.pr_auc !== undefined ? `${fmtNum(m.pr_auc)} ${fmtCi(m.pr_auc_ci95)}` : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScientificChart>
      )}

      {/* Tab 3: Confusion Matrices */}
      {detailTab === "confusion" && (
        <div className="space-y-3">
          <div className="text-xs text-[#94A3B8]">
            Confusion counts on <strong className="text-[#F2F5F7]">{activeMeta.label} (n={activeN})</strong>:
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              { name: "Rule Baseline", m: rule },
              { name: "Logistic Regression", m: lr },
              { name: "Random Forest", m: rf },
            ].map(({ name, m }) => (
              <div key={name} className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-5 space-y-3">
                <div className="flex justify-between text-xs">
                  <span className="font-semibold text-[#F2F5F7]">{name}</span>
                  <span className="font-mono text-[#94A3B8]">n={m.n}</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-center font-mono text-xs">
                  <div className="rounded-lg bg-[#0B1220] border border-[#35D6C5]/25 p-3">
                    <div className="text-[10px] text-[#94A3B8]">TP (Pred R / Lab R)</div>
                    <div className="mt-1 text-base font-bold text-[#35D6C5]">{m.tp}</div>
                  </div>
                  <div className="rounded-lg bg-[#0B1220] border border-rose-400/25 p-3">
                    <div className="text-[10px] text-[#94A3B8]">VME (False Neg)</div>
                    <div className="mt-1 text-base font-bold text-rose-300">{m.fn}</div>
                  </div>
                  <div className="rounded-lg bg-[#0B1220] border border-amber-400/25 p-3">
                    <div className="text-[10px] text-[#94A3B8]">ME (False Pos)</div>
                    <div className="mt-1 text-base font-bold text-amber-300">{m.fp}</div>
                  </div>
                  <div className="rounded-lg bg-[#0B1220] border border-[#B7F34A]/25 p-3">
                    <div className="text-[10px] text-[#94A3B8]">TN (Pred S / Lab S)</div>
                    <div className="mt-1 text-base font-bold text-[#B7F34A]">{m.tn}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 4: Calibration Summary + Selected Split Reliability Curve */}
      {detailTab === "calibration" && (
        <ScientificChart
          title={`Probability Calibration (Brier & ECE) — ${activeMeta.label} (n=${activeN})`}
          subtitle="Calibrators were fitted strictly inside Validation / Calibration (val_calibration) and evaluated cleanly on the selected dataset."
        >
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 space-y-2">
                <div className="font-semibold text-[#35D6C5] flex items-center">
                  Logistic Regression (Platt)
                  <InfoTooltip termKey="Brier Score" showDetail />
                </div>
                <div className="font-mono text-[#F2F5F7]">
                  Brier: {fmtNum(lr.brier_score)} {fmtCi(lr.brier_score_ci95)}
                </div>
                <div className="font-mono text-[#F2F5F7]">
                  ECE: {fmtNum(lr.ece)} {fmtCi(lr.ece_ci95)}
                </div>
                {calibration?.calibration_selection?.logistic_regression && (
                  <div className="text-[11px] text-[#94A3B8]">
                    Method (frozen on val): {calibration.calibration_selection.logistic_regression.selected_method}
                  </div>
                )}
              </div>
              <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 space-y-2">
                <div className="font-semibold text-[#B7F34A] flex items-center">
                  Random Forest (Isotonic)
                  <InfoTooltip termKey="ECE" showDetail />
                </div>
                <div className="font-mono text-[#F2F5F7]">
                  Brier: {fmtNum(rf.brier_score)} {fmtCi(rf.brier_score_ci95)}
                </div>
                <div className="font-mono text-[#F2F5F7]">
                  ECE: {fmtNum(rf.ece)} {fmtCi(rf.ece_ci95)}
                </div>
                {calibration?.calibration_selection?.random_forest && (
                  <div className="text-[11px] text-[#94A3B8]">
                    Method (frozen on val): {calibration.calibration_selection.random_forest.selected_method}
                  </div>
                )}
              </div>
            </div>

            <div className="lg:col-span-5 rounded-xl bg-[#0B1220] border border-white/[0.08] p-4">
              <div className="text-[11px] text-[#94A3B8] mb-2">
                Reliability Diagram ({activeMeta.label}, n={activeN})
              </div>
              <svg viewBox="0 0 290 250" className="w-full max-w-[240px] mx-auto">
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
                  Observed R
                </text>
              </svg>
            </div>
          </div>
        </ScientificChart>
      )}

      {/* Tab 5: Error Analysis (Three Separate Comparisons on Active Split) */}
      {detailTab === "errors" && (
        <div className="space-y-4">
          <div className="text-xs text-[#94A3B8]">
            Three Separate Comparisons on <strong className="text-[#F2F5F7]">{activeMeta.label} (n={activeN})</strong>:
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-5 space-y-2">
              <div className="font-semibold text-[#35D6C5] flex items-center">
                A. Model vs Lab AST
                <InfoTooltip termKey="VME" showDetail />
              </div>
              <div className="font-mono text-[#94A3B8] space-y-1">
                <div>Rule VME: {fmtPct(rule.very_major_error_rate)} · ME: {fmtPct(rule.major_error_rate)}</div>
                <div>LR VME: {fmtPct(lr.very_major_error_rate)} · ME: {fmtPct(lr.major_error_rate)}</div>
                <div>RF VME: {fmtPct(rf.very_major_error_rate)} · ME: {fmtPct(rf.major_error_rate)}</div>
              </div>
            </div>
            <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-5 space-y-2">
              <div className="font-semibold text-[#B7F34A]">B. Marker Evidence vs Lab AST</div>
              <div className="font-mono text-[#94A3B8] space-y-1">
                {Object.entries(data.comparison_b_marker_vs_ast_counts ?? {}).map(([k, v]) => (
                  <div key={k}>
                    {k}: <span className="text-[#F2F5F7]">{String(v)}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-5 space-y-2">
              <div className="font-semibold text-[#F2F5F7]">C. Model vs Marker Rule</div>
              <div className="font-mono text-[#94A3B8] space-y-1">
                {Object.entries(data.comparison_c_rf_vs_marker_counts ?? {}).map(([k, v]) => (
                  <div key={`rf-${k}`}>
                    RF {k}: <span className="text-[#B7F34A]">{String(v)}</span>
                  </div>
                ))}
                {Object.entries(data.comparison_c_lr_vs_marker_counts ?? {}).map(([k, v]) => (
                  <div key={`lr-${k}`}>
                    LR {k}: <span className="text-[#35D6C5]">{String(v)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <ExpandableDetails title="About Circularity & Baseline Comparator">
            <p className="text-xs text-[#94A3B8] leading-relaxed">
              Both the ML models and the functional tetracycline rule baseline rely on AMRFinderPlus genotype features. Therefore, baseline comparison measures whether ML captures predictive signal beyond deterministic marker presence, and does not constitute independent biological validation.
            </p>
          </ExpandableDetails>
        </div>
      )}
    </div>
  );
};