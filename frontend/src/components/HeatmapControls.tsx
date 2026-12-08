import { useEffect, useRef, useState } from "react";
import * as Slider from "@radix-ui/react-slider";
import { Pause, Play } from "lucide-react";
import { formatOffsetHourLabel } from "@/lib/formatters";

interface HeatmapControlsProps {
  heatmapOn: boolean;
  onToggle: (on: boolean) => void;
  isLoading: boolean;
  hasData: boolean;
  departureUtc: string;
  utcOffsetSec: number;
  onHourChange: (hour: number) => void;
}

export function HeatmapControls({
  heatmapOn,
  onToggle,
  isLoading,
  hasData,
  departureUtc,
  utcOffsetSec,
  onHourChange,
}: HeatmapControlsProps) {
  const [hour, setHour] = useState(0);
  const [playing, setPlaying] = useState(false);
  const rafRef = useRef<number | null>(null);

  const handleSliderChange = (val: number[]) => {
    const h = val[0] ?? 0;
    setHour(h);
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    rafRef.current = requestAnimationFrame(() => onHourChange(h));
  };

  useEffect(() => {
    if (!playing || !heatmapOn || !hasData) return;
    const id = setInterval(() => {
      setHour((prev) => {
        const next = (prev + 1) % 49;
        onHourChange(next);
        return next;
      });
    }, 350);
    return () => clearInterval(id);
  }, [playing, heatmapOn, hasData, onHourChange]);

  const timeLabel = departureUtc
    ? formatOffsetHourLabel(departureUtc, utcOffsetSec, hour)
    : `+${hour}h`;

  return (
    <div className="bg-white/95 backdrop-blur border border-slate-200 rounded-xl shadow-lg px-4 py-2.5 flex items-center gap-4 max-w-xl w-full">
      <label className="flex items-center gap-2 text-xs font-semibold text-slate-800 cursor-pointer shrink-0">
        <input
          type="checkbox"
          checked={heatmapOn}
          onChange={(e) => {
            onToggle(e.target.checked);
            if (!e.target.checked) setPlaying(false);
          }}
          className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
        />
        Heatmap
      </label>

      {heatmapOn && (
        <>
          <button
            type="button"
            disabled={!hasData}
            onClick={() => setPlaying((p) => !p)}
            aria-label={playing ? "Pause heatmap animation" : "Play heatmap animation"}
            className="p-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 disabled:opacity-50 text-slate-700 cursor-pointer"
          >
            {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
          </button>

          <Slider.Root
            className="relative flex items-center select-none touch-none w-full h-5"
            value={[hour]}
            max={48}
            step={1}
            disabled={!hasData}
            onValueChange={handleSliderChange}
            aria-label="Heatmap forecast hour"
            aria-valuetext={timeLabel}
          >
            <Slider.Track className="bg-slate-200 relative grow rounded-full h-1.5">
              <Slider.Range className="absolute bg-blue-600 rounded-full h-full" />
            </Slider.Track>
            <Slider.Thumb className="block w-4 h-4 bg-white border-2 border-blue-600 rounded-full shadow focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-grab" />
          </Slider.Root>

          <span className="text-xs font-medium text-slate-700 whitespace-nowrap shrink-0 min-w-[130px] text-right">
            {isLoading ? "Loading..." : timeLabel}
          </span>
        </>
      )}
    </div>
  );
}
