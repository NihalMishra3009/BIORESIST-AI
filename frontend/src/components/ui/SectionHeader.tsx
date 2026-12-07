import React from "react";

interface SectionHeaderProps {
  eyebrow: string;
  title: string;
  description: string;
  rightSlot?: React.ReactNode;
}

export const SectionHeader: React.FC<SectionHeaderProps> = ({
  eyebrow,
  title,
  description,
  rightSlot,
}) => (
  <div className="flex flex-wrap items-end justify-between gap-4 border-b border-white/10 pb-5">
    <div className="max-w-3xl">
      <div className="text-xs font-semibold uppercase tracking-widest text-[#35D6C5]">
        {eyebrow}
      </div>
      <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#F2F5F7]">{title}</h2>
      <p className="mt-1.5 text-sm text-[#94A3B8] leading-relaxed">{description}</p>
    </div>
    {rightSlot && <div className="shrink-0">{rightSlot}</div>}
  </div>
);
