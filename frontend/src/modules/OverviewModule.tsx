import React from "react";
import { ArrowRight, Microscope, ShieldCheck } from "lucide-react";
import type { NavSection } from "../components/AppShell";
import { ExpandableDetails } from "../components/ui/ExpandableDetails";
import { MetricCard } from "../components/ui/MetricCard";
import { ResearchCard } from "../components/ui/ResearchCard";
import { ScientificChart } from "../components/ui/ScientificChart";

interface OverviewModuleProps {
  metrics: Record<string, any>;
  metadata: Record<string, any>;
  onNavigate: (section: NavSection) => void;
}

const WORKFLOW_STAGES = [
  "Data",
  "Quality Control",
  "Feature Extraction",
  "Modelling",
  "Explainability",
  "Reliability Audit",
];

export const OverviewModule: React.FC<OverviewModuleProps> = ({
  metrics,
  metadata,
  onNavigate,
}) => {
  const counts = metrics.cohort_counts ?? {};
  const testSplit = metrics.metrics_by_split?.test_lineage_disjoint ?? {};
  const rf = testSplit.random_forest ?? {};
  const lr = testSplit.logistic_regression ?? {};
  const rule = testSplit.rule_baseline ?? {};
  const auditRf = metrics.audit_validation?.test_lineage_disjoint?.random_forest?.flag_any_review ?? {};
  const prov = metadata.dataset_provenance ?? {};
  const featureCount =
    Number(metadata.cohort_specification?.num_features ?? 0) ||
    Number(metrics.num_features ?? 138);

  const primaryCompare = [
    {
      name: "Rule-Based Baseline",
      balAcc: Number(rule.balanced_accuracy ?? 0),
      vme: Number(rule.very_major_error_rate ?? 0),
      color: "bg-slate-400",
    },
    {
      name: "Logistic Regression (Platt)",
      balAcc: Number(lr.balanced_accuracy ?? 0),
      vme: Number(lr.very_major_error_rate ?? 0),
      color: "bg-[#35D6C5]",
    },
    {
      name: "Random Forest (Isotonic)",
      balAcc: Number(rf.balanced_accuracy ?? 0),
      vme: Number(rf.very_major_error_rate ?? 0),
      color: "bg-[#B7F34A]",
    },
  ];

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Main Research Summary Header */}
      <div className="space-y-4">
        <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-[#35D6C5]/25 bg-[#111C2E] px-3 py-1 text-[11px] font-mono text-[#35D6C5]">
          <span>Run: {metadata.run_id}</span>
          <span className="text-white/20">·</span>
          <span className="text-[#94A3B8]">EMBL-EBI Release {prov.release ?? "2026-07"}</span>
          <span className="text-white/20">·</span>
          <span className="text-[#94A3B8]">Research & Surveillance Exploration Only</span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#F2F5F7]">
          BioResist-AI
        </h1>

        <p className="text-sm sm:text-base text-[#94A3B8] leading-relaxed max-w-3xl">
          An explainable and reliability-aware machine learning framework for investigating and predicting{" "}
          <strong className="text-[#F2F5F7]">{metrics.antibiotic_name ?? "tetracycline"}</strong>{" "}
          resistance in <em className="text-[#F2F5F7]">{metrics.organism ?? "Escherichia coli"}</em>{" "}
          using bacterial genomic annotations, lineage-disjoint evaluation, SHAP evidence attribution, and independent reliability audits.
        </p>

        <div className="flex flex-wrap items-center gap-3 pt-1">
          <button
            type="button"
            onClick={() => onNavigate("sample-analysis")}
            className="inline-flex items-center gap-2 rounded-xl bg-[#35D6C5] px-4 py-2 text-xs font-semibold text-[#0B1220] hover:bg-[#4de5d5] transition-colors cursor-pointer"
          >
            <Microscope className="h-4 w-4" />
            <span>Analyze Isolates</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => onNavigate("model-performance")}
            className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-[#111C2E] px-4 py-2 text-xs font-medium text-[#F2F5F7] hover:border-[#35D6C5]/40 transition-colors cursor-pointer"
          >
            <span>Inspect Lineage-Disjoint Benchmarks</span>
          </button>
        </div>
      </div>

      {/* Study Specification Summary (Single Non-Redundant Source) */}
      <ResearchCard className="p-5">
        <dl className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 text-xs">
          <div>
            <dt className="text-[#94A3B8]">Organism</dt>
            <dd className="mt-1 font-medium italic text-[#F2F5F7]">
              {metrics.organism ?? "Escherichia coli"}
            </dd>
          </div>
          <div>
            <dt className="text-[#94A3B8]">Target Antibiotic</dt>
            <dd className="mt-1 font-medium capitalize text-[#F2F5F7]">
              {metrics.antibiotic_name ?? "tetracycline"}{" "}
              <span className="font-mono text-[11px] text-[#94A3B8]">
                ({metrics.antibiotic_ontology ?? "ARO_0000051"})
              </span>
            </dd>
          </div>
          <div>
            <dt className="text-[#94A3B8]">Dataset Size (Binary)</dt>
            <dd className="mt-1 font-mono font-semibold text-[#F2F5F7]">
              {Number(counts.clean_binary_units ?? 0).toLocaleString()}
            </dd>
            <dd className="text-[10px] text-[#94A3B8]">
              +{metrics.intermediate_retained_count ?? 66} Intermediate retained
            </dd>
          </div>
          <div>
            <dt className="text-[#94A3B8]">Resistant / Susceptible</dt>
            <dd className="mt-1 font-mono text-[#F2F5F7]">
              <span className="text-[#35D6C5]">{Number(counts.clean_binary_resistant ?? 0).toLocaleString()}</span>
              {" / "}
              <span className="text-[#B7F34A]">{Number(counts.clean_binary_susceptible ?? 0).toLocaleString()}</span>
            </dd>
          </div>
          <div>
            <dt className="text-[#94A3B8]">Genomic Features</dt>
            <dd className="mt-1 font-mono font-semibold text-[#F2F5F7]">{featureCount}</dd>
          </div>
          <div>
            <dt className="text-[#94A3B8]">Models Evaluated</dt>
            <dd className="mt-1 text-[#F2F5F7]">LR · RF · Rule Baseline</dd>
          </div>
        </dl>
      </ResearchCard>

      {/* Compact 6-Stage Research Workflow */}
      <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] px-4 py-3.5">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#94A3B8] mb-2.5">
          Research Audit Workflow
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {WORKFLOW_STAGES.map((stage, idx) => (
            <React.Fragment key={stage}>
              <span className="rounded-lg border border-white/[0.08] bg-[#0B1220] px-2.5 py-1 font-medium text-[#F2F5F7]">
                {stage}
              </span>
              {idx < WORKFLOW_STAGES.length - 1 && (
                <ArrowRight className="h-3.5 w-3.5 text-[#35D6C5] shrink-0" aria-hidden="true" />
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* Primary Outcome Highlights (No Redundant Dataset KPI Cards) */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <MetricCard
          label="Lineage-Disjoint Test Bal. Acc (RF)"
          value={rf.balanced_accuracy !== undefined ? `${(Number(rf.balanced_accuracy) * 100).toFixed(2)}%` : "—"}
          sublabel={`Primary held-out evaluation on unseen SNP clusters (n=${rf.n ?? 0})`}
          tooltipKey="Balanced Accuracy"
          accent="lime"
        />
        <MetricCard
          label="Reliability Audit Error Enrichment (RF)"
          value={auditRf.error_rate_flagged !== undefined ? `${(auditRf.error_rate_flagged * 100).toFixed(1)}% vs ${(auditRf.error_rate_unflagged * 100).toFixed(1)}%` : "—"}
          sublabel={`Flagged vs unflagged error rate on Lineage-Disjoint Test (p=${auditRf.fisher_one_sided_p ?? "—"})`}
          tooltipKey="Review Flag"
          accent="teal"
        />
      </div>

      {/* Primary Model Comparison on Held-Out Lineage-Disjoint Test */}
      <ScientificChart
        title="Primary Evaluation — Lineage-Disjoint Test"
        subtitle={`Evaluated strictly on held-out Lineage-Disjoint Test isolates (n=${rf.n ?? 0}) spanning unseen NCBI SNP clusters (PDS_acc).`}
        legend={
          <>
            <span className="text-[#94A3B8]">Bar = Balanced Accuracy</span>
            <span className="text-[#35D6C5] font-mono">VME = Very Major Error</span>
          </>
        }
        caption="Unknown-Lineage Audit isolates (n=5,853) are evaluated separately in Model Performance and never merged into this test benchmark."
      >
        <div className="space-y-4">
          {primaryCompare.map((m) => (
            <div key={m.name} className="space-y-1.5">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="font-medium text-[#F2F5F7]">{m.name}</span>
                <span className="font-mono text-[#94A3B8]">
                  Bal. Acc <strong className="text-[#F2F5F7]">{(m.balAcc * 100).toFixed(2)}%</strong> · VME{" "}
                  <strong className="text-[#35D6C5]">{(m.vme * 100).toFixed(2)}%</strong>
                </span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-[#0B1220] overflow-hidden">
                <div
                  className={`h-full rounded-full animate-bar ${m.color}`}
                  style={{ width: `${m.balAcc * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </ScientificChart>

      {/* Concise Reliability + Cohort Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ResearchCard className="space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#35D6C5]">
            <ShieldCheck className="h-4 w-4" />
            <span>Reliability Insight</span>
          </div>
          <p className="text-sm text-[#F2F5F7] leading-relaxed">
            On Lineage-Disjoint Test (n={rf.n ?? 0}), isolates flagged by the Reliability Audit exhibited a{" "}
            <span className="font-mono font-semibold text-amber-300">
              {auditRf.error_rate_flagged !== undefined
                ? `${(auditRf.error_rate_flagged * 100).toFixed(1)}%`
                : "—"}
            </span>{" "}
            error rate versus{" "}
            <span className="font-mono font-semibold text-[#35D6C5]">
              {auditRf.error_rate_unflagged !== undefined
                ? `${(auditRf.error_rate_unflagged * 100).toFixed(1)}%`
                : "—"}
            </span>{" "}
            in unflagged isolates (Fisher one-sided{" "}
            <span className="font-mono">p={auditRf.fisher_one_sided_p ?? "—"}</span>).
          </p>
          <button
            type="button"
            onClick={() => onNavigate("reliability-audit")}
            className="text-xs font-medium text-[#35D6C5] hover:underline cursor-pointer"
          >
            Inspect Reliability Audit →
          </button>
        </ResearchCard>

        <ResearchCard className="space-y-2.5">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#B7F34A]">
            Cohort Construction Summary
          </div>
          <p className="text-sm text-[#94A3B8] leading-relaxed">
            Built by joining EMBL-EBI <code className="font-mono text-[#F2F5F7]">phenotype.parquet</code> and{" "}
            <code className="font-mono text-[#F2F5F7]">genotype.parquet</code> on <code className="font-mono">(BioSample_ID, assembly_ID)</code>.{" "}
            <span className="font-mono text-[#F2F5F7]">
              {Number(counts.clean_binary_pds_clustered_units ?? 0).toLocaleString()}
            </span>{" "}
            clustered isolates span{" "}
            <span className="font-mono text-[#F2F5F7]">
              {Number(counts.clean_binary_unique_pds_clusters ?? 0).toLocaleString()}
            </span>{" "}
            NCBI SNP clusters;{" "}
            <span className="font-mono text-[#F2F5F7]">{metrics.intermediate_retained_count ?? 66}</span> CLSI Intermediate records are preserved separately.
          </p>
        </ResearchCard>
      </div>

      {/* Expandable Secondary Attrition & Caveats */}
      <div className="space-y-3">
        <ExpandableDetails
          title="Cohort Attrition & Provenance Details"
          subtitle="Raw rows, exclusions, and random seed"
        >
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div>
              <div className="text-[#94A3B8]">Raw E. coli Tet Rows</div>
              <div className="mt-1 font-mono text-[#F2F5F7]">
                {Number(counts.raw_species_antibiotic_rows ?? 0).toLocaleString()}
              </div>
            </div>
            <div>
              <div className="text-[#94A3B8]">Duplicates Deduplicated</div>
              <div className="mt-1 font-mono text-[#F2F5F7]">
                {counts.concordant_duplicate_units_deduplicated ?? 0}
              </div>
            </div>
            <div>
              <div className="text-[#94A3B8]">AST Conflicts Excluded</div>
              <div className="mt-1 font-mono text-[#F2F5F7]">
                {counts.excluded_by_reason?.irreconcilable_ast_conflict ?? 0}
              </div>
            </div>
            <div>
              <div className="text-[#94A3B8]">Random Seed</div>
              <div className="mt-1 font-mono text-[#F2F5F7]">{metadata.random_seed}</div>
            </div>
          </div>
        </ExpandableDetails>

        <ExpandableDetails
          title="Scientific Guardrails & Scope Limitations"
          subtitle="Important caveats before interpreting outputs"
        >
          <ul className="space-y-1.5 text-xs text-[#94A3B8] leading-relaxed">
            <li>• Single-species (<em>Escherichia coli</em>) and single-antibiotic (tetracycline) proof-of-concept; does not generalize to other bacteria.</li>
            <li>• Detected resistance markers are not proof of phenotypic resistance, and absent markers are not proof of susceptibility.</li>
            <li>• SHAP quantifies model attribution (including co-selected plasmid genes), not biological causation.</li>
            <li>• Research and surveillance-support framework only; does not replace laboratory antimicrobial susceptibility testing (AST).</li>
          </ul>
        </ExpandableDetails>
      </div>
    </div>
  );
};