export type RiskLevel = 0 | 1 | 2 | 3 | 4;

export interface LocationInput {
  lat: number;
  lng: number;
  label: string;
}

export interface CheckpointWeather {
  wind_mph: number;
  gust_mph: number | null;
  rain_in_hr: number;
  snow_in_hr: number;
}

export interface CheckpointRisk {
  level: RiskLevel;
  label: string;
  drivers: string[];
  load_rule: string | null;
}

export interface Checkpoint {
  index: number;
  mile: number;
  lat: number;
  lng: number;
  eta_utc: string;
  utc_offset_sec: number;
  weather: CheckpointWeather | null;
  risk: CheckpointRisk | null;
}

export interface RouteMetrics {
  no_travel_miles: number;
  severe_miles: number;
  high_miles: number;
  moderate_miles: number;
  low_miles: number;
  avg_risk: number;
  unknown_miles: number;
}

export interface RouteResult {
  id: string;
  summary: string;
  distance_mi: number;
  duration_sec: number;
  arrival_utc: string;
  blocked: boolean;
  rank: number;
  metrics: RouteMetrics;
  geometry: GeoJSON.LineString;
  segments: GeoJSON.FeatureCollection;
  checkpoints: Checkpoint[];
}

export interface AnalyzeRequest {
  origin: LocationInput;
  destination: LocationInput;
  departure_time: string;
  load_weight_lb: number;
  interval_miles: "auto" | "10" | "25" | "50";
}

export interface AnalyzeResponse {
  analysis_id: string;
  recommended_route_id: string;
  explanation: string;
  warnings: string[];
  routes: RouteResult[];
}

export interface HeatmapPoint {
  lat: number;
  lng: number;
  risks: number[];
}

export interface HeatmapResponse {
  hours: number;
  departure_utc: string;
  utc_offset_sec: number;
  points: HeatmapPoint[];
}
