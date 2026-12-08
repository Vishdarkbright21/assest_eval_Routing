import type { AnalyzeRequest, AnalyzeResponse, HeatmapResponse, LocationInput } from "@/types/api";

const API_BASE = import.meta.env.VITE_API_URL || "";

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.error?.message) message = err.error.message;
    } catch {
      // ignore parse error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export async function geocodeAddress(query: string, signal?: AbortSignal): Promise<LocationInput[]> {
  if (query.trim().length < 2) return [];
  const res = await fetch(`${API_BASE}/api/geocode?q=${encodeURIComponent(query)}`, { signal });
  return handleResponse<LocationInput[]>(res);
}

export async function analyzeRoutes(payload: AnalyzeRequest): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse<AnalyzeResponse>(res);
}

export async function fetchHeatmap(analysisId: string): Promise<HeatmapResponse> {
  const res = await fetch(`${API_BASE}/api/analysis/${encodeURIComponent(analysisId)}/heatmap`);
  return handleResponse<HeatmapResponse>(res);
}
