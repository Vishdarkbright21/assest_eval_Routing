import { useCallback, useRef } from "react";
import { CloudLightning } from "lucide-react";
import { CheckpointTable } from "@/components/CheckpointTable";
import { HeatmapControls } from "@/components/HeatmapControls";
import { MapView } from "@/components/MapView";
import { RecommendationBanner } from "@/components/RecommendationBanner";
import { RouteCardList } from "@/components/RouteCardList";
import { TripForm } from "@/components/TripForm";
import { useAnalyze, useHeatmap } from "@/hooks/useAnalyze";
import { useAppStore } from "@/store/useAppStore";
import type { AnalyzeRequest } from "@/types/api";

export function App() {
  const analyzeMutation = useAnalyze();
  const data = analyzeMutation.data;
  const heatmapQuery = useHeatmap(data?.analysis_id ?? null);

  const {
    selectedRouteId,
    selectedCheckpoint,
    heatmapOn,
    setSelectedRouteId,
    setSelectedCheckpoint,
    setHeatmapOn,
  } = useAppStore();

  const heatmapHourRef = useRef(0);
  const heatmapUpdaterRef = useRef<((hour: number) => void) | null>(null);

  const handleAnalyze = (payload: AnalyzeRequest) => {
    analyzeMutation.mutate(payload, {
      onSuccess: (res) => {
        setSelectedRouteId(res.recommended_route_id);
      },
    });
  };

  const handleHourChange = useCallback((hour: number) => {
    heatmapHourRef.current = hour;
    heatmapUpdaterRef.current?.(hour);
  }, []);

  const activeRoute =
    data?.routes.find((r) => r.id === selectedRouteId) ?? data?.routes[0] ?? null;

  return (
    <div className="h-screen w-screen flex flex-col overflow-hidden bg-slate-50">
      <header className="h-12 px-4 bg-white border-b border-slate-200 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2">
          <CloudLightning className="w-5 h-5 text-blue-600" />
          <span className="font-bold text-slate-900 tracking-tight">evaluation_route_assestment</span>
          <span className="text-xs text-slate-500 hidden sm:inline">
            Weather-Aware Truck Routing
          </span>
        </div>
      </header>

      <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
        <aside className="w-full md:w-[380px] shrink-0 bg-white border-r border-slate-200 overflow-y-auto p-4 space-y-4">
          <TripForm onSubmit={handleAnalyze} isLoading={analyzeMutation.isPending} />

          {analyzeMutation.isError && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-800 text-xs">
              {analyzeMutation.error.message}
            </div>
          )}

          {data && (
            <div className="space-y-4 pt-2 border-t border-slate-200">
              <RecommendationBanner
                explanation={data.explanation}
                warnings={data.warnings}
                allBlocked={data.routes.every((r) => r.blocked)}
              />
              <RouteCardList
                routes={data.routes}
                recommendedRouteId={data.recommended_route_id}
                selectedRouteId={activeRoute?.id ?? null}
                onSelect={setSelectedRouteId}
              />
              {activeRoute && (
                <CheckpointTable
                  checkpoints={activeRoute.checkpoints}
                  selectedCheckpoint={selectedCheckpoint}
                  onSelect={setSelectedCheckpoint}
                />
              )}
            </div>
          )}
        </aside>

        <main className="flex-1 relative min-h-[300px]">
          <MapView
            routes={data?.routes ?? []}
            selectedRouteId={activeRoute?.id ?? null}
            selectedCheckpoint={selectedCheckpoint}
            onSelectRoute={setSelectedRouteId}
            onSelectCheckpoint={setSelectedCheckpoint}
            heatmapData={heatmapQuery.data}
            heatmapOn={heatmapOn}
            heatmapHourRef={heatmapHourRef}
            heatmapUpdaterRef={heatmapUpdaterRef}
          />

          {data && (
            <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-20 px-4 w-full flex justify-center pointer-events-none">
              <div className="pointer-events-auto w-full max-w-xl flex justify-center">
                <HeatmapControls
                  heatmapOn={heatmapOn}
                  onToggle={setHeatmapOn}
                  isLoading={heatmapQuery.isLoading}
                  hasData={Boolean(heatmapQuery.data)}
                  departureUtc={heatmapQuery.data?.departure_utc ?? ""}
                  utcOffsetSec={heatmapQuery.data?.utc_offset_sec ?? 0}
                  onHourChange={handleHourChange}
                />
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
