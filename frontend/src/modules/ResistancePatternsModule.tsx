import React, { useState } from "react";
import type { ResistancePatternsResponse } from "../types/api.generated";
import { ScientificChart } from "../components/ui/ScientificChart";
import { SectionHeader } from "../components/ui/SectionHeader";

interface ResistancePatternsModuleProps {
  patternsResp: ResistancePatternsResponse | null;
}

type PatternDimension = "region" | "year" | "marker" | "method";

export const ResistancePatternsModule: React.FC<ResistancePatternsModuleProps> = ({
  patternsResp,
}) => {
  const [dimension, setDimension] = useState<PatternDimension>("region");

  if (!patternsResp || !patternsResp.artifacts_ready || !patternsResp.patterns) {
    return <div className="text-sm text-[#94A3B8]">Awaiting experiment output</div>;
  }

  const p = patternsResp.patterns as {
    by_region?: Array<{ region: string; total: number; resistant: number }>;
    by_year?: Array<{ year: number; total: number; resistant: number }>;
    by_marker_profile?: Array<{ tet_markers_detected: string; total: number; resistant: number }>;
    by_typing_method?: Array<{ method: string; total: number; resistant: number }>;
  };

  const rows: Array<{ label: string; total: number; resistant: number }> =
    dimension === "region"
      ? (p.by_region ?? []).map((r) => ({ label: r.region, total: r.total, resistant: r.resistant }))
      : dimension === "year"
        ? (p.by_year ?? []).map((y) => ({
            label: String(y.year),
            total: y.total,
            resistant: y.resistant,
          }))
        : dimension === "marker"
          ? (p.by_marker_profile ?? []).map((m) => ({
              label: m.tet_markers_detected,
              total: m.total,
              resistant: m.resistant,
            }))
          : (p.by_typing_method ?? []).map((m) => ({
              label: m.method,
              total: m.total,
              resistant: m.resistant,
            }));

  const maxTotal = Math.max(...rows.map((r) => r.total), 1);

  return (
    <div className="space-y-8 animate-fade-in">
      <SectionHeader
        eyebrow="Exploratory · Resistance Patterns"
        title="Cohort Resistance & Marker Distributions"
        description={`Exploratory stratification of sample counts (N) and resistance percentages (%) within this E. coli tetracycline cohort. ${patternsResp.intermediate_retained_count ?? 66} Intermediate (I) records are retained separately outside binary modelling.`}
        rightSlot={
          <div className="flex items-center gap-2">
            <span className="rounded-xl bg-[#35D6C5]/15 border border-[#35D6C5]/30 px-3 py-1.5 text-xs font-semibold text-[#35D6C5]">
              E. coli Prototype
            </span>
            <button
              type="button"
              disabled
              aria-disabled="true"
              title="Multi-species generalization is outside the E. coli prototype scope"
              className="rounded-xl bg-[#111C2E] border border-white/[0.08] px-3 py-1.5 text-xs font-semibold text-[#94A3B8]/60 cursor-not-allowed"
            >
              Multi-species — Future
            </button>
          </div>
        }
      />

      {/* Explicit Dataset Bias & Prevalence Notice */}
      <div className="rounded-xl border border-amber-400/20 bg-amber-400/5 px-5 py-3.5 text-xs text-[#94A3B8] leading-relaxed">
        <strong className="text-amber-300">Dataset Scope Caveat:</strong> Observed proportions below describe{" "}
        <strong className="text-[#F2F5F7]">only the isolates available in this public EMBL-EBI AMR Portal dataset</strong>, not global or clinical resistance prevalence. Differences across regions or years reflect surveillance and sequencing submission volume; categories with <strong className="text-[#F2F5F7]">N &lt; 30</strong> are marked <span className="font-mono text-amber-300">Small N</span>.
      </div>

      {/* Stratification Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-[#111C2E] border border-white/[0.08] p-4">
        <div>
          <div className="text-xs font-semibold text-[#F2F5F7]">Stratification Dimension</div>
          <div className="text-[11px] text-[#94A3B8] mt-0.5">
            Compare cohort volume (N) alongside observed resistant count and percentage (%).
          </div>
        </div>
        <div className="inline-flex flex-wrap rounded-xl border border-white/[0.08] bg-[#0B1220] p-1 text-xs">
          {[
            ["region", "Geographic Region"],
            ["year", "Collection Year"],
            ["marker", "Marker Profiles"],
            ["method", "Typing Method"],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setDimension(id as PatternDimension)}
              className={`rounded-lg px-3 py-1.5 font-medium transition-colors cursor-pointer ${
                dimension === id ? "bg-[#172438] text-[#35D6C5]" : "text-[#94A3B8] hover:text-[#F2F5F7]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Simple Bar Visualization */}
      <ScientificChart
        title={
          dimension === "region"
            ? "Sampled Isolates & Resistance % by Geographic Region"
            : dimension === "year"
              ? "Sampled Isolates & Resistance % by Collection Year"
              : dimension === "marker"
                ? "Top Tetracycline Genotype Profiles vs Phenotype"
                : "Laboratory AST Typing Methods in Cohort"
        }
        subtitle="Bar length shows sample count (N); teal/lime split shows Susceptible vs Resistant fraction within that group."
        legend={
          <div className="flex gap-4 text-[11px] text-[#94A3B8]">
            <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-xs bg-[#B7F34A] inline-block" /> Resistant</span>
            <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-xs bg-[#35D6C5]/40 inline-block" /> Susceptible</span>
          </div>
        }
      >
        <div className="space-y-3">
          {rows.map((r) => {
            const widthPct = Math.max(2, (r.total / maxTotal) * 100);
            const rRate = r.total > 0 ? (r.resistant / r.total) * 100 : 0;
            const isSmall = r.total < 30;
            return (
              <div key={r.label} className="grid grid-cols-1 sm:grid-cols-12 items-center gap-2 text-xs">
                <span className="sm:col-span-3 font-mono text-[#F2F5F7] truncate flex items-center gap-1.5" title={r.label}>
                  <span className="truncate">{r.label}</span>
                  {isSmall && (
                    <span className="shrink-0 rounded bg-amber-400/15 px-1.5 py-0.5 text-[10px] text-amber-300">
                      Small N
                    </span>
                  )}
                </span>
                <div className="sm:col-span-6 h-2.5 rounded-full bg-[#0B1220] overflow-hidden">
                  <div className="h-full flex rounded-full overflow-hidden" style={{ width: `${widthPct}%` }}>
                    <div className="h-full bg-[#B7F34A]" style={{ width: `${rRate}%` }} />
                    <div className="h-full bg-[#35D6C5]/40" style={{ width: `${100 - rRate}%` }} />
                  </div>
                </div>
                <span className="sm:col-span-3 text-right font-mono text-[11px] text-[#94A3B8]">
                  {r.resistant.toLocaleString()} / {r.total.toLocaleString()} ({rRate.toFixed(1)}%)
                </span>
              </div>
            );
          })}
        </div>
      </ScientificChart>

      {/* Clean Data Table */}
      <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="bg-[#172438]/50 text-[#94A3B8] border-b border-white/[0.08]">
            <tr>
              <th className="p-3.5">Category</th>
              <th className="p-3.5">Total N</th>
              <th className="p-3.5">Resistant (n)</th>
              <th className="p-3.5">Susceptible (n)</th>
              <th className="p-3.5">Cohort Resistance %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.05] font-mono">
            {rows.map((r) => {
              const rate = r.total > 0 ? (r.resistant / r.total) * 100 : 0;
              const susc = r.total - r.resistant;
              return (
                <tr key={r.label}>
                  <td className="p-3.5 font-sans font-medium text-[#F2F5F7]">
                    {r.label}
                    {r.total < 30 && (
                      <span className="ml-2 rounded bg-amber-400/15 px-1.5 py-0.5 font-mono text-[10px] text-amber-300">
                        N&lt;30
                      </span>
                    )}
                  </td>
                  <td className="p-3.5 text-[#F2F5F7]">{r.total.toLocaleString()}</td>
                  <td className="p-3.5 text-[#B7F34A]">{r.resistant.toLocaleString()}</td>
                  <td className="p-3.5 text-[#35D6C5]">{susc.toLocaleString()}</td>
                  <td className="p-3.5 text-[#94A3B8]">{rate.toFixed(1)}%</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};