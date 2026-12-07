import React from "react";
import { Cpu, Database, Dna, Microscope, ShieldAlert, ShieldCheck } from "lucide-react";
import { SectionHeader } from "../components/ui/SectionHeader";

interface AboutResearchModuleProps {
  metadata: Record<string, any> | null;
  metrics: Record<string, any> | null;
}

const PIPELINE_STEPS = [
  {
    title: "1. Genomic Data & QC",
    icon: Database,
    text: "EMBL-EBI AMR Portal v2026-07 phenotype and genotype views joined directly on (BioSample_ID, assembly_ID), cross-checked with NCBI Pathogen Detection SNP clusters and Datasets v2 QC.",
  },
  {
    title: "2. Feature Extraction & Modelling",
    icon: Cpu,
    text: "138 genomic AMR features and a functional tetracycline marker baseline evaluated alongside Logistic Regression and Random Forest strictly inside SNP-cluster-disjoint splits.",
  },
  {
    title: "3. Validation-Only Calibration",
    icon: Microscope,
    text: "Platt sigmoid (LR) and isotonic calibration (RF) plus decision thresholds are selected and frozen exclusively on val_calibration before touching held-out test isolates.",
  },
  {
    title: "4. Explainability (SHAP)",
    icon: Dna,
    text: "Precomputed exact LinearSHAP and TreeSHAP values paired with AMRFinderPlus marker coverage, sequence identity, and controlled 0→1 sensitivity checks.",
  },
  {
    title: "5. Reliability Auditing",
    icon: ShieldCheck,
    text: "Independent checks for Probability Uncertainty, Genomic OOD (L1 distance), and Data-Quality concerns empirically validated against held-out error rates.",
  },
];

