import React from "react";
import { ExpandableDetails } from "./ExpandableDetails";

interface ScientificChartProps {
  title: string;
  subtitle?: string;
  legend?: React.ReactNode;
  caption?: string;
  detailsTitle?: string;
  detailsContent?: React.ReactNode;
  children: React.ReactNode;
}

export const ScientificChart: React.FC<ScientificChartProps> = ({
  title,
  subtitle,
  legend,
  caption,
  detailsTitle,
  detailsContent,
  children,
}) => (
  <div className="rounded-xl bg-[#111C2E] border border-white/[0.08] p-6 space-y-5">
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h3 className="text-sm font-semibold text-[#F2F5F7]">{title}</h3>
        {subtitle && <p className="mt-1 text-xs text-[#94A3B8]">{subtitle}</p>}
      </div>
      {legend && <div className="flex flex-wrap items-center gap-4 text-xs">{legend}</div>}
    </div>

    <div>{children}</div>

    {caption && <p className="text-xs text-[#94A3B8] leading-relaxed">{caption}</p>}

    {detailsTitle && detailsContent && (
      <ExpandableDetails title={detailsTitle}>{detailsContent}</ExpandableDetails>
    )}
  </div>
);
