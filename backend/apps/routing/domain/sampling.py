import math
from bisect import bisect_right
from datetime import datetime, timedelta

from .models import Checkpoint

EARTH_RADIUS_MILES = 3958.7613
MAX_CHECKPOINTS_PER_ROUTE = 300


def haversine_miles(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance between two (lat, lng) points in statute miles."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)

    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_MILES * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def choose_interval(total_miles: float, requested: str | int) -> float:
    """Choose checkpoint spacing in miles, capping total checkpoints at ~300."""
    if requested == "auto":
        if total_miles <= 100:
            interval = 10.0
        elif total_miles <= 500:
            interval = 25.0
        else:
            interval = 50.0
    else:
        interval = float(requested)

    if total_miles > 0 and (total_miles / interval) > MAX_CHECKPOINTS_PER_ROUTE:
        interval = math.ceil(total_miles / MAX_CHECKPOINTS_PER_ROUTE)
    return interval


def sample_checkpoints(
    coordinates: list[tuple[float, float]],
    total_duration_sec: float,
    departure_utc: datetime,
    interval_req: str | int = "auto",
    segment_durations_sec: list[float] | None = None,
) -> tuple[list[Checkpoint], float]:
    """Sample checkpoints along a route polyline and compute their ETAs.

    Returns (checkpoints, total_miles).
    """
    if not coordinates:
        return [], 0.0

    if len(coordinates) == 1:
        lng, lat = coordinates[0]
        return [
            Checkpoint(
                index=0,
                mile=0.0,
                lat=lat,
                lng=lng,
                eta_utc=departure_utc,
                utc_offset_sec=None,
                weather=None,
                risk=None,
                owns_miles=0.0,
            )
        ], 0.0

    cum_miles: list[float] = [0.0]
    for i in range(1, len(coordinates)):
        lng1, lat1 = coordinates[i - 1]
        lng2, lat2 = coordinates[i]
        cum_miles.append(cum_miles[-1] + haversine_miles(lat1, lng1, lat2, lng2))

    total_miles = cum_miles[-1]

    # Build cumulative seconds array
    use_segments = (
        segment_durations_sec is not None
        and len(segment_durations_sec) == len(coordinates) - 1
    )
    cum_seconds: list[float] = [0.0]
    if use_segments and segment_durations_sec is not None:
        for d in segment_durations_sec:
            cum_seconds.append(cum_seconds[-1] + float(d))
    else:
        for m in cum_miles[1:]:
            frac = (m / total_miles) if total_miles > 0 else 0.0
            cum_seconds.append(total_duration_sec * frac)

    interval = choose_interval(total_miles, interval_req)

    target_miles: list[float] = [0.0]
    if total_miles > 0:
        m = interval
        while m < total_miles - 1e-6:
            target_miles.append(m)
            m += interval
        target_miles.append(total_miles)

    checkpoints: list[Checkpoint] = []
    for idx, tm in enumerate(target_miles):
        if tm <= 0.0:
            lng, lat = coordinates[0]
            sec = 0.0
        elif tm >= total_miles:
            lng, lat = coordinates[-1]
            sec = cum_seconds[-1]
        else:
            pos = bisect_right(cum_miles, tm)
            i0 = max(0, pos - 1)
            i1 = min(len(coordinates) - 1, pos)
            m0, m1 = cum_miles[i0], cum_miles[i1]
            t = (tm - m0) / (m1 - m0) if m1 > m0 else 0.0
            lng0, lat0 = coordinates[i0]
            lng1, lat1 = coordinates[i1]
            lng = lng0 + t * (lng1 - lng0)
            lat = lat0 + t * (lat1 - lat0)
            sec = cum_seconds[i0] + t * (cum_seconds[i1] - cum_seconds[i0])

        checkpoints.append(
            Checkpoint(
                index=idx,
                mile=round(tm, 2),
                lat=lat,
                lng=lng,
                eta_utc=departure_utc + timedelta(seconds=sec),
                utc_offset_sec=None,
                weather=None,
                risk=None,
                owns_miles=0.0,
            )
        )

    # Midpoint rule for owns_miles
    n = len(checkpoints)
    if n == 1:
        checkpoints[0].owns_miles = total_miles
    else:
        for i in range(n):
            if i == 0:
                checkpoints[i].owns_miles = (checkpoints[1].mile - checkpoints[0].mile) / 2.0
            elif i == n - 1:
                checkpoints[i].owns_miles = (checkpoints[i].mile - checkpoints[i - 1].mile) / 2.0
            else:
                checkpoints[i].owns_miles = (checkpoints[i + 1].mile - checkpoints[i - 1].mile) / 2.0

    return checkpoints, total_miles


def build_risk_segments(
    coordinates: list[tuple[float, float]],
    checkpoints: list[Checkpoint],
) -> dict:
    """Build a GeoJSON FeatureCollection of LineStrings colored by checkpoint risk.

    Consecutive checkpoints with the same risk level are merged into one feature.
    Unknown risk -> -1.
    """
    if len(coordinates) < 2 or not checkpoints:
        return {"type": "FeatureCollection", "features": []}

    cum_miles: list[float] = [0.0]
    for i in range(1, len(coordinates)):
        lng1, lat1 = coordinates[i - 1]
        lng2, lat2 = coordinates[i]
        cum_miles.append(cum_miles[-1] + haversine_miles(lat1, lng1, lat2, lng2))
    total_miles = cum_miles[-1]

    def _risk_val(cp: Checkpoint) -> int:
        return int(cp.risk.level) if cp.risk is not None else -1

    # Compute ownership boundaries [start_mile, end_mile] for each checkpoint
    n = len(checkpoints)
    spans: list[tuple[float, float, int]] = []
    for i, cp in enumerate(checkpoints):
        start_m = 0.0 if i == 0 else (checkpoints[i - 1].mile + cp.mile) / 2.0
        end_m = total_miles if i == n - 1 else (cp.mile + checkpoints[i + 1].mile) / 2.0
        val = _risk_val(cp)
        if spans and spans[-1][2] == val:
            prev_s, _, _ = spans[-1]
            spans[-1] = (prev_s, end_m, val)
        else:
            spans.append((start_m, end_m, val))

    def _point_at_mile(target_m: float) -> tuple[float, float]:
        if target_m <= 0.0:
            return coordinates[0]
        if target_m >= total_miles:
            return coordinates[-1]
        pos = bisect_right(cum_miles, target_m)
        i0 = max(0, pos - 1)
        i1 = min(len(coordinates) - 1, pos)
        m0, m1 = cum_miles[i0], cum_miles[i1]
        t = (target_m - m0) / (m1 - m0) if m1 > m0 else 0.0
        lng0, lat0 = coordinates[i0]
        lng1, lat1 = coordinates[i1]
        return (lng0 + t * (lng1 - lng0), lat0 + t * (lat1 - lat0))

    features: list[dict] = []
    for start_m, end_m, risk_val in spans:
        pts: list[list[float]] = []
        p_start = _point_at_mile(start_m)
        pts.append([p_start[0], p_start[1]])
        for idx, cm in enumerate(cum_miles):
            if start_m < cm < end_m:
                pts.append([coordinates[idx][0], coordinates[idx][1]])
        p_end = _point_at_mile(end_m)
        pts.append([p_end[0], p_end[1]])

        if len(pts) >= 2:
            features.append(
                {
                    "type": "Feature",
                    "properties": {"risk": risk_val},
                    "geometry": {"type": "LineString", "coordinates": pts},
                }
            )

    return {"type": "FeatureCollection", "features": features}