export const AboutResearchModule: React.FC<AboutResearchModuleProps> = ({
  metadata,
  metrics,
}) => {
  const prov = metadata?.dataset_provenance ?? {};
  const lineage = prov.lineage_source ?? {};
  const qc = prov.assembly_qc_source ?? {};

  return (
    <div className="max-w-4xl space-y-10 animate-fade-in">
      <SectionHeader
        eyebrow="Research · Methodology & Intended Use"
        title="About BioResist-AI"
        description="University of Mumbai — Aavishkar 2026–27 (Category 3: Pure Sciences). An explainable and reliability-aware framework for auditing genomic predictions of tetracycline resistance in Escherichia coli."
      />

      <div className="rounded-xl border border-amber-400/25 bg-amber-400/5 p-5 flex items-start gap-3">
        <ShieldAlert className="h-5 w-5 text-amber-300 shrink-0 mt-0.5" />
        <p className="text-sm text-[#F2F5F7] leading-relaxed">
          <strong className="text-amber-300">Non-Clinical Intended Use Notice:</strong> BioResist-AI is developed strictly for{" "}
          <strong>research and surveillance-support exploration</strong>. It is{" "}
          <strong>not intended for clinical diagnosis or patient treatment</strong>, and genomic predictions do not replace laboratory antimicrobial susceptibility testing (AST).
        </p>
      </div>

      <article className="space-y-8 text-sm text-[#94A3B8] leading-relaxed">
        <section className="space-y-2.5">
          <h3 className="text-base font-semibold text-[#F2F5F7]">Research Problem & Motivation</h3>
          <p>
            Machine learning classifiers trained on bacterial genomic annotations frequently achieve high headline accuracy, yet standard accuracy metrics conceal clonal lineage leakage, uncalibrated confidence scores, heterogeneous AST breakpoint standards, and discrepancies between detected resistance genes and measured laboratory phenotypes. BioResist-AI is motivated by the need to audit not only <em>what</em> a model predicts, but <em>which genomic evidence</em> supports it and <em>when</em> a prediction lacks reliability.
          </p>
        </section>

        <section className="space-y-2.5">
          <h3 className="text-base font-semibold text-[#F2F5F7]">Research Objectives</h3>
          <ul className="space-y-1.5 text-xs leading-relaxed">
            <li>• Construct a leakage-free, quality-audited <em>Escherichia coli</em> tetracycline resistance benchmark avoiding selection bias in pre-merged genomic views.</li>
            <li>• Evaluate Logistic Regression and Random Forest strictly on NCBI SNP-cluster-disjoint isolates against a deterministic marker rule baseline.</li>
            <li>• Separate model evidence attribution (exact SHAP and marker hits) from independent reliability auditing (uncertainty, genomic OOD, and data-quality flags).</li>
          </ul>
        </section>

        <section className="space-y-2.5">
          <h3 className="text-base font-semibold text-[#F2F5F7]">Dataset & Provenance</h3>
          <p>
            Primary antibiograms and <em>in silico</em> AMRFinderPlus annotations come from{" "}
            <strong className="text-[#F2F5F7]">{prov.primary_source ?? "EMBL-EBI AMR Portal"}</strong> (release{" "}
            <code className="font-mono text-[#35D6C5]">{prov.release ?? "2026-07"}</code>). Phase 1 feasibility screening across 59 <em>E. coli</em> antibiotics selected{" "}
            <strong className="text-[#F2F5F7]">{metrics?.antibiotic_name ?? "tetracycline"}</strong> (
            <code className="font-mono">{metrics?.antibiotic_ontology ?? "ARO_0000051"}</code>) based on sample size, 100% CLSI/EUCAST concordance, and MIC coverage. Lineage splits use{" "}
            <strong className="text-[#F2F5F7]">{lineage.source_name ?? "NCBI Pathogen Detection"}</strong>{" "}
            <code className="font-mono">{lineage.pdg_release ?? "PDG000000004.6503"}</code> SNP clusters (<code className="font-mono">PDS_acc</code>), and assembly statistics come from{" "}
            <strong className="text-[#F2F5F7]">{qc.source_name ?? "NCBI Datasets API v2"}</strong>.
          </p>
        </section>

        <section className="space-y-4">
          <h3 className="text-base font-semibold text-[#F2F5F7]">
            Proposed Methodology (Offline Pipeline → Read-Only Dashboard)
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {PIPELINE_STEPS.map((s) => {
              const Icon = s.icon;
              return (
                <div
                  key={s.title}
                  className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-4 space-y-2"
                >
                  <div className="flex items-center gap-2 text-xs font-semibold text-[#35D6C5]">
                    <Icon className="h-4 w-4" />
                    <span>{s.title}</span>
                  </div>
                  <p className="text-xs text-[#94A3B8] leading-relaxed">{s.text}</p>
                </div>
              );
            })}
          </div>
        </section>

        <section className="space-y-2.5">
          <h3 className="text-base font-semibold text-[#F2F5F7]">Scope & Limitations</h3>
          <ul className="space-y-2 text-xs leading-relaxed">
            <li>• <strong className="text-[#F2F5F7]">Locked Prototype Scope:</strong> Evaluated solely on <em>Escherichia coli</em> and tetracycline (Resistant vs. Susceptible, with 66 Intermediate records retained separately); findings do not generalize to other bacteria or antibiotics.</li>
            <li>• <strong className="text-[#F2F5F7]">Baseline Circularity:</strong> Both ML models and the rule baseline share AMRFinderPlus annotations; baseline concordance tests incremental model signal, not independent biological proof.</li>
            <li>• <strong className="text-[#F2F5F7]">Attribution vs. Causation:</strong> SHAP explains model feature contribution (including co-selected MDR plasmid markers such as <code className="font-mono">floR</code>), not biological causation.</li>
            <li>• <strong className="text-[#F2F5F7]">Lineage Coverage:</strong> Unclustered isolates (5,853) lack NCBI <code className="font-mono">PDS_acc</code> assignments and are audited separately from the 845-isolate Lineage-Disjoint Test set.</li>
          </ul>
        </section>
      </article>
    </div>
  );
};