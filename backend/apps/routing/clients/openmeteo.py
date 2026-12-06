import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

import httpx
from django.conf import settings
from django.core.cache import cache

from apps.routing.domain.heatmap import snap_to_grid
from apps.routing.domain.models import Weather

logger = logging.getLogger(__name__)

OPENMETEO_URL = "https://api.open-meteo.com/v1/forecast"
CHUNK_SIZE = 25


class OpenMeteoClient:
    def __init__(self, timeout: float = 10.0, max_workers: int = 2):
        self.timeout = timeout
        self.max_workers = max_workers
        self.cache_ttl = getattr(settings, "WEATHER_CACHE_TTL", 1800)

    @staticmethod
    def _cache_key(cell: tuple[float, float], hour_bucket: str) -> str:
        return f"wx:{cell[0]}:{cell[1]}:{hour_bucket}"

    def fetch_cells(self, cells: list[tuple[float, float]]) -> dict[tuple[float, float], dict[str, Any]]:
        """Fetch 16-day hourly forecasts for de-duplicated 0.25° grid cells."""
        unique_cells = sorted({snap_to_grid(lat, lng) for lat, lng in cells})
        if not unique_cells:
            return {}

        hour_bucket = datetime.now(timezone.utc).strftime("%Y%m%d%H")
        results: dict[tuple[float, float], dict[str, Any]] = {}
        missing: list[tuple[float, float]] = []

        for cell in unique_cells:
            cached = cache.get(self._cache_key(cell, hour_bucket))
            if cached is not None:
                results[cell] = cached
            else:
                missing.append(cell)

        if not missing:
            return results

        chunks = [missing[i : i + CHUNK_SIZE] for i in range(0, len(missing), CHUNK_SIZE)]

        def _fetch_chunk(chunk: list[tuple[float, float]]) -> dict[tuple[float, float], dict[str, Any]]:
            lats = ",".join(str(c[0]) for c in chunk)
            lngs = ",".join(str(c[1]) for c in chunk)
            params = {
                "latitude": lats,
                "longitude": lngs,
                "hourly": "wind_speed_10m,wind_gusts_10m,rain,snowfall",
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timeformat": "unixtime",
                "timezone": "GMT",
                "forecast_days": 16,
            }
            for attempt in range(2):
                try:
                    with httpx.Client(timeout=self.timeout) as client:
                        resp = client.get(OPENMETEO_URL, params=params)
                        resp.raise_for_status()
                        payload = resp.json()
                    break
                except httpx.HTTPError as exc:
                    if attempt == 1:
                        logger.warning("Open-Meteo chunk failed: %s", exc)
                        return {}
            items = payload if isinstance(payload, list) else [payload]
            out: dict[tuple[float, float], dict[str, Any]] = {}
            for cell, item in zip(chunk, items):
                hourly = item.get("hourly", {})
                parsed = {
                    "times": hourly.get("time", []),
                    "wind": hourly.get("wind_speed_10m", []),
                    "gust": hourly.get("wind_gusts_10m", []),
                    "rain": hourly.get("rain", []),
                    "snow": hourly.get("snowfall", []),
                    "utc_offset_sec": int(item.get("utc_offset_seconds", 0) or 0),
                }
                out[cell] = parsed
                cache.set(self._cache_key(cell, hour_bucket), parsed, self.cache_ttl)
            return out

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = [pool.submit(_fetch_chunk, ch) for ch in chunks]
            for fut in as_completed(futures):
                results.update(fut.result())

        return results

    @staticmethod
    def weather_at(
        cell_data: dict[str, Any] | None,
        eta_utc: datetime,
    ) -> tuple[Weather | None, int | None]:
        """Return (Weather, utc_offset_sec) for the nearest hourly step to eta_utc."""
        if not cell_data:
            return None, None
        times = cell_data.get("times") or []
        if not times:
            return None, None

        target_ts = eta_utc.timestamp()
        # Find nearest hourly index
        best_idx = min(range(len(times)), key=lambda i: abs(times[i] - target_ts))
        if abs(times[best_idx] - target_ts) > 5400:  # > 1.5 hours outside window
            return None, cell_data.get("utc_offset_sec")

        def _val(arr: list, idx: int, default: float = 0.0) -> float:
            if idx < len(arr) and arr[idx] is not None:
                return float(arr[idx])
            return default

        gust_arr = cell_data.get("gust") or []
        gust_val = float(gust_arr[best_idx]) if best_idx < len(gust_arr) and gust_arr[best_idx] is not None else None

        w = Weather(
            wind_mph=_val(cell_data.get("wind", []), best_idx),
            gust_mph=gust_val,
            rain_in_hr=_val(cell_data.get("rain", []), best_idx),
            snow_in_hr=_val(cell_data.get("snow", []), best_idx),
        )
        return w, cell_data.get("utc_offset_sec")
