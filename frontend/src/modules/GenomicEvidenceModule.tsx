import React, { useState } from "react";
import { ArrowRight } from "lucide-react";
import type { SensitivityResponse } from "../types/api.generated";
import { ExpandableDetails } from "../components/ui/ExpandableDetails";
import { InfoTooltip } from "../components/ui/InfoTooltip";
import { ScientificChart } from "../components/ui/ScientificChart";
import { SectionHeader } from "../components/ui/SectionHeader";

interface GenomicEvidenceModuleProps {
  metrics: Record<string, any>;
  sensitivity: SensitivityResponse | null;
  onInspectDiscordance: (markerVsAst: string) => void;
}

export const GenomicEvidenceModule: React.FC<GenomicEvidenceModuleProps> = ({
  metrics,
  sensitivity,
  onInspectDiscordance,
}) => {
  const [view, setView] = useState<"attribution" | "markers" | "sensitivity">("attribution");
  const [selectedFeature, setSelectedFeature] = useState<string | null>(null);

  const globalShap = (metrics.global_shap_top20 ?? []) as Array<{
    feature: string;
    mean_abs_shap_rf_test: number;
    mean_abs_shap_lr_test: number;
  }>;
  const maxRf = Math.max(...globalShap.map((g) => g.mean_abs_shap_rf_test), 0.01);

  const markerCounts = (metrics.metrics_by_split?.test_lineage_disjoint
    ?.comparison_b_marker_vs_ast_counts ?? {}) as Record<string, number>;
  const testN = metrics.metrics_by_split?.test_lineage_disjoint?.random_forest?.n ?? 845;

  const sensRows = sensitivity?.controlled_feature_sensitivity ?? [];
  const activeFeature = selectedFeature ?? globalShap[0]?.feature ?? null;
  const activeSens = sensRows.find((r) => r.feature === activeFeature);
  const activeShap = globalShap.find((g) => g.feature === activeFeature);

  return (
    <div className="space-y-8 animate-fade-in">
      <SectionHeader
        eyebrow="Investigation · Genomic Evidence"
        title="Model Attribution & Marker Evidence"
        description="Distinguishes global SHAP model attribution from AMRFinderPlus marker evidence and laboratory AST phenotypes across the held-out Lineage-Disjoint Test cohort."
        rightSlot={
          <div className="inline-flex flex-wrap rounded-xl border border-white/[0.08] bg-[#111C2E] p-1 text-xs">
            {[
              ["attribution", "Model Attribution (SHAP)"],
              ["markers", "Marker vs AST"],
              ["sensitivity", "Feature Sensitivity"],
            ].map(([id, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setView(id as typeof view)}
                className={`rounded-lg px-3 py-1.5 font-medium transition-colors cursor-pointer ${
                  view === id ? "bg-[#172438] text-[#35D6C5]" : "text-[#94A3B8] hover:text-[#F2F5F7]"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        }
      />

      {/* Plain-Language SHAP & Causation Caveats Banner */}
      <div className="rounded-xl border border-[#35D6C5]/20 bg-[#111C2E] p-5 space-y-2.5 text-xs text-[#94A3B8] leading-relaxed">
        <div className="font-semibold text-[#35D6C5]">How to Read SHAP & Genomic Attribution</div>
        <p>
          • <strong className="text-[#F2F5F7]">What SHAP measures:</strong> SHAP quantifies how strongly each genomic feature influenced a model&apos;s output relative to its baseline. The rankings below show <strong>global average importance</strong> across all {testN} Lineage-Disjoint Test isolates; open <strong>Sample Analysis</strong> to view isolate-specific positive/negative attributions.
        </p>
        <p>
          • <strong className="text-[#F2F5F7]">Attribution is not biological causation:</strong> Co-carried plasmid genes (such as <code className="font-mono text-[#F2F5F7]">floR</code> or <code className="font-mono text-[#F2F5F7]">aph(3&apos;&apos;)-Ib</code>) receive statistical attribution due to multidrug-resistance co-selection rather than direct tetracycline resistance activity.
        </p>
        <p>
          • <strong className="text-[#F2F5F7]">Units & markers:</strong> Random Forest SHAP values are in <strong>probability units</strong>; Logistic Regression SHAP values are in <strong>log-odds units</strong>. A detected marker does not prove phenotypic resistance, and an absent marker does not prove susceptibility.
        </p>
      </div>

      {/* 1. Model Attribution (Interactive feature selector -> detail panel) */}
      {view === "attribution" && (
        <div className="space-y-4">
          <ScientificChart
            title={`Global Feature Importance — Lineage-Disjoint Test (n=${testN})`}
            subtitle="Select any feature row below to inspect its paired RF (probability), LR (log-odds), and 0→1 sensitivity statistics."
            legend={
              <span className="text-[#35D6C5] font-medium flex items-center">
                RF Mean |SHAP| (Probability Units)
                <InfoTooltip termKey="SHAP" showDetail />
              </span>
            }
          >
            <div className="space-y-1.5" role="listbox" aria-label="Global SHAP feature ranking">
              {globalShap.slice(0, 12).map((g) => {
                const isSelected = activeFeature === g.feature;
                return (
                  <button
                    key={g.feature}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onClick={() => setSelectedFeature(g.feature)}
                    className={`w-full grid grid-cols-1 sm:grid-cols-12 items-center gap-2 rounded-lg border px-3 py-2 text-left text-xs transition-colors cursor-pointer ${
                      isSelected
                        ? "border-[#35D6C5]/45 bg-[#172438]"
                        : "border-transparent hover:bg-[#172438]/40"
                    }`}
                  >
                    <span className="sm:col-span-4 font-mono text-[#F2F5F7] truncate" title={g.feature}>
                      {g.feature.replace(/^amr__/, "")}
                    </span>
                    <div className="sm:col-span-6 h-2 rounded-full bg-[#0B1220] overflow-hidden">
                      <div
                        className="h-full rounded-full bg-[#35D6C5] animate-bar"
                        style={{ width: `${(g.mean_abs_shap_rf_test / maxRf) * 100}%` }}
                      />
                    </div>
                    <span className="sm:col-span-2 text-right font-mono text-[11px] text-[#94A3B8]">
                      {g.mean_abs_shap_rf_test.toFixed(4)}
                    </span>
                  </button>
                );
              })}
            </div>
          </ScientificChart>

          {activeShap && (
            <ExpandableDetails
              title={`Selected Feature Details: ${activeShap.feature.replace(/^amr__/, "")}`}
              subtitle="Paired RF probability SHAP, LR log-odds SHAP, and 0→1 perturbation statistics"
              defaultOpen
            >
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
                <div>
                  <div className="text-[#94A3B8]">RF Mean |SHAP| (Probability)</div>
                  <div className="mt-1 font-mono text-[#35D6C5]">
                    {activeShap.mean_abs_shap_rf_test.toFixed(5)}
                  </div>
                </div>
                <div>
                  <div className="text-[#94A3B8]">LR Mean |SHAP| (Log-Odds)</div>
                  <div className="mt-1 font-mono text-[#B7F34A]">
                    {activeShap.mean_abs_shap_lr_test.toFixed(5)}
                  </div>
                </div>
                <div>
                  <div className="text-[#94A3B8]">Cohort Prevalence</div>
                  <div className="mt-1 font-mono text-[#F2F5F7]">
                    {activeSens ? `${(activeSens.cohort_prevalence * 100).toFixed(2)}%` : "Continuous summary feature"}
                  </div>
                </div>
                <div>
                  <div className="text-[#94A3B8]">Mean ΔP on 0→1 Flip (RF / LR)</div>
                  <div className="mt-1 font-mono text-[#F2F5F7]">
                    {activeSens
                      ? `${activeSens.mean_delta_rf_0_to_1.toFixed(4)} / ${activeSens.mean_delta_lr_0_to_1.toFixed(4)}`
                      : "Applies to binary amr__ indicators"}
                  </div>
                </div>
              </div>
            </ExpandableDetails>
          )}
        </div>
      )}

      {/* 2. Marker vs AST Concordance & Discordance */}
      {view === "markers" && (
        <div className="space-y-3">
          <div className="text-xs text-[#94A3B8]">
            Dataset Context: <strong className="text-[#F2F5F7]">Lineage-Disjoint Test (n={testN})</strong> — compares AMRFinderPlus tetracycline marker calls directly against measured Laboratory AST.
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {Object.entries(markerCounts).map(([category, count]) => (
              <div
                key={category}
                className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-5 flex items-center justify-between gap-4"
              >
                <div>
                  <div className="font-mono text-xs text-[#35D6C5]">{category}</div>
                  <div className="mt-1 font-mono text-2xl font-semibold text-[#F2F5F7]">{count}</div>
                  <p className="mt-1 text-xs text-[#94A3B8]">
                    {category === "marker_detected_pheno_S"
                      ? "Tetracycline marker detected, laboratory AST Susceptible."
                      : category === "no_marker_pheno_R"
                        ? "No mapped tetracycline marker detected, laboratory AST Resistant."
                        : "Concordant marker evidence and laboratory AST phenotype."}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onInspectDiscordance(category)}
                  className="shrink-0 inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-[#172438] px-3 py-1.5 text-xs font-medium text-[#F2F5F7] hover:border-[#35D6C5]/40 cursor-pointer"
                >
                  <span>Inspect</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 3. Feature Sensitivity (Non-interactive information table) */}
      {view === "sensitivity" && (
        <ScientificChart
          title="Controlled Feature Sensitivity (0 → 1 Gene Presence Perturbation)"
          subtitle={sensitivity?.note ?? "Measures average predicted probability change across 300 cohort profiles; reflects model sensitivity only, not biological causation."}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-white/[0.08] text-[#94A3B8]">
                <tr>
                  <th className="py-2.5 pr-4">AMR Element</th>
                  <th className="py-2.5 pr-4">Cohort Prevalence (%)</th>
                  <th className="py-2.5 pr-4">LR Mean ΔP (0→1)</th>
                  <th className="py-2.5 pr-4">RF Mean ΔP (0→1)</th>
                  <th className="py-2.5">RF Max |ΔP|</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.05]">
                {sensRows.map((row) => (
                  <tr key={row.feature}>
                    <td className="py-2.5 pr-4 font-mono font-medium text-[#F2F5F7]">
                      {row.amr_element_symbol}
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-[#94A3B8]">
                      {(row.cohort_prevalence * 100).toFixed(2)}%
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-[#35D6C5]">
                      {row.mean_delta_lr_0_to_1 >= 0 ? "+" : ""}
                      {row.mean_delta_lr_0_to_1.toFixed(4)}
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-[#B7F34A]">
                      {row.mean_delta_rf_0_to_1 >= 0 ? "+" : ""}
                      {row.mean_delta_rf_0_to_1.toFixed(4)}
                    </td>
                    <td className="py-2.5 font-mono text-[#F2F5F7]">{row.max_abs_delta_rf.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ScientificChart>
      )}
    </div>
  );
};