import { create } from "zustand";
import type { Checkpoint } from "@/types/api";

interface AppState {
  selectedRouteId: string | null;
  selectedCheckpoint: Checkpoint | null;
  heatmapOn: boolean;
  showCheckpoints: boolean;
  setSelectedRouteId: (id: string | null) => void;
  setSelectedCheckpoint: (cp: Checkpoint | null) => void;
  setHeatmapOn: (on: boolean) => void;
  setShowCheckpoints: (show: boolean) => void;
}

export const useAppStore = create<AppState>((set) => ({
  selectedRouteId: null,
  selectedCheckpoint: null,
  heatmapOn: false,
  showCheckpoints: true,
  setSelectedRouteId: (id) => set({ selectedRouteId: id, selectedCheckpoint: null }),
  setSelectedCheckpoint: (cp) => set({ selectedCheckpoint: cp }),
  setHeatmapOn: (on) => set({ heatmapOn: on }),
  setShowCheckpoints: (show) => set({ showCheckpoints: show }),
}));
