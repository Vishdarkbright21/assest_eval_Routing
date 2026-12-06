import logging
import time
import uuid
from datetime import datetime, timedelta, timezone

from django.conf import settings
from django.core.cache import cache

from apps.routing.clients.mapbox import MapboxClient
from apps.routing.clients.openmeteo import OpenMeteoClient
from apps.routing.domain.heatmap import build_corridor_points, score_heatmap_points, snap_to_grid
from apps.routing.domain.models import Location, RouteOption
from apps.routing.domain.recommend import build_explanation, compute_metrics, rank_routes
from apps.routing.domain.risk import classify
from apps.routing.domain.sampling import build_risk_segments, sample_checkpoints

logger = logging.getLogger(__name__)


def run_analysis(
    origin: Location,
    destination: Location,
    departure_utc: datetime,
    load_weight_lb: int,
    interval_miles: str | int = "auto",
    mapbox_client: MapboxClient | None = None,
    weather_client: OpenMeteoClient | None = None,
) -> dict:
    """Orchestrate routing, checkpoint sampling, weather fetching, risk scoring, and ranking."""
    t0 = time.perf_counter()
    mb = mapbox_client or MapboxClient()
    wx = weather_client or OpenMeteoClient()

    raw_routes = mb.get_routes(origin, destination)
    t_route = time.perf_counter()

    sampled: list[tuple] = []
    all_cells: set[tuple[float, float]] = set()
    for rr in raw_routes:
        cps, total_mi = sample_checkpoints(
            coordinates=rr.coordinates,
            total_duration_sec=rr.duration_sec,
            departure_utc=departure_utc,
            interval_req=interval_miles,
            segment_durations_sec=rr.segment_durations_sec,
        )
        sampled.append((rr, cps, total_mi))
        for cp in cps:
            all_cells.add(snap_to_grid(cp.lat, cp.lng))

    weather_map = wx.fetch_cells(list(all_cells))
    t_wx = time.perf_counter()

    warnings: list[str] = []
    if len(raw_routes) < 3:
        warnings.append(f"Only {len(raw_routes)} distinct route(s) found.")

    route_options: list[RouteOption] = []
    unknown_total = 0

    for rr, cps, total_mi in sampled:
        for cp in cps:
            cell = snap_to_grid(cp.lat, cp.lng)
            w, offset = wx.weather_at(weather_map.get(cell), cp.eta_utc)
            cp.utc_offset_sec = offset
            cp.weather = w
            if w is not None:
                cp.risk = classify(w, load_weight_lb)
            else:
                cp.risk = None
                unknown_total += 1

        metrics = compute_metrics(cps)
        segments = build_risk_segments(rr.coordinates, cps)
        arrival_utc = departure_utc + timedelta(seconds=rr.duration_sec)
        route_options.append(
            RouteOption(
                id=rr.id,
                summary=rr.summary,
                distance_mi=round(total_mi, 1),
                duration_sec=round(rr.duration_sec),
                arrival_utc=arrival_utc,
                coordinates=rr.coordinates,
                checkpoints=cps,
                metrics=metrics,
                segments=segments,
                blocked=metrics.no_travel_miles > 0,
            )
        )

    if unknown_total > 0:
        warnings.append(f"Weather unavailable for {unknown_total} checkpoint(s); excluded from risk metrics.")

    eps_miles = getattr(settings, "EPS_MILES", 1.0)
    ordered = rank_routes(route_options, eps_miles=eps_miles)
    recommended = ordered[0]
    explanation = build_explanation(ordered)

    if all(r.blocked for r in ordered):
        warnings.append("All routes cross No-Travel conditions — consider delaying departure.")

    analysis_id = uuid.uuid4().hex[:12]
    origin_offset = ordered[0].checkpoints[0].utc_offset_sec if ordered and ordered[0].checkpoints else 0
    cache.set(
        f"analysis:{analysis_id}",
        {
            "route_coords": [r.coordinates for r in ordered],
            "departure_utc": departure_utc.isoformat(),
            "load_weight_lb": load_weight_lb,
            "utc_offset_sec": origin_offset or 0,
        },
        getattr(settings, "ANALYSIS_CACHE_TTL", 3600),
    )

    logger.info(
        "analyze_complete id=%s routes=%d route_ms=%.0f wx_ms=%.0f total_ms=%.0f",
        analysis_id,
        len(ordered),
        (t_route - t0) * 1000,
        (t_wx - t_route) * 1000,
        (time.perf_counter() - t0) * 1000,
    )

    return {
        "analysis_id": analysis_id,
        "recommended_route_id": recommended.id,
        "explanation": explanation,
        "warnings": warnings,
        "routes": [_serialize_route(r) for r in ordered],
    }


def _serialize_route(r: RouteOption) -> dict:
    return {
        "id": r.id,
        "summary": r.summary,
        "distance_mi": r.distance_mi,
        "duration_sec": r.duration_sec,
        "arrival_utc": r.arrival_utc.astimezone(timezone.utc).isoformat(),
        "blocked": r.blocked,
        "rank": r.rank,
        "metrics": {
            "no_travel_miles": r.metrics.no_travel_miles,
            "severe_miles": r.metrics.severe_miles,
            "high_miles": r.metrics.high_miles,
            "moderate_miles": r.metrics.moderate_miles,
            "low_miles": r.metrics.low_miles,
            "avg_risk": r.metrics.avg_risk,
            "unknown_miles": r.metrics.unknown_miles,
        },
        "geometry": {
            "type": "LineString",
            "coordinates": [[c[0], c[1]] for c in r.coordinates],
        },
        "segments": r.segments,
        "checkpoints": [
            {
                "index": cp.index,
                "mile": cp.mile,
                "lat": cp.lat,
                "lng": cp.lng,
                "eta_utc": cp.eta_utc.astimezone(timezone.utc).isoformat(),
                "utc_offset_sec": cp.utc_offset_sec or 0,
                "weather": (
                    {
                        "wind_mph": round(cp.weather.wind_mph, 1),
                        "gust_mph": round(cp.weather.gust_mph, 1) if cp.weather.gust_mph is not None else None,
                        "rain_in_hr": round(cp.weather.rain_in_hr, 2),
                        "snow_in_hr": round(cp.weather.snow_in_hr, 2),
                    }
                    if cp.weather is not None
                    else None
                ),
                "risk": (
                    {
                        "level": int(cp.risk.level),
                        "label": cp.risk.label,
                        "drivers": cp.risk.drivers,
                        "load_rule": cp.risk.load_rule,
                    }
                    if cp.risk is not None
                    else None
                ),
            }
            for cp in r.checkpoints
        ],
    }


def build_heatmap_for_analysis(
    analysis_id: str,
    weather_client: OpenMeteoClient | None = None,
) -> dict | None:
    cached = cache.get(f"analysis:{analysis_id}")
    if not cached:
        return None

    wx = weather_client or OpenMeteoClient()
    departure_utc = datetime.fromisoformat(cached["departure_utc"])
    cells = build_corridor_points(cached["route_coords"])
    weather_map = wx.fetch_cells(cells)

    def _lookup(cell: tuple[float, float], t: datetime):
        w, _ = wx.weather_at(weather_map.get(cell), t)
        return w

    points = score_heatmap_points(
        cells=cells,
        departure_utc=departure_utc,
        load_lb=cached["load_weight_lb"],
        weather_lookup=_lookup,
    )
    return {
        "hours": 49,
        "departure_utc": cached["departure_utc"],
        "utc_offset_sec": cached["utc_offset_sec"],
        "points": points,
    }
