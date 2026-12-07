import React from "react";
import { InfoTooltip } from "./InfoTooltip";

interface MetricCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  tooltipKey?: string;
  accent?: "teal" | "lime" | "neutral" | "warn";
}

const ACCENT_BORDER: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  teal: "border-[#35D6C5]/25",
  lime: "border-[#B7F34A]/25",
  neutral: "border-white/10",
  warn: "border-amber-400/30",
};

const ACCENT_TEXT: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  teal: "text-[#35D6C5]",
  lime: "text-[#B7F34A]",
  neutral: "text-[#F2F5F7]",
  warn: "text-amber-300",
};

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  sublabel,
  tooltipKey,
  accent = "neutral",
}) => {
  return (
    <div
      className={`rounded-xl bg-[#111C2E] border ${ACCENT_BORDER[accent]} p-4 transition-colors hover:border-white/20`}
    >
      <div className="flex items-center text-xs font-medium text-[#94A3B8]">
        <span>{label}</span>
        {tooltipKey && <InfoTooltip termKey={tooltipKey} showDetail />}
      </div>
      <div className={`mt-2 text-2xl font-semibold tracking-tight font-mono tabular-nums ${ACCENT_TEXT[accent]}`}>
        {value}
      </div>
      {sublabel && <div className="mt-1 text-xs text-[#94A3B8]">{sublabel}</div>}
    </div>
  );
};
