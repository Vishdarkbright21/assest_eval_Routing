import type { RiskLevel } from "@/types/api";

export const RISK_COLORS: Record<RiskLevel | -1, string> = {
  0: "#22C55E", // Low
  1: "#EAB308", // Moderate
  2: "#F97316", // High
  3: "#DC2626", // Severe
  4: "#6B21A8", // No Travel
  [-1]: "#9CA3AF", // Unknown
};

export const RISK_LABELS: Record<RiskLevel | -1, string> = {
  0: "Low",
  1: "Moderate",
  2: "High",
  3: "Severe",
  4: "No Travel",
  [-1]: "Unknown",
};

export const ROUTE_IDENTITY_COLORS = ["#2563EB", "#7C3AED", "#0D9488"] as const;

export const QUICK_WEIGHTS = [10_000, 30_000, 45_000, 80_000] as const;

export const EXAMPLE_TRIPS = [
  {
    label: "Denver to Chicago",
    origin: { lat: 39.7392, lng: -104.9903, label: "Denver, CO" },
    destination: { lat: 41.8781, lng: -87.6298, label: "Chicago, IL" },
    weight: 42000,
  },
  {
    label: "Dallas to Denver",
    origin: { lat: 32.7767, lng: -96.797, label: "Dallas, TX" },
    destination: { lat: 39.7392, lng: -104.9903, label: "Denver, CO" },
    weight: 45000,
  },
  {
    label: "Seattle to Boise",
    origin: { lat: 47.6062, lng: -122.3321, label: "Seattle, WA" },
    destination: { lat: 43.615, lng: -116.2023, label: "Boise, ID" },
    weight: 28000,
  },
] as const;
