import { AlertTriangle, CheckCircle2 } from "lucide-react";

interface RecommendationBannerProps {
  explanation: string;
  warnings: string[];
  allBlocked: boolean;
}

export function RecommendationBanner({
  explanation,
  warnings,
  allBlocked,
}: RecommendationBannerProps) {
  return (
    <div className="space-y-2">
      <div
        className={`p-3 rounded-lg border text-xs ${
          allBlocked
            ? "bg-red-50 border-red-200 text-red-900"
            : "bg-emerald-50 border-emerald-200 text-emerald-900"
        }`}
      >
        <div className="flex items-start gap-2">
          {allBlocked ? (
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
          )}
          <div>
            <p className="font-semibold">
              {allBlocked ? "All Routes Blocked" : "Recommended Route"}
            </p>
            <p className="mt-0.5 leading-relaxed">{explanation}</p>
          </div>
        </div>
      </div>

      {warnings.map((w, i) => (
        <div
          key={i}
          className="px-3 py-2 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-start gap-2"
        >
          <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
          <span>{w}</span>
        </div>
      ))}
    </div>
  );
}
