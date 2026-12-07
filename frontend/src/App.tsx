import { useState } from "react";
import { AppShell, type NavSection } from "./components/AppShell";
import { SplashScreen } from "./components/SplashScreen";
import { EmptyExperimentState, ErrorState, LoadingSkeleton } from "./components/ui/StateViews";
import { useExperimentData } from "./hooks/useExperimentData";
import { AboutResearchModule } from "./modules/AboutResearchModule";
import { GenomicEvidenceModule } from "./modules/GenomicEvidenceModule";
import { ModelPerformanceModule } from "./modules/ModelPerformanceModule";
import { OverviewModule } from "./modules/OverviewModule";
import { ReliabilityAuditModule } from "./modules/ReliabilityAuditModule";
import { ResistancePatternsModule } from "./modules/ResistancePatternsModule";
import { SampleAnalysisModule } from "./modules/SampleAnalysisModule";

const SPLASH_SEEN_KEY = "bioresist_splash_seen";

export function App() {
  const [showSplash, setShowSplash] = useState<boolean>(() => {
    try {
      return window.sessionStorage.getItem(SPLASH_SEEN_KEY) !== "1";
    } catch {
      return true;
    }
  });
  const [activeSection, setActiveSection] = useState<NavSection>("overview");
  const [selectedSampleId, setSelectedSampleId] = useState<string | null>(null);
  const [queueMarkerFilter, setQueueMarkerFilter] = useState<string | null>(null);

  const {
    health,
    metadata,
    metrics,
    calibration,
    sensitivity,
    patterns,
    loading,
    error,
    artifactsReady,
  } = useExperimentData();

  const handleEnterPlatform = () => {
    try {
      window.sessionStorage.setItem(SPLASH_SEEN_KEY, "1");
    } catch {
      // ignore storage errors
    }
    setShowSplash(false);
  };

  const datasetRelease = metadata?.dataset_provenance?.release as string | undefined;

  return (
    <>
      {showSplash && (
        <SplashScreen
          onEnter={handleEnterPlatform}
          organism={metrics?.organism ?? "Escherichia coli"}
          antibiotic={
            metrics?.antibiotic_name
              ? `${metrics.antibiotic_name} (${metrics.antibiotic_ontology})`
              : "Tetracycline (ARO_0000051)"
          }
          runId={health?.active_run_id ?? null}
        />
      )}

      <AppShell
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        artifactsReady={artifactsReady}
        dataStatus={health?.data_status ?? "Awaiting experiment output"}
        runId={health?.active_run_id ?? null}
        datasetRelease={datasetRelease}
        organism={metrics?.organism ?? "Escherichia coli"}
        antibioticLabel={
          metrics?.antibiotic_name
            ? `${metrics.antibiotic_name} (${metrics.antibiotic_ontology})`
            : "Tetracycline (ARO_0000051)"
        }
        onReplaySplash={() => setShowSplash(true)}
      >
        {loading && <LoadingSkeleton />}
        {!loading && error && (
          <ErrorState
            message={`API unavailable (${error}). Ensure the read-only FastAPI backend is running.`}
          />
        )}
        {!loading && !error && !artifactsReady && activeSection !== "about-research" && (
          <EmptyExperimentState />
        )}
        {!loading && !error && !artifactsReady && activeSection === "about-research" && (
          <AboutResearchModule metadata={metadata} metrics={metrics} />
        )}

        {!loading && !error && artifactsReady && metrics && calibration && metadata && (
          <>
            {activeSection === "overview" && (
              <OverviewModule
                metrics={metrics}
                metadata={metadata}
                onNavigate={setActiveSection}
              />
            )}
            {activeSection === "sample-analysis" && (
              <SampleAnalysisModule initialSampleId={selectedSampleId} />
            )}
            {activeSection === "model-performance" && (
              <ModelPerformanceModule metrics={metrics} calibration={calibration} />
            )}
            {activeSection === "genomic-evidence" && (
              <GenomicEvidenceModule
                metrics={metrics}
                sensitivity={sensitivity}
                onInspectDiscordance={(cat) => {
                  setQueueMarkerFilter(cat);
                  setActiveSection("reliability-audit");
                }}
              />
            )}
            {activeSection === "reliability-audit" && (
              <ReliabilityAuditModule
                metrics={metrics}
                calibration={calibration}
                initialMarkerFilter={queueMarkerFilter}
                onSelectSample={(id) => {
                  setSelectedSampleId(id);
                  setActiveSection("sample-analysis");
                }}
              />
            )}
            {activeSection === "resistance-patterns" && (
              <ResistancePatternsModule patternsResp={patterns} />
            )}
            {activeSection === "about-research" && (
              <AboutResearchModule metadata={metadata} metrics={metrics} />
            )}
          </>
        )}
      </AppShell>
    </>
  );
}

export default App;
