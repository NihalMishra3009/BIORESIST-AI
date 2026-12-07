import React from "react";

interface ResearchCardProps {
  children: React.ReactNode;
  className?: string;
}

export const ResearchCard: React.FC<ResearchCardProps> = ({ children, className = "" }) => (
  <div
    className={`rounded-xl bg-[#111C2E] border border-white/[0.08] p-6 transition-colors hover:border-white/15 ${className}`}
  >
    {children}
  </div>
);

export const SectionTransition: React.FC<{ sectionKey: string; children: React.ReactNode }> = ({
  sectionKey,
  children,
}) => (
  <div key={sectionKey} className="animate-fade-in">
    {children}
  </div>
);
