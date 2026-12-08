import { RISK_COLORS, RISK_LABELS } from "@/lib/constants";
import { formatLocalTime } from "@/lib/formatters";
import type { Checkpoint } from "@/types/api";

interface CheckpointTableProps {
  checkpoints: Checkpoint[];
  selectedCheckpoint: Checkpoint | null;
  onSelect: (cp: Checkpoint) => void;
}

export function CheckpointTable({
  checkpoints,
  selectedCheckpoint,
  onSelect,
}: CheckpointTableProps) {
  if (!checkpoints.length) return null;

  return (
    <div className="border border-slate-200 rounded-lg overflow-hidden bg-white">
      <div className="px-3 py-2 bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-700">
        Checkpoints ({checkpoints.length})
      </div>
      <div className="max-h-60 overflow-y-auto divide-y divide-slate-100">
        {checkpoints.map((cp) => {
          const level = cp.risk ? cp.risk.level : (-1 as const);
          const color = RISK_COLORS[level];
          const label = cp.risk ? cp.risk.label : RISK_LABELS[-1];
          const isSelected = selectedCheckpoint?.index === cp.index;

          return (
            <button
              key={cp.index}
              type="button"
              onClick={() => onSelect(cp)}
              className={`w-full text-left px-3 py-2 text-xs flex items-center justify-between gap-2 hover:bg-slate-50 transition cursor-pointer ${
                isSelected ? "bg-blue-50/70" : ""
              }`}
            >
              <div className="min-w-0">
                <div className="font-medium text-slate-800">
                  Mi {cp.mile.toFixed(0)} · {formatLocalTime(cp.eta_utc, cp.utc_offset_sec)}
                </div>
                {cp.weather && (
                  <div className="text-[11px] text-slate-500 truncate">
                    Wind {cp.weather.wind_mph} mph · Rain {cp.weather.rain_in_hr} in · Snow{" "}
                    {cp.weather.snow_in_hr} in
                  </div>
                )}
              </div>
              <span
                className="px-2 py-0.5 rounded-full text-[10px] font-semibold text-white shrink-0"
                style={{ backgroundColor: color }}
              >
                {label}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
