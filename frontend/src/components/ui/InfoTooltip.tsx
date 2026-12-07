import React, { useId, useState } from "react";
import { HelpCircle } from "lucide-react";
import { SCIENTIFIC_GLOSSARY } from "./Glossary";

interface InfoTooltipProps {
  termKey: keyof typeof SCIENTIFIC_GLOSSARY | string;
  customText?: string;
  showDetail?: boolean;
}

export const InfoTooltip: React.FC<InfoTooltipProps> = ({
  termKey,
  customText,
  showDetail = false,
}) => {
  const [open, setOpen] = useState(false);
  const tooltipId = useId();
  const entry = SCIENTIFIC_GLOSSARY[termKey];
  const shortText = customText ?? entry?.short ?? "";
  const detailText = showDetail ? entry?.detail : undefined;

  if (!shortText) return null;

  return (
    <span
      className="relative inline-flex items-center align-middle ml-1"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        aria-label={`Explain ${termKey}`}
        aria-describedby={open ? tooltipId : undefined}
        onClick={(e) => {
          e.stopPropagation();
          setOpen((prev) => !prev);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        className="inline-flex items-center justify-center rounded-full text-[#94A3B8] hover:text-[#35D6C5] focus:outline-none focus:ring-1 focus:ring-[#35D6C5] cursor-pointer"
      >
        <HelpCircle className="h-3.5 w-3.5" />
      </button>
      {open && (
        <span
          id={tooltipId}
          role="tooltip"
          className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 z-50 w-64 rounded-lg border border-white/15 bg-[#172438] p-2.5 text-left text-xs text-[#F2F5F7] shadow-xl pointer-events-none"
        >
          <span className="block font-semibold text-[#35D6C5] mb-0.5">
            {entry?.term ?? termKey}
          </span>
          <span className="block text-[#F2F5F7]/90 leading-relaxed">{shortText}</span>
          {detailText && (
            <span className="block mt-1 text-[11px] text-[#94A3B8] leading-relaxed">
              {detailText}
            </span>
          )}
        </span>
      )}
    </span>
  );
};
