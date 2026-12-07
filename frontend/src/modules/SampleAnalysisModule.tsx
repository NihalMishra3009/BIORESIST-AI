import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Search } from "lucide-react";
import { apiClient } from "../api/client";
import type { PredictionSummaryRow, SampleEvidenceReportResponse } from "../types/api.generated";
import { BacteriaViewer } from "../components/three/BacteriaViewer";
import { ExpandableDetails } from "../components/ui/ExpandableDetails";
import { InfoTooltip } from "../components/ui/InfoTooltip";
import { SectionHeader } from "../components/ui/SectionHeader";
import { ErrorState, LoadingSkeleton } from "../components/ui/StateViews";
import { StatusBadge } from "../components/ui/StatusBadge";

interface SampleAnalysisModuleProps {
  initialSampleId?: string | null;
}

type SampleTab = "prediction" | "evidence" | "reliability";

export const SampleAnalysisModule: React.FC<SampleAnalysisModuleProps> = ({
  initialSampleId,
}) => {
  const [split, setSplit] = useState("test_lineage_disjoint");
  const [compFilter, setCompFilter] = useState("");
  const [search, setSearch] = useState("");
  const [rows, setRows] = useState<PredictionSummaryRow[]>([]);
  const [totalMatching, setTotalMatching] = useState(0);
  const [loadingList, setLoadingList] = useState(false);
  const [selectedSample, setSelectedSample] = useState<SampleEvidenceReportResponse | null>(null);
  const [loadingSample, setLoadingSample] = useState(false);
  const [activeTab, setActiveTab] = useState<SampleTab>("prediction");
  const [shapModel, setShapModel] = useState<"rf" | "lr">("rf");
  const [error, setError] = useState<string | null>(null);

  const loadSample = async (bioSampleId: string, assemblyId?: string) => {
    setLoadingSample(true);
    setError(null);
    try {
      const rep = await apiClient.getSampleReport(bioSampleId, assemblyId);
      setSelectedSample(rep);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoadingSample(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    setLoadingList(true);
    setError(null);
    apiClient
      .getPredictions({
        split,
        comp_rf_vs_ast: compFilter || undefined,
        search: search || undefined,
        limit: 35,
      })
      .then((res) => {
        if (cancelled) return;
        setRows(res.items);
        setTotalMatching(res.total_matching);
        if (!initialSampleId && res.items.length > 0 && !selectedSample) {
          void loadSample(res.items[0].BioSample_ID, res.items[0].assembly_ID);
        }
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message);
      })
      .finally(() => {
        if (!cancelled) setLoadingList(false);
      });
    return () => {
      cancelled = true;
    };
  }, [split, compFilter, search]);

  useEffect(() => {
    if (initialSampleId) {
      void loadSample(initialSampleId);
    }
  }, [initialSampleId]);

  const fmt = (v: unknown) => (v === null || v === undefined || v === "" ? "Unavailable" : String(v));

  return (
    <div className="space-y-6 animate-fade-in">
      <SectionHeader
        eyebrow="Investigation · Sample Analysis"
        title="Isolate-Level Resistance Evidence"
        description="Inspect one E. coli isolate across a structured five-part hierarchy: sample identity, laboratory AST reference phenotype, AI model outputs, genomic evidence, and reliability warnings."
      />

      {/* Search & Filter Controls */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="h-4 w-4 text-[#94A3B8] absolute left-3.5 top-2.5" />
          <input
            type="text"
            aria-label="Search samples"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search BioSample ID, assembly ID, PDS cluster, or marker (e.g., tet(A))..."
            className="w-full rounded-xl border border-white/[0.08] bg-[#111C2E] pl-10 pr-3.5 py-2 text-xs text-[#F2F5F7] placeholder:text-[#94A3B8]/70 focus:border-[#35D6C5] focus:outline-none"
          />
        </div>
        <select
          aria-label="Split filter"
          value={split}
          onChange={(e) => setSplit(e.target.value)}
          className="rounded-xl border border-white/[0.08] bg-[#111C2E] px-3.5 py-2 text-xs text-[#F2F5F7] focus:border-[#35D6C5] focus:outline-none"
        >
          <option value="test_lineage_disjoint">Lineage-Disjoint Test</option>
          <option value="val_calibration">Validation / Calibration</option>
          <option value="train">Train</option>
          <option value="unknown_lineage_audit">Unknown-Lineage Audit</option>
          <option value="all">All Splits</option>
        </select>
        <select
          aria-label="Model vs AST comparison filter"
          value={compFilter}
          onChange={(e) => setCompFilter(e.target.value)}
          className="rounded-xl border border-white/[0.08] bg-[#111C2E] px-3.5 py-2 text-xs text-[#F2F5F7] focus:border-[#35D6C5] focus:outline-none"
        >
          <option value="">All Outcomes</option>
          <option value="concordant_R">Concordant R</option>
          <option value="concordant_S">Concordant S</option>
          <option value="very_major_error">Very Major Error (VME)</option>
          <option value="major_error">Major Error (ME)</option>
        </select>
      </div>

      {error && <ErrorState message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Isolate Selection Table */}
        <div className="lg:col-span-4 rounded-xl bg-[#111C2E] border border-white/[0.08] overflow-hidden">
          <div className="border-b border-white/[0.08] px-4 py-2.5 flex justify-between items-center text-xs text-[#94A3B8]">
            <span>
              Showing <strong className="text-[#F2F5F7]">{rows.length}</strong> of{" "}
              {totalMatching.toLocaleString()} matching
            </span>
            {loadingList && <span className="text-[#35D6C5]">Loading...</span>}
          </div>
          <div className="max-h-[620px] overflow-y-auto divide-y divide-white/[0.05]">
            {rows.map((r) => {
              const isSelected =
                selectedSample?.BioSample_ID === r.BioSample_ID &&
                selectedSample?.assembly_ID === r.assembly_ID;
              return (
                <button
                  key={`${r.BioSample_ID}-${r.assembly_ID}`}
                  type="button"
                  onClick={() => void loadSample(r.BioSample_ID, r.assembly_ID)}
                  className={`w-full text-left px-4 py-3 transition-colors cursor-pointer ${
                    isSelected
                      ? "bg-[#172438] border-l-2 border-[#35D6C5]"
                      : "hover:bg-[#172438]/40"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-[#F2F5F7]">
                      {r.BioSample_ID}
                    </span>
                    <span
                      className={`font-mono text-[11px] ${
                        r.harmonized_label === "resistant" ? "text-rose-300" : "text-[#B7F34A]"
                      }`}
                    >
                      Ref {r.harmonized_label === "resistant" ? "R" : "S"} · RF {(r.p_cal_rf * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="mt-1 flex items-center justify-between text-[11px] text-[#94A3B8]">
                    <span className="truncate">{r.tet_markers_detected}</span>
                    {r.flag_any_review_rf && <span className="text-amber-300 shrink-0">Warning</span>}
                  </div>
                </button>
              );
            })}
            {!loadingList && rows.length === 0 && (
              <div className="p-8 text-center text-xs text-[#94A3B8]">
                No isolates match the current filters.
              </div>
            )}
          </div>
        </div>

        {/* Right: Structured 5-Part Isolate Report */}
        <div className="lg:col-span-8 space-y-5">
          {loadingSample && <LoadingSkeleton label="Loading isolate evidence..." />}
          {!loadingSample && !selectedSample && (
            <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-10 text-center text-sm text-[#94A3B8]">
              Select an isolate from the list to inspect its Laboratory AST Reference, AI Model Outputs, Genomic Evidence, and Reliability Assessment.
            </div>
          )}
          {!loadingSample && selectedSample && (() => {
            const ast = selectedSample.laboratory_ast as Record<string, any>;
            const prov = selectedSample.provenance as Record<string, any>;
            const geno = selectedSample.genomic_markers as Record<string, any>;
            const aqc = selectedSample.assembly_quality as Record<string, any>;
            const preds = selectedSample.predictions as Record<string, any>;
            const rev = selectedSample.three_review_reasons as Record<string, Record<string, any>>;
            const shapExp = selectedSample.shap_explanation as Record<string, any>;

            const uncertain = Boolean(rev.probability_uncertainty?.flag_rf || rev.probability_uncertainty?.flag_lr);
            const ood = Boolean(rev.ood_or_unseen_lineage?.flag_ood_genomic);
            const dq = Boolean(rev.data_quality?.flag_data_quality);
            const needsReview = uncertain || ood || dq;
            const reliabilityTint = ood ? "ood" : dq ? "data_quality" : uncertain ? "needs_review" : "reliable";

            const drivers = (
              shapModel === "rf" ? shapExp.rf_top_drivers : shapExp.lr_top_drivers
            ) as Array<{ feature: string; feature_value: number | null; shap_value: number }>;
            const maxAbsShap = Math.max(...drivers.map((d) => Math.abs(d.shap_value)), 0.01);

            return (
              <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-6 space-y-6">
                {/* 1. Sample Identification + 2. Laboratory AST Reference Summary */}
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4 border-b border-white/[0.08] pb-5 items-start">
                  <div className="md:col-span-7 space-y-1.5">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                      1. Sample Identification
                    </div>
                    <h3 className="font-mono text-xl font-bold text-[#F2F5F7]">
                      {selectedSample.BioSample_ID}
                    </h3>
                    <p className="text-xs text-[#94A3B8]">
                      Evaluation Split: <span className="font-mono text-[#F2F5F7]">{selectedSample.split}</span>
                    </p>
                    <p className="text-[11px] text-[#94A3B8]/80 font-mono">
                      Assembly {selectedSample.assembly_ID} · SNP Cluster {fmt(prov.pds_cluster)} · {fmt(prov.country)}
                    </p>
                  </div>

                  <div className="md:col-span-5 rounded-xl border border-white/10 bg-[#0B1220] p-3.5 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                        2. Lab AST (Reference Phenotype)
                      </span>
                      <StatusBadge variant={ast.harmonized_label === "resistant" ? "resistant" : "susceptible"}>
                        {fmt(ast.harmonized_label).toUpperCase()}
                      </StatusBadge>
                    </div>
                    <div className="text-[11px] text-[#94A3B8]">
                      Measurement:{" "}
                      <span className="font-mono text-[#F2F5F7]">
                        {ast.measurement ? `${fmt(ast.measurement_sign)} ${fmt(ast.measurement)} ${fmt(ast.measurement_units)}` : "Not reported"}
                      </span>
                      {" · "}
                      <span>{fmt(ast.laboratory_typing_method)}</span>
                    </div>
                    <div className="pt-0.5 flex items-center justify-between text-[11px]">
                      <span className="text-[#94A3B8]">Audit status:</span>
                      {!needsReview ? (
                        <span className="inline-flex items-center gap-1 text-[#35D6C5]">
                          <CheckCircle2 className="h-3.5 w-3.5" /> No review flags triggered
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-amber-300">
                          <AlertTriangle className="h-3.5 w-3.5" /> Review warning active
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Clear Distinction Callout */}
                <div className="rounded-lg border border-white/[0.06] bg-[#0B1220]/70 px-3.5 py-2 text-[11px] text-[#94A3B8]">
                  <strong className="text-[#F2F5F7]">Reading guide:</strong> Laboratory AST is the measured reference phenotype; AI probabilities below are model outputs; any review flag is a reliability/quality warning, not proof of an incorrect prediction.
                </div>

                {/* Focused Interactive 3D E. coli Model */}
                <BacteriaViewer
                  mode="sample"
                  interactive
                  showControls
                  reliabilityTint={reliabilityTint}
                  title="Conceptual Cell Context · Drag to rotate"
                  caption="Conceptual E. coli visualization — not an isolate-specific reconstruction."
                  heightClass="h-44"
                />

                {/* Tabs for 3. Predictions, 4. Genomic Evidence, 5. Reliability */}
                <div className="inline-flex flex-wrap rounded-xl border border-white/[0.08] bg-[#0B1220] p-1 text-xs">
                  {(
                    [
                      ["prediction", "1. Prediction"],
                      ["evidence", "2. Genomic Evidence"],
                      ["reliability", "3. Reliability"],
                    ] as Array<[SampleTab, string]>
                  ).map(([id, label]) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() => setActiveTab(id)}
                      className={`rounded-lg px-3.5 py-1.5 font-medium transition-colors cursor-pointer ${
                        activeTab === id
                          ? "bg-[#172438] text-[#35D6C5]"
                          : "text-[#94A3B8] hover:text-[#F2F5F7]"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                {/* 3. MODEL PREDICTIONS */}
                {activeTab === "prediction" && (
                  <div className="space-y-4 animate-fade-in">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                      3. Model Predictions (AI & Rule-Based Outputs)
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div className="rounded-xl bg-[#0B1220] border border-[#B7F34A]/25 p-4">
                        <div className="text-xs text-[#94A3B8]">AI Output: Random Forest (Calibrated)</div>
                        <div className="mt-1.5 font-mono text-lg font-semibold text-[#B7F34A]">
                          {(Number(preds.p_cal_rf) * 100).toFixed(1)}% ({preds.pred_rf === 1 ? "R" : "S"})
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#0B1220] border border-[#35D6C5]/25 p-4">
                        <div className="text-xs text-[#94A3B8]">AI Output: Logistic Regression (Calibrated)</div>
                        <div className="mt-1.5 font-mono text-lg font-semibold text-[#35D6C5]">
                          {(Number(preds.p_cal_lr) * 100).toFixed(1)}% ({preds.pred_lr === 1 ? "R" : "S"})
                        </div>
                      </div>
                      <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4">
                        <div className="text-xs text-[#94A3B8]">Rule-Based Baseline</div>
                        <div className="mt-1.5 text-lg font-semibold text-[#F2F5F7]">
                          {preds.rule_pred_functional === 1 ? "Resistant" : "Susceptible"}
                        </div>
                      </div>
                    </div>

                    <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 text-xs text-[#94A3B8] leading-relaxed">
                      <span className="font-semibold text-[#F2F5F7]">Comparison Summary: </span>
                      Random Forest outputs{" "}
                      <strong className="text-[#F2F5F7]">
                        {preds.pred_rf === 1 ? "Resistant" : "Susceptible"}
                      </strong>{" "}
                      ({(Number(preds.p_cal_rf) * 100).toFixed(1)}% calibrated resistance probability) vs. Laboratory AST reference{" "}
                      <strong className="text-[#F2F5F7]">{fmt(ast.harmonized_label)}</strong> (
                      <code className="font-mono text-[#35D6C5]">{selectedSample.three_comparisons.model_rf_vs_ast}</code>). Genomic model predictions support research exploration only and never replace laboratory AST.
                    </div>

                    <ExpandableDetails title="Technical Identifiers & Provenance Metadata">
                      <dl className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                        <div>
                          <dt className="text-[#94A3B8]">Assembly ID</dt>
                          <dd className="mt-0.5 font-mono text-[#F2F5F7]">{selectedSample.assembly_ID}</dd>
                        </div>
                        <div>
                          <dt className="text-[#94A3B8]">Source Database / Year</dt>
                          <dd className="mt-0.5 text-[#F2F5F7]">
                            {fmt(prov.database)} ({fmt(prov.collection_year)})
                          </dd>
                        </div>
                        <div>
                          <dt className="text-[#94A3B8]">AST Standard / Label Source</dt>
                          <dd className="mt-0.5 text-[#F2F5F7]">
                            {fmt(ast.ast_standard)} ({fmt(ast.label_source)})
                          </dd>
                        </div>
                        <div>
                          <dt className="text-[#94A3B8]">CLSI / EUCAST / ECOFF</dt>
                          <dd className="mt-0.5 text-[#F2F5F7]">
                            {fmt(ast.Updated_phenotype_CLSI)} / {fmt(ast.Updated_phenotype_EUCAST)} / {fmt(ast.used_ECOFF)}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-[#94A3B8]">Geography</dt>
                          <dd className="mt-0.5 text-[#F2F5F7]">
                            {fmt(prov.country)} ({fmt(prov.geographical_region)})
                          </dd>
                        </div>
                      </dl>
                    </ExpandableDetails>
                  </div>
                )}

                {/* 4. GENOMIC EVIDENCE */}
                {activeTab === "evidence" && (
                  <div className="space-y-4 animate-fade-in">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                      4. Genomic Evidence (Detected Markers & Individual Isolate SHAP)
                    </div>
                    <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
                      <div>
                        <div className="text-[#94A3B8]">Detected Tetracycline Markers</div>
                        <div className="mt-1 font-mono font-semibold text-[#35D6C5]">
                          {fmt(geno.tet_markers_detected)}
                        </div>
                      </div>
                      <div>
                        <div className="text-[#94A3B8]">Max Coverage / Identity</div>
                        <div className="mt-1 font-mono text-[#F2F5F7]">
                          {fmt(geno.max_tet_coverage)}% / {fmt(geno.max_tet_identity)}%
                        </div>
                      </div>
                      <div>
                        <div className="text-[#94A3B8]">Marker vs Lab AST</div>
                        <div className="mt-1 font-mono text-[#F2F5F7]">
                          {selectedSample.three_comparisons.marker_vs_ast}
                        </div>
                      </div>
                    </div>

                    <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-[#F2F5F7] flex items-center">
                          Precomputed SHAP Feature Attribution (Individual Sample)
                          <InfoTooltip termKey="SHAP" showDetail />
                        </span>
                        <div className="inline-flex rounded-lg border border-white/10 bg-[#111C2E] p-0.5 text-[11px]">
                          <button
                            type="button"
                            onClick={() => setShapModel("rf")}
                            className={`rounded-md px-2.5 py-0.5 cursor-pointer ${
                              shapModel === "rf" ? "bg-[#172438] text-[#35D6C5]" : "text-[#94A3B8]"
                            }`}
                          >
                            RF (prob)
                          </button>
                          <button
                            type="button"
                            onClick={() => setShapModel("lr")}
                            className={`rounded-md px-2.5 py-0.5 cursor-pointer ${
                              shapModel === "lr" ? "bg-[#172438] text-[#35D6C5]" : "text-[#94A3B8]"
                            }`}
                          >
                            LR (log-odds)
                          </button>
                        </div>
                      </div>
                      <p className="text-[11px] text-[#94A3B8]">
                        Shows how each feature value for <strong>this isolate</strong> shifted the raw model prediction ({shapModel === "rf" ? "probability space" : "log-odds space"}) relative to the baseline. Positive values push toward Resistant; negative values push toward Susceptible.
                      </p>

                      {drivers.slice(0, 7).map((d) => {
                        const pct = Math.max(4, (Math.abs(d.shap_value) / maxAbsShap) * 100);
                        const pos = d.shap_value >= 0;
                        return (
                          <div key={d.feature} className="flex items-center gap-3 text-xs">
                            <span className="w-44 truncate font-mono text-[11px] text-[#F2F5F7]" title={d.feature}>
                              {d.feature.replace(/^amr__/, "")} ({d.feature_value ?? "—"})
                            </span>
                            <div className="flex-1 h-2 rounded-full bg-[#172438] overflow-hidden">
                              <div
                                className={`h-full rounded-full ${pos ? "bg-[#35D6C5]" : "bg-amber-400"}`}
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                            <span className={`w-20 text-right font-mono text-[11px] ${pos ? "text-[#35D6C5]" : "text-amber-300"}`}>
                              {pos ? "+" : ""}
                              {d.shap_value.toFixed(4)}
                            </span>
                          </div>
                        );
                      })}
                      <p className="text-[11px] text-[#94A3B8] pt-1">
                        SHAP reflects model attribution, not biological causation. Marker presence does not prove resistance, and marker absence does not prove susceptibility.
                      </p>
                    </div>
                  </div>
                )}

                {/* 5. RELIABILITY ASSESSMENT */}
                {activeTab === "reliability" && (
                  <div className="space-y-4 animate-fade-in">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                      5. Reliability Assessment (Warning Flags Are Not Proof of Error)
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                      <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 space-y-2">
                        <div className="text-[#94A3B8]">1. Probability Uncertainty</div>
                        <StatusBadge variant={uncertain ? "needs_review" : "reliable"}>
                          {uncertain ? "Uncertain probability band" : "Outside uncertainty band"}
                        </StatusBadge>
                        <p className="text-[11px] text-[#94A3B8]">
                          {uncertain ? "Calibrated score sits near decision boundary." : "Does not guarantee clinical accuracy."}
                        </p>
                      </div>
                      <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 space-y-2">
                        <div className="text-[#94A3B8]">2. Distribution Status (OOD)</div>
                        <StatusBadge variant={ood ? "ood" : "reliable"}>
                          {ood
                            ? `Outside training distribution (L1=${fmt(rev.ood_or_unseen_lineage?.ood_l1_distance)})`
                            : `Within training L1 envelope (L1=${fmt(rev.ood_or_unseen_lineage?.ood_l1_distance)})`}
                        </StatusBadge>
                        <p className="text-[11px] text-[#94A3B8]">
                          Measures AMR gene profile distance to Train isolates.
                        </p>
                      </div>
                      <div className="rounded-xl bg-[#0B1220] border border-white/[0.08] p-4 space-y-2">
                        <div className="text-[#94A3B8]">3. Data-Quality Concerns</div>
                        <StatusBadge variant={dq ? "data_quality" : "reliable"}>
                          {dq ? "Metadata / QC review required" : "No quality flags"}
                        </StatusBadge>
                        <p className="text-[11px] text-[#94A3B8]">
                          {rev.data_quality?.dq_missing_quantitative_mic
                            ? "Quantitative MIC is missing; this does not mean the AST label is incorrect."
                            : "Flags missing MIC, fallback labels, or assembly QC warnings."}
                        </p>
                      </div>
                    </div>

                    <ExpandableDetails title="Assembly Quality & Detailed Data-Quality Flags">
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs text-[#94A3B8]">
                        <div>
                          Contigs: <span className="font-mono text-[#F2F5F7]">{fmt(aqc.number_of_contigs)}</span>
                        </div>
                        <div>
                          N50:{" "}
                          <span className="font-mono text-[#F2F5F7]">
                            {aqc.contig_n50 ? Number(aqc.contig_n50).toLocaleString() : "Unavailable"}
                          </span>
                        </div>
                        <div>
                          Missing Quant MIC:{" "}
                          <span className="font-mono text-[#F2F5F7]">
                            {String(rev.data_quality?.dq_missing_quantitative_mic ?? false)}
                          </span>
                        </div>
                        <div>
                          CheckM Comp.:{" "}
                          <span className="font-mono text-[#F2F5F7]">
                            {aqc.checkm_completeness ? `${aqc.checkm_completeness}%` : "Unavailable"}
                          </span>
                        </div>
                      </div>
                    </ExpandableDetails>
                  </div>
                )}
              </div>
            );
          })()}
        </div>
      </div>
    </div>
  );
};