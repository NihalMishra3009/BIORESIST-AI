import React, { Suspense, useState } from "react";
import { ArrowRight } from "lucide-react";
import { StaticBacteriaIllustration } from "./three/MicroscopicEnvironment";

const LazyBacteriaScene = React.lazy(() => import("./three/BacteriaScene"));

interface SplashScreenProps {
  onEnter: () => void;
  organism?: string;
  antibiotic?: string;
  runId?: string | null;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({
  onEnter,
  organism = "Escherichia coli",
  antibiotic = "Tetracycline (ARO_0000051)",
  runId,
}) => {
  const [webglFailed, setWebglFailed] = useState(false);
  const [exiting, setExiting] = useState(false);

  const handleExplore = () => {
    setExiting(true);
    window.setTimeout(onEnter, 240);
  };

  return (
    <div
      className={`fixed inset-0 z-50 overflow-hidden bg-[#0B1220] text-[#F2F5F7] transition-opacity duration-300 ${
        exiting ? "opacity-0 pointer-events-none" : "opacity-100"
      }`}
      role="dialog"
      aria-modal="true"
      aria-label="BioResist-AI Introductory Experience"
    >
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "radial-gradient(circle at 68% 48%, rgba(53,214,197,0.14) 0%, rgba(17,28,46,0.45) 42%, rgba(11,18,32,0.98) 78%)",
        }}
      />

      {/* Fullscreen Reusable 3D E. coli Scene */}
      <div className="absolute inset-0 w-full h-full" aria-hidden="true">
        {webglFailed ? (
          <div className="flex h-full items-center justify-center lg:justify-end lg:pr-16 opacity-85">
            <StaticBacteriaIllustration mode="splash" className="w-full max-w-2xl" />
          </div>
        ) : (
          <Suspense
            fallback={
              <div className="flex h-full items-center justify-center lg:justify-end lg:pr-16 opacity-85">
                <StaticBacteriaIllustration mode="splash" className="w-full max-w-2xl" />
              </div>
            }
          >
            <LazyBacteriaScene mode="splash" onWebglError={() => setWebglFailed(true)} />
          </Suspense>
        )}
      </div>

      {/* Editorial Foreground */}
      <div className="relative z-10 mx-auto flex h-full max-w-7xl flex-col justify-between px-6 py-10 sm:px-12">
        <div className="flex items-center justify-between">
          <div className="inline-flex items-center gap-2.5 rounded-full border border-[#35D6C5]/25 bg-[#111C2E]/80 px-3.5 py-1.5 text-xs font-medium text-[#35D6C5]">
            <span className="h-2 w-2 rounded-full bg-[#B7F34A]" />
            <span>
              {organism} · {antibiotic}
            </span>
          </div>
          {runId && (
            <span className="hidden sm:inline-block font-mono text-xs text-[#94A3B8]">
              Run: {runId}
            </span>
          )}
        </div>

        <div className="max-w-xl animate-splash-rise">
          <div className="text-xs font-semibold uppercase tracking-[0.26em] text-[#35D6C5]">
            University of Mumbai · Aavishkar 2026–27
          </div>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-[#F2F5F7] sm:text-6xl">
            BioResist-AI
          </h1>
          <p className="mt-4 text-lg text-[#94A3B8] sm:text-xl leading-relaxed">
            Evidence-Aware Genomic Research for Antibiotic Resistance
          </p>
          <p className="mt-3 font-mono text-sm tracking-wide text-[#B7F34A]">
            Investigate. Interpret. Audit.
          </p>

          <div className="mt-8">
            <button
              type="button"
              onClick={handleExplore}
              className="group inline-flex items-center gap-2.5 rounded-xl bg-[#35D6C5] px-6 py-3.5 text-sm font-semibold text-[#0B1220] transition-all hover:bg-[#4de5d5] focus:outline-none focus:ring-2 focus:ring-[#35D6C5] focus:ring-offset-2 focus:ring-offset-[#0B1220] cursor-pointer"
            >
              <span>Explore Research Platform</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-5 text-xs text-[#94A3B8]">
          <span>
            Research and surveillance-support exploration only. Not for clinical diagnosis or treatment.
          </span>
          <span className="font-mono text-[11px] text-[#94A3B8]/80">
            Conceptual 3D E. coli illustration
          </span>
        </div>
      </div>
    </div>
  );
};
