import React, { useId, useState } from "react";
import { ChevronDown } from "lucide-react";

interface ExpandableDetailsProps {
  title: string;
  subtitle?: string;
  defaultOpen?: boolean;
  children: React.ReactNode;
}

export const ExpandableDetails: React.FC<ExpandableDetailsProps> = ({
  title,
  subtitle,
  defaultOpen = false,
  children,
}) => {
  const [open, setOpen] = useState(defaultOpen);
  const panelId = useId();

  return (
    <div className="rounded-xl border border-white/[0.08] bg-[#111C2E]/80 overflow-hidden transition-colors">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((prev) => !prev)}
        className="w-full flex items-center justify-between gap-4 px-5 py-3.5 text-left hover:bg-[#172438]/50 transition-colors cursor-pointer"
      >
        <div>
          <span className="text-xs font-semibold text-[#F2F5F7]">{title}</span>
          {subtitle && (
            <span className="ml-2 text-xs text-[#94A3B8] hidden sm:inline">{subtitle}</span>
          )}
        </div>
        <ChevronDown
          className={`h-4 w-4 shrink-0 text-[#94A3B8] transition-transform duration-200 ${
            open ? "rotate-180 text-[#35D6C5]" : ""
          }`}
        />
      </button>
      {open && (
        <div id={panelId} className="border-t border-white/[0.08] px-5 py-4 animate-fade-in">
          {children}
        </div>
      )}
    </div>
  );
};
