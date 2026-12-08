import { Star } from "lucide-react";
import { RISK_COLORS, ROUTE_IDENTITY_COLORS } from "@/lib/constants";
import { formatDuration, formatLocalTime } from "@/lib/formatters";
import type { RouteResult } from "@/types/api";

interface RouteCardListProps {
  routes: RouteResult[];
  recommendedRouteId: string;
  selectedRouteId: string | null;
  onSelect: (id: string) => void;
}

export function RouteCardList({
  routes,
  recommendedRouteId,
  selectedRouteId,
  onSelect,
}: RouteCardListProps) {
  const fastestSec = Math.min(...routes.map((r) => r.duration_sec));

  return (
    <div className="space-y-2">
      {routes.map((route, idx) => {
        const isSelected = route.id === selectedRouteId;
        const isRecommended = route.id === recommendedRouteId;
        const isFastest = route.duration_sec === fastestSec;
        const identityColor = ROUTE_IDENTITY_COLORS[idx % ROUTE_IDENTITY_COLORS.length];
        const m = route.metrics;
        const total = Math.max(
          1,
          m.low_miles + m.moderate_miles + m.high_miles + m.severe_miles + m.no_travel_miles
        );
        const lastCp = route.checkpoints[route.checkpoints.length - 1];
        const arrivalLabel = formatLocalTime(route.arrival_utc, lastCp?.utc_offset_sec ?? 0);

        return (
          <button
            key={route.id}
            type="button"
            onClick={() => onSelect(route.id)}
            className={`w-full text-left p-3 rounded-lg border transition cursor-pointer ${
              isSelected
                ? "border-blue-600 bg-blue-50/40 ring-1 ring-blue-600"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: identityColor }}
                />
                <span className="text-sm font-semibold text-slate-900 truncate">
                  {route.summary}
                </span>
              </div>
              <div className="flex items-center gap-1 shrink-0">
                {isRecommended && (
                  <span className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 text-[10px] font-semibold">
                    <Star className="w-2.5 h-2.5 fill-emerald-700" /> Best
                  </span>
                )}
                {isFastest && (
                  <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-medium">
                    Fastest
                  </span>
                )}
                {route.blocked && (
                  <span className="px-1.5 py-0.5 rounded bg-purple-100 text-purple-900 text-[10px] font-semibold">
                    Blocked
                  </span>
                )}
              </div>
            </div>

            <div className="mt-1.5 flex items-center justify-between text-xs text-slate-600">
              <span>
                {formatDuration(route.duration_sec)} · {route.distance_mi.toFixed(0)} mi
              </span>
              <span>Arr {arrivalLabel}</span>
            </div>

            {/* Stacked risk-mile bar */}
            <div className="mt-2 h-2 w-full rounded-full overflow-hidden flex bg-slate-100">
              {[
                { val: m.low_miles, color: RISK_COLORS[0] },
                { val: m.moderate_miles, color: RISK_COLORS[1] },
                { val: m.high_miles, color: RISK_COLORS[2] },
                { val: m.severe_miles, color: RISK_COLORS[3] },
                { val: m.no_travel_miles, color: RISK_COLORS[4] },
              ].map(
                (seg, i) =>
                  seg.val > 0 && (
                    <div
                      key={i}
                      style={{ width: `${(seg.val / total) * 100}%`, backgroundColor: seg.color }}
                      title={`${seg.val.toFixed(1)} mi`}
                    />
                  )
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
}
