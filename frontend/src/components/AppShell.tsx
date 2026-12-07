import React, { useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  Compass,
  Dna,
  Globe2,
  Menu,
  Microscope,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";

export type NavSection =
  | "overview"
  | "sample-analysis"
  | "model-performance"
  | "genomic-evidence"
  | "reliability-audit"
  | "resistance-patterns"
  | "about-research";

interface NavGroup {
  groupLabel: "RESEARCH" | "INVESTIGATION" | "EVALUATION";
  items: Array<{
    id: NavSection;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
  }>;
}

const NAV_GROUPS: NavGroup[] = [
  {
    groupLabel: "RESEARCH",
    items: [
      { id: "overview", label: "Overview", icon: Compass },
      { id: "about-research", label: "About Research", icon: BookOpen },
    ],
  },
  {
    groupLabel: "INVESTIGATION",
    items: [
      { id: "sample-analysis", label: "Sample Analysis", icon: Microscope },
      { id: "genomic-evidence", label: "Genomic Evidence", icon: Dna },
    ],
  },
  {
    groupLabel: "EVALUATION",
    items: [
      { id: "model-performance", label: "Model Performance", icon: BarChart3 },
      { id: "reliability-audit", label: "Reliability Audit", icon: ShieldAlert },
      { id: "resistance-patterns", label: "Resistance Patterns", icon: Globe2 },
    ],
  },
];

interface AppShellProps {
  activeSection: NavSection;
  onSelectSection: (section: NavSection) => void;
  artifactsReady: boolean;
  dataStatus: string;
  runId: string | null;
  datasetRelease?: string;
  organism?: string;
  antibioticLabel?: string;
  onReplaySplash: () => void;
  children: React.ReactNode;
}

const BioResistLogo: React.FC = () => (
  <svg viewBox="0 0 36 36" className="h-8 w-8 shrink-0" aria-hidden="true">
    <rect width="36" height="36" rx="9" fill="#172438" stroke="#35D6C5" strokeOpacity="0.35" />
    <path d="M 7 18 C 4 15, 3 21, 1 18" stroke="#35D6C5" strokeWidth="1.4" fill="none" strokeLinecap="round" />
    <rect x="9" y="12.5" width="20" height="11" rx="5.5" fill="#111C2E" stroke="#35D6C5" strokeWidth="1.5" />
    <circle cx="15" cy="18" r="2" fill="#B7F34A" fillOpacity="0.85" />
    <line x1="20" y1="18" x2="25" y2="18" stroke="#35D6C5" strokeWidth="1.5" strokeLinecap="round" />
  </svg>
);

export const AppShell: React.FC<AppShellProps> = ({
  activeSection,
  onSelectSection,
  artifactsReady,
  dataStatus,
  runId,
  datasetRelease,
  organism = "Escherichia coli",
  antibioticLabel = "Tetracycline (ARO_0000051)",
  onReplaySplash,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleNav = (id: NavSection) => {
    onSelectSection(id);
    setMobileOpen(false);
  };

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between">
      <div>
        {/* Minimal Brand Header */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-white/[0.08]">
          <BioResistLogo />
          <span className="text-sm font-bold tracking-tight text-[#F2F5F7]">BIORESIST-AI</span>
        </div>

        {/* Grouped Navigation (RESEARCH / INVESTIGATION / EVALUATION) */}
        <nav aria-label="Primary sections" className="px-3 py-5 space-y-6">
          {NAV_GROUPS.map((group) => (
            <div key={group.groupLabel} className="space-y-1">
              <div className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-[#94A3B8]/70">
                {group.groupLabel}
              </div>
              {group.items.map((item) => {
                const Icon = item.icon;
                const active = activeSection === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleNav(item.id)}
                    aria-current={active ? "page" : undefined}
                    className={`relative w-full flex items-center gap-3 rounded-lg px-3 py-2 text-left text-xs font-medium transition-colors cursor-pointer ${
                      active
                        ? "bg-[#172438] text-[#F2F5F7]"
                        : "text-[#94A3B8] hover:bg-[#172438]/40 hover:text-[#F2F5F7]"
                    }`}
                  >
                    {active && (
                      <span
                        className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-full bg-[#35D6C5]"
                        aria-hidden="true"
                      />
                    )}
                    <Icon
                      className={`h-4 w-4 shrink-0 ${active ? "text-[#35D6C5]" : "text-[#94A3B8]"}`}
                    />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </div>
          ))}
        </nav>
      </div>

      {/* Subtle Context Footer */}
      <div className="border-t border-white/[0.08] p-4 space-y-3">
        <div className="space-y-1 text-[11px] text-[#94A3B8]">
          <div className="italic text-[#F2F5F7]/90 truncate">{organism}</div>
          <div className="truncate">{antibioticLabel}</div>
        </div>
        <button
          type="button"
          onClick={onReplaySplash}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-white/[0.08] bg-[#172438]/50 px-3 py-2 text-xs font-medium text-[#94A3B8] hover:text-[#35D6C5] hover:border-[#35D6C5]/30 transition-colors cursor-pointer"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>3D Intro</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#0B1220] text-[#F2F5F7] flex">
      {/* Desktop Compact Sidebar */}
      <aside className="hidden lg:block w-56 shrink-0 border-r border-white/[0.08] bg-[#111C2E]/70">
        <div className="sticky top-0 h-screen">{SidebarContent}</div>
      </aside>

      {/* Mobile / Tablet Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/70"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <div className="relative z-50 w-64 bg-[#111C2E] border-r border-white/[0.08] h-full">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation menu"
              className="absolute right-3 top-4 rounded-lg p-1.5 text-[#94A3B8] hover:text-[#F2F5F7]"
            >
              <X className="h-5 w-5" />
            </button>
            {SidebarContent}
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 border-b border-white/[0.08] bg-[#0B1220]/90 backdrop-blur-md">
          <div className="mx-auto max-w-6xl px-4 sm:px-8 py-3 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileOpen(true)}
                aria-label="Open navigation menu"
                className="lg:hidden rounded-lg border border-white/[0.08] bg-[#111C2E] p-2 text-[#94A3B8] hover:text-[#F2F5F7]"
              >
                <Menu className="h-4 w-4" />
              </button>
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-medium ${
                    artifactsReady
                      ? "border-[#35D6C5]/30 bg-[#35D6C5]/10 text-[#35D6C5]"
                      : "border-amber-400/30 bg-amber-400/10 text-amber-300"
                  }`}
                >
                  <Activity className="h-3 w-3" />
                  <span>
                    {artifactsReady
                      ? `Experimental results · ${runId ?? "active"}`
                      : dataStatus || "Awaiting experiment output"}
                  </span>
                </span>
                {datasetRelease && (
                  <span className="hidden sm:inline-block font-mono text-[11px] text-[#94A3B8]">
                    Release {datasetRelease}
                  </span>
                )}
              </div>
            </div>

            <div className="text-[11px] text-[#94A3B8]">
              Research & surveillance exploration ·{" "}
              <span className="text-[#F2F5F7]/85">Not for clinical diagnosis or treatment.</span>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 sm:px-8 py-8">{children}</main>

        <footer className="border-t border-white/[0.08] px-6 py-4 text-center text-[11px] text-[#94A3B8]">
          BioResist-AI · University of Mumbai Aavishkar 2026–27 (Pure Sciences) · Read-Only Artifact Interface · Research Only
        </footer>
      </div>
    </div>
  );
};
