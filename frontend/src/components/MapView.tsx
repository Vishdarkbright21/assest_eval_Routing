import { useCallback, useEffect, useMemo, useRef } from "react";
import Map, { Layer, Popup, Source, type MapRef } from "react-map-gl";
import type { MapLayerMouseEvent } from "mapbox-gl";
import { RISK_COLORS, RISK_LABELS } from "@/lib/constants";
import { formatLocalTime } from "@/lib/formatters";
import type { Checkpoint, HeatmapResponse, RouteResult } from "@/types/api";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_PUBLIC_TOKEN || "";

interface MapViewProps {
  routes: RouteResult[];
  selectedRouteId: string | null;
  selectedCheckpoint: Checkpoint | null;
  onSelectRoute: (id: string) => void;
  onSelectCheckpoint: (cp: Checkpoint | null) => void;
  heatmapData: HeatmapResponse | undefined;
  heatmapOn: boolean;
  heatmapHourRef: React.MutableRefObject<number>;
  heatmapUpdaterRef: React.MutableRefObject<((hour: number) => void) | null>;
}

export function MapView({
  routes,
  selectedRouteId,
  selectedCheckpoint,
  onSelectRoute,
  onSelectCheckpoint,
  heatmapData,
  heatmapOn,
  heatmapHourRef,
  heatmapUpdaterRef,
}: MapViewProps) {
  const mapRef = useRef<MapRef | null>(null);

  const selectedRoute = useMemo(
    () => routes.find((r) => r.id === selectedRouteId) ?? routes[0] ?? null,
    [routes, selectedRouteId]
  );

  // Fit bounds when routes arrive
  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (!map || routes.length === 0) return;

    let minLng = Infinity,
      minLat = Infinity,
      maxLng = -Infinity,
      maxLat = -Infinity;
    for (const r of routes) {
      for (const [lng, lat] of r.geometry.coordinates) {
        if (lng < minLng) minLng = lng;
        if (lat < minLat) minLat = lat;
        if (lng > maxLng) maxLng = lng;
        if (lat > maxLat) maxLat = lat;
      }
    }
    if (Number.isFinite(minLng)) {
      map.fitBounds(
        [
          [minLng, minLat],
          [maxLng, maxLat],
        ],
        { padding: { top: 48, bottom: 80, left: 48, right: 48 }, duration: 700 }
      );
    }
  }, [routes]);

  // Update heatmap weight on GPU when hour changes
  const updateHeatmapHour = useCallback((hour: number) => {
    heatmapHourRef.current = hour;
    const map = mapRef.current?.getMap();
    if (map && map.getLayer("weather-heatmap")) {
      map.setPaintProperty("weather-heatmap", "heatmap-weight", [
        "/",
        ["at", hour, ["get", "risks"]],
        4,
      ]);
    }
  }, [heatmapHourRef]);

  // Expose imperative updater on window/ref? Parent passes update fn via prop or ref;
  // we also sync whenever heatmapData or heatmapOn changes:
  useEffect(() => {
    heatmapUpdaterRef.current = updateHeatmapHour;
    updateHeatmapHour(heatmapHourRef.current);
    return () => {
      heatmapUpdaterRef.current = null;
    };
  }, [heatmapData, heatmapOn, updateHeatmapHour, heatmapHourRef, heatmapUpdaterRef]);

  const heatmapGeoJson = useMemo<GeoJSON.FeatureCollection>(() => {
    if (!heatmapData) return { type: "FeatureCollection", features: [] };
    return {
      type: "FeatureCollection",
      features: heatmapData.points.map((p) => ({
        type: "Feature",
        properties: { risks: p.risks },
        geometry: { type: "Point", coordinates: [p.lng, p.lat] },
      })),
    };
  }, [heatmapData]);

  const checkpointsGeoJson = useMemo<GeoJSON.FeatureCollection>(() => {
    if (!selectedRoute) return { type: "FeatureCollection", features: [] };
    return {
      type: "FeatureCollection",
      features: selectedRoute.checkpoints.map((cp) => ({
        type: "Feature",
        properties: {
          index: cp.index,
          risk: cp.risk ? cp.risk.level : -1,
        },
        geometry: { type: "Point", coordinates: [cp.lng, cp.lat] },
      })),
    };
  }, [selectedRoute]);

  const handleMapClick = (e: MapLayerMouseEvent) => {
    const feat = e.features?.[0];
    if (!feat) {
      onSelectCheckpoint(null);
      return;
    }
    if (feat.layer?.id === "checkpoints-circle" && selectedRoute) {
      const idx = feat.properties?.index;
      const cp = selectedRoute.checkpoints.find((c) => c.index === idx) ?? null;
      onSelectCheckpoint(cp);
      return;
    }
    if (feat.layer?.id?.startsWith("route-casing-")) {
      const rid = feat.layer.id.replace("route-casing-", "");
      onSelectRoute(rid);
    }
  };

  if (!MAPBOX_TOKEN) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-slate-100 text-slate-600 p-6 text-center">
        <div className="max-w-md space-y-2">
          <p className="font-semibold text-slate-800">Mapbox Token Required</p>
          <p className="text-xs">
            Set <code className="bg-slate-200 px-1 py-0.5 rounded">VITE_MAPBOX_PUBLIC_TOKEN</code>{" "}
            in <code className="bg-slate-200 px-1 py-0.5 rounded">frontend/.env</code> to render
            the interactive Mapbox GL map and GPU weather heatmap.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative w-full h-full">
      <Map
        ref={mapRef}
        mapboxAccessToken={MAPBOX_TOKEN}
        initialViewState={{ longitude: -98.5, latitude: 39.8, zoom: 3.8 }}
        mapStyle="mapbox://styles/mapbox/streets-v12"
        interactiveLayerIds={[
          "checkpoints-circle",
          ...routes.map((r) => `route-casing-${r.id}`),
        ]}
        onClick={handleMapClick}
      >
        {heatmapOn && heatmapData && (
          <Source id="heatmap-src" type="geojson" data={heatmapGeoJson}>
            <Layer
              id="weather-heatmap"
              type="heatmap"
              paint={{
                "heatmap-weight": ["/", ["at", heatmapHourRef.current, ["get", "risks"]], 4],
                "heatmap-intensity": 1.1,
                "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 3, 18, 8, 36, 12, 50],
                "heatmap-opacity": ["interpolate", ["linear"], ["zoom"], 9, 0.75, 13, 0.15],
                "heatmap-color": [
                  "interpolate",
                  ["linear"],
                  ["heatmap-density"],
                  0,
                  "rgba(0,0,0,0)",
                  0.2,
                  "#22C55E",
                  0.4,
                  "#EAB308",
                  0.6,
                  "#F97316",
                  0.8,
                  "#DC2626",
                  1.0,
                  "#6B21A8",
                ],
              }}
            />
          </Source>
        )}

        {routes.map((r) => {
          const isSelected = r.id === selectedRoute?.id;
          return (
            <Source key={r.id} id={`route-src-${r.id}`} type="geojson" data={r.geometry}>
              <Layer
                id={`route-casing-${r.id}`}
                type="line"
                paint={{
                  "line-color": isSelected ? "#1E293B" : "#94A3B8",
                  "line-width": isSelected ? 7 : 4,
                  "line-opacity": isSelected ? 0.85 : 0.4,
                }}
                layout={{ "line-cap": "round", "line-join": "round" }}
              />
            </Source>
          );
        })}

        {selectedRoute && (
          <Source id="selected-segments-src" type="geojson" data={selectedRoute.segments}>
            <Layer
              id="selected-route-segments"
              type="line"
              paint={{
                "line-width": 4.5,
                "line-color": [
                  "match",
                  ["get", "risk"],
                  0,
                  RISK_COLORS[0],
                  1,
                  RISK_COLORS[1],
                  2,
                  RISK_COLORS[2],
                  3,
                  RISK_COLORS[3],
                  4,
                  RISK_COLORS[4],
                  RISK_COLORS[-1],
                ],
              }}
              layout={{ "line-cap": "round", "line-join": "round" }}
            />
          </Source>
        )}

        {selectedRoute && (
          <Source id="checkpoints-src" type="geojson" data={checkpointsGeoJson}>
            <Layer
              id="checkpoints-circle"
              type="circle"
              paint={{
                "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 4, 9, 7],
                "circle-stroke-width": 1.5,
                "circle-stroke-color": "#FFFFFF",
                "circle-color": [
                  "match",
                  ["get", "risk"],
                  0,
                  RISK_COLORS[0],
                  1,
                  RISK_COLORS[1],
                  2,
                  RISK_COLORS[2],
                  3,
                  RISK_COLORS[3],
                  4,
                  RISK_COLORS[4],
                  RISK_COLORS[-1],
                ],
              }}
            />
          </Source>
        )}

        {selectedCheckpoint && (
          <Popup
            longitude={selectedCheckpoint.lng}
            latitude={selectedCheckpoint.lat}
            anchor="bottom"
            onClose={() => onSelectCheckpoint(null)}
            closeOnClick={false}
          >
            <div className="text-xs space-y-1 max-w-[220px]">
              <div className="font-semibold text-slate-900">
                Mile {selectedCheckpoint.mile.toFixed(0)} ·{" "}
                {formatLocalTime(selectedCheckpoint.eta_utc, selectedCheckpoint.utc_offset_sec)}
              </div>
              {selectedCheckpoint.weather ? (
                <div className="text-slate-600">
                  Wind: {selectedCheckpoint.weather.wind_mph} mph
                  {selectedCheckpoint.weather.gust_mph
                    ? ` (gusts ${selectedCheckpoint.weather.gust_mph})`
                    : ""}
                  <br />
                  Rain: {selectedCheckpoint.weather.rain_in_hr} in/hr · Snow:{" "}
                  {selectedCheckpoint.weather.snow_in_hr} in/hr
                </div>
              ) : (
                <div className="text-slate-500">Weather unavailable</div>
              )}
              {selectedCheckpoint.risk && (
                <div className="pt-1 border-t border-slate-100">
                  <span
                    className="inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold text-white"
                    style={{ backgroundColor: RISK_COLORS[selectedCheckpoint.risk.level] }}
                  >
                    {selectedCheckpoint.risk.label}
                  </span>
                  {selectedCheckpoint.risk.drivers.length > 0 && (
                    <ul className="mt-1 text-[11px] text-slate-700 list-disc pl-3.5">
                      {selectedCheckpoint.risk.drivers.map((d, i) => (
                        <li key={i}>{d}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          </Popup>
        )}
      </Map>

      {/* Legend */}
      <div className="absolute bottom-20 left-4 bg-white/95 backdrop-blur border border-slate-200 rounded-lg px-3 py-2 shadow text-[11px] space-y-1">
        <div className="font-semibold text-slate-700">Weather Risk</div>
        <div className="flex flex-wrap gap-2">
          {([0, 1, 2, 3, 4] as const).map((lvl) => (
            <span key={lvl} className="inline-flex items-center gap-1 text-slate-700">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: RISK_COLORS[lvl] }}
              />
              {RISK_LABELS[lvl]}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
