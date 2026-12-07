import React from "react";

export type SemanticBadgeVariant =
  | "reliable"
  | "needs_review"
  | "data_quality"
  | "ood"
  | "resistant"
  | "susceptible"
  | "neutral";

const STYLES: Record<SemanticBadgeVariant, string> = {
  reliable: "bg-[#35D6C5]/15 text-[#35D6C5] border-[#35D6C5]/30",
  needs_review: "bg-amber-400/15 text-amber-300 border-amber-400/30",
  data_quality: "bg-orange-400/15 text-orange-300 border-orange-400/30",
  ood: "bg-purple-400/15 text-purple-300 border-purple-400/30",
  resistant: "bg-rose-400/15 text-rose-300 border-rose-400/30",
  susceptible: "bg-[#B7F34A]/15 text-[#B7F34A] border-[#B7F34A]/30",
  neutral: "bg-white/5 text-[#94A3B8] border-white/10",
};

interface StatusBadgeProps {
  variant: SemanticBadgeVariant;
  children: React.ReactNode;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ variant, children }) => (
  <span
    className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${STYLES[variant]}`}
  >
    {children}
  </span>
);
