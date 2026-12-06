import math
from datetime import datetime, timedelta

from .models import Weather
from .risk import classify
from .sampling import haversine_miles

GRID_STEP_DEG = 0.25
MAX_HEATMAP_POINTS = 300


def snap_to_grid(lat: float, lng: float, step: float = GRID_STEP_DEG) -> tuple[float, float]:
    """Snap (lat, lng) to the nearest 0.25 degree grid cell."""
    return (round(round(lat / step) * step, 4), round(round(lng / step) * step, 4))


def build_corridor_points(
    route_coords_list: list[list[tuple[float, float]]],
    sample_every_mi: float = 15.0,
    lateral_offsets_mi: tuple[float, ...] = (-30.0, -15.0, 0.0, 15.0, 30.0),
) -> list[tuple[float, float]]:
    """Build a de-duplicated 0.25° grid corridor around all routes, capped at ~300 points."""
    cells: set[tuple[float, float]] = set()

    for coords in route_coords_list:
        if len(coords) < 2:
            continue
        acc_mi = 0.0
        for i in range(1, len(coords)):
            lng1, lat1 = coords[i - 1]
            lng2, lat2 = coords[i]
            seg_mi = haversine_miles(lat1, lng1, lat2, lng2)
            acc_mi += seg_mi
            if i == 1 or i == len(coords) - 1 or acc_mi >= sample_every_mi:
                acc_mi = 0.0
                # Heading vector in approximate local degrees
                dlat = lat2 - lat1
                dlng = lng2 - lng1
                norm = math.hypot(dlat, dlng) or 1.0
                # Perpendicular unit vector
                plat = -dlng / norm
                plng = dlat / norm
                cos_lat = max(0.2, math.cos(math.radians(lat2)))

                for off_mi in lateral_offsets_mi:
                    off_lat = (off_mi / 69.0) * plat
                    off_lng = (off_mi / (69.0 * cos_lat)) * plng
                    cells.add(snap_to_grid(lat2 + off_lat, lng2 + off_lng))

    ordered = sorted(cells)
    if len(ordered) > MAX_HEATMAP_POINTS:
        step = len(ordered) / MAX_HEATMAP_POINTS
        ordered = [ordered[int(i * step)] for i in range(MAX_HEATMAP_POINTS)]
    return ordered


def score_heatmap_points(
    cells: list[tuple[float, float]],
    departure_utc: datetime,
    load_lb: int,
    weather_lookup,
    hours: int = 49,
) -> list[dict]:
    """Score each corridor cell for hours 0..48 from departure_utc."""
    points: list[dict] = []
    for lat, lng in cells:
        risks: list[int] = []
        for h in range(hours):
            t = departure_utc + timedelta(hours=h)
            w: Weather | None = weather_lookup((lat, lng), t)
            if w is None:
                risks.append(0)
            else:
                risks.append(int(classify(w, load_lb).level))
        points.append({"lat": lat, "lng": lng, "risks": risks})
    return points
