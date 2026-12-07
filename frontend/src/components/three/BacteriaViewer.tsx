import React, { Suspense, useState } from "react";
import { Eye, Layers, RotateCcw, ZoomIn, ZoomOut } from "lucide-react";
import type { BacteriaSceneMode } from "./biologyAssets";
import { MicroscopicEnvironment, StaticBacteriaIllustration } from "./MicroscopicEnvironment";

const LazyBacteriaScene = React.lazy(() => import("./BacteriaScene"));

interface BacteriaViewerProps {
  mode: BacteriaSceneMode;
  title?: string;
  caption?: string;
  heightClass?: string;
  interactive?: boolean;
  reliabilityTint?: "reliable" | "needs_review" | "ood" | "data_quality";
  showControls?: boolean;
}

export const BacteriaViewer: React.FC<BacteriaViewerProps> = ({
  mode,
  title,
  caption = "Conceptual E. coli visualization — not an isolate-specific reconstruction.",
  heightClass = "h-56",
  interactive = false,
  reliabilityTint = "reliable",
  showControls = false,
}) => {
  const [webglFailed, setWebglFailed] = useState(false);
  const [showMembrane, setShowMembrane] = useState(true);
  const [showSurfacePili, setShowSurfacePili] = useState(true);
  const [highlightRegion, setHighlightRegion] = useState(mode === "genomic");
  const [zoomLevel, setZoomLevel] = useState(1.0);
  const [resetSignal, setResetSignal] = useState(0);

  return (
    <div className="space-y-2.5">
      <MicroscopicEnvironment title={title} caption={caption} heightClass={heightClass}>
        {webglFailed ? (
          <div className="flex h-full items-center justify-center p-4">
            <StaticBacteriaIllustration mode={mode} />
          </div>
        ) : (
          <Suspense
            fallback={
              <div className="flex h-full items-center justify-center p-4">
                <StaticBacteriaIllustration mode={mode} />
              </div>
            }
          >
            <LazyBacteriaScene
              mode={mode}
              interactive={interactive}
              showMembrane={showMembrane}
              showSurfacePili={showSurfacePili}
              highlightRegion={highlightRegion}
              reliabilityTint={reliabilityTint}
              zoomLevel={zoomLevel}
              resetSignal={resetSignal}
              onWebglError={() => setWebglFailed(true)}
            />
          </Suspense>
        )}
      </MicroscopicEnvironment>

      {showControls && !webglFailed && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setShowMembrane((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 transition-colors cursor-pointer ${
                showMembrane
                  ? "border-[#35D6C5]/40 bg-[#35D6C5]/10 text-[#35D6C5]"
                  : "border-white/10 bg-[#111C2E] text-[#94A3B8]"
              }`}
            >
              <Layers className="h-3 w-3" />
              <span>Membrane</span>
            </button>
            <button
              type="button"
              onClick={() => setShowSurfacePili((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 transition-colors cursor-pointer ${
                showSurfacePili
                  ? "border-[#35D6C5]/40 bg-[#35D6C5]/10 text-[#35D6C5]"
                  : "border-white/10 bg-[#111C2E] text-[#94A3B8]"
              }`}
            >
              <span>Pili</span>
            </button>
            <button
              type="button"
              onClick={() => setHighlightRegion((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 transition-colors cursor-pointer ${
                highlightRegion
                  ? "border-[#B7F34A]/40 bg-[#B7F34A]/10 text-[#B7F34A]"
                  : "border-white/10 bg-[#111C2E] text-[#94A3B8]"
              }`}
            >
              <Eye className="h-3 w-3" />
              <span>Conceptual Region</span>
            </button>
          </div>
          <div className="flex items-center gap-1">
            <button
              type="button"
              aria-label="Zoom out"
              onClick={() => setZoomLevel((z) => Math.max(0.7, Number((z - 0.15).toFixed(2))))}
              className="rounded-lg border border-white/10 bg-[#111C2E] p-1 text-[#94A3B8] hover:text-[#F2F5F7] cursor-pointer"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              aria-label="Zoom in"
              onClick={() => setZoomLevel((z) => Math.min(1.6, Number((z + 0.15).toFixed(2))))}
              className="rounded-lg border border-white/10 bg-[#111C2E] p-1 text-[#94A3B8] hover:text-[#F2F5F7] cursor-pointer"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              aria-label="Reset 3D view"
              onClick={() => {
                setZoomLevel(1.0);
                setResetSignal((n) => n + 1);
              }}
              className="rounded-lg border border-white/10 bg-[#111C2E] p-1 text-[#94A3B8] hover:text-[#F2F5F7] cursor-pointer"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
