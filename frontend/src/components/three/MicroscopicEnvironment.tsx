import React from "react";
import type { BacteriaSceneMode } from "./biologyAssets";

export const StaticBacteriaIllustration: React.FC<{
  mode?: BacteriaSceneMode;
  className?: string;
}> = ({ mode = "overview", className = "w-full max-w-md mx-auto" }) => (
  <svg viewBox="0 0 460 240" className={className} aria-hidden="true">
    <defs>
      <radialGradient id={`glow-${mode}`} cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#35D6C5" stopOpacity="0.22" />
        <stop offset="70%" stopColor="#111C2E" stopOpacity="0.06" />
        <stop offset="100%" stopColor="#0B1220" stopOpacity="0" />
      </radialGradient>
      <linearGradient id={`rod-${mode}`} x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#1e4961" />
        <stop offset="55%" stopColor="#11283c" />
        <stop offset="100%" stopColor="#0d1e2f" />
      </linearGradient>
    </defs>
    <circle cx="240" cy="120" r="110" fill={`url(#glow-${mode})`} />
    <path d="M 125 110 C 85 95, 65 125, 25 105" fill="none" stroke="#35D6C5" strokeOpacity="0.5" strokeWidth="1.8" strokeLinecap="round" />
    <path d="M 130 132 C 85 155, 65 130, 22 152" fill="none" stroke="#35D6C5" strokeOpacity="0.4" strokeWidth="1.5" strokeLinecap="round" />
    <path d="M 160 88 C 130 58, 95 75, 58 50" fill="none" stroke="#B7F34A" strokeOpacity="0.35" strokeWidth="1.4" strokeLinecap="round" />
    <rect x="128" y="82" width="210" height="76" rx="38" fill={`url(#rod-${mode})`} stroke="#35D6C5" strokeOpacity="0.7" strokeWidth="1.8" />
    {mode === "genomic" && (
      <path d="M 165 120 Q 190 100 215 120 T 265 120 T 305 120" fill="none" stroke="#B7F34A" strokeOpacity="0.75" strokeWidth="1.8" />
    )}
    {mode === "reliability" && (
      <ellipse cx="233" cy="120" rx="135" ry="62" fill="none" stroke="#35D6C5" strokeOpacity="0.3" strokeDasharray="4 4" />
    )}
  </svg>
);

export const MicroscopicEnvironment: React.FC<{
  title?: string;
  caption?: string;
  heightClass?: string;
  children: React.ReactNode;
}> = ({ title, caption, heightClass = "h-56", children }) => (
  <div className="rounded-xl border border-white/[0.08] bg-[#0B1220] overflow-hidden">
    <div
      className={`relative w-full ${heightClass}`}
      style={{
        background:
          "radial-gradient(circle at 50% 48%, rgba(53,214,197,0.12) 0%, rgba(17,28,46,0.4) 52%, rgba(11,18,32,0.96) 90%)",
      }}
    >
      {children}
      {title && (
        <div className="pointer-events-none absolute top-3 left-3 rounded-md bg-[#0B1220]/75 border border-white/10 px-2.5 py-1 text-[11px] font-medium text-[#35D6C5]">
          {title}
        </div>
      )}
    </div>
    {caption && (
      <div className="border-t border-white/[0.08] bg-[#111C2E]/80 px-3.5 py-2 text-[11px] text-[#94A3B8]">
        {caption}
      </div>
    )}
  </div>
);
