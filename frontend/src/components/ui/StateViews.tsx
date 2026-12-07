import React from "react";
import { AlertCircle, Database } from "lucide-react";

export const LoadingSkeleton: React.FC<{ label?: string }> = ({
  label = "Loading verified experiment artifacts...",
}) => (
  <div className="space-y-4 animate-fade-in" aria-busy="true">
    <div className="rounded-xl border border-white/10 bg-[#111C2E] p-6">
      <div className="h-4 w-48 rounded bg-[#172438] animate-pulse" />
      <div className="mt-3 h-3 w-80 rounded bg-[#172438] animate-pulse" />
      <p className="mt-4 text-xs text-[#94A3B8]">{label}</p>
    </div>
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {[0, 1, 2].map((i) => (
        <div key={i} className="h-28 rounded-xl border border-white/10 bg-[#111C2E] animate-pulse" />
      ))}
    </div>
  </div>
);

export const EmptyExperimentState: React.FC<{ message?: string }> = ({ message }) => (
  <div className="mx-auto max-w-2xl my-12 rounded-2xl border border-dashed border-white/15 bg-[#111C2E] p-10 text-center">
    <Database className="mx-auto h-9 w-9 text-[#35D6C5]/70" />
    <h2 className="mt-4 text-lg font-semibold text-[#F2F5F7]">Awaiting experiment output</h2>
    <p className="mt-2 text-sm text-[#94A3B8] leading-relaxed">
      {message ??
        "No completed, validated experiment artifacts are currently loaded. Run the offline BioResist-AI pipeline to generate frozen artifacts."}
    </p>
    <p className="mt-5 text-xs text-[#94A3B8]/80">
      Research and surveillance-support exploration. Not for clinical diagnosis or treatment.
    </p>
  </div>
);

export const ErrorState: React.FC<{ title?: string; message: string }> = ({
  title = "Unable to load experiment artifacts",
  message,
}) => (
  <div className="mx-auto max-w-2xl my-10 rounded-2xl border border-rose-400/25 bg-[#111C2E] p-8 text-center">
    <AlertCircle className="mx-auto h-8 w-8 text-rose-300" />
    <h2 className="mt-3 text-base font-semibold text-[#F2F5F7]">{title}</h2>
    <p className="mt-2 text-sm text-[#94A3B8]">{message}</p>
  </div>
);
