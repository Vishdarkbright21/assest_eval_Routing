import { useMutation, useQuery } from "@tanstack/react-query";
import { analyzeRoutes, fetchHeatmap } from "@/lib/api";
import type { AnalyzeRequest } from "@/types/api";

export function useAnalyze() {
  return useMutation({
    mutationFn: (payload: AnalyzeRequest) => analyzeRoutes(payload),
  });
}

export function useHeatmap(analysisId: string | null) {
  return useQuery({
    queryKey: ["heatmap", analysisId],
    queryFn: () => fetchHeatmap(analysisId!),
    enabled: Boolean(analysisId),
    staleTime: Infinity,
    retry: 1,
  });
}
