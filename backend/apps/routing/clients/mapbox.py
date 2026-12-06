import logging
from typing import Any

import httpx
from django.conf import settings

from apps.routing.domain.models import Location, RawRoute

logger = logging.getLogger(__name__)


class RoutingError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 502):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class MapboxClient:
    BASE_URL = "https://api.mapbox.com"

    def __init__(self, token: str | None = None, timeout: float = 8.0):
        self.token = token if token is not None else getattr(settings, "MAPBOX_TOKEN", "")
        self.timeout = timeout

    def geocode(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not self.token:
            raise RoutingError("ROUTING_UNAVAILABLE", "MAPBOX_TOKEN is not configured.", 502)
        url = f"{self.BASE_URL}/geocoding/v5/mapbox.places/{query}.json"
        params = {
            "access_token": self.token,
            "limit": limit,
            "types": "place,address,locality,postcode",
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            logger.warning("Mapbox geocode error: %s", exc)
            raise RoutingError("ROUTING_UNAVAILABLE", "Geocoding service unavailable.", 502) from exc

        results = []
        for feat in data.get("features", []):
            center = feat.get("center", [0.0, 0.0])
            results.append(
                {
                    "label": feat.get("place_name", ""),
                    "lng": float(center[0]),
                    "lat": float(center[1]),
                }
            )
        return results

    def get_routes(self, origin: Location, destination: Location) -> list[RawRoute]:
        if not self.token:
            raise RoutingError("ROUTING_UNAVAILABLE", "MAPBOX_TOKEN is not configured.", 502)

        coords_str = f"{origin.lng},{origin.lat};{destination.lng},{destination.lat}"
        url = f"{self.BASE_URL}/directions/v5/mapbox/driving/{coords_str}"
        params = {
            "access_token": self.token,
            "alternatives": "true",
            "annotations": "distance,duration",
            "geometries": "geojson",
            "overview": "full",
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 429:
                    raise RoutingError("RATE_LIMITED", "Routing API rate limit exceeded.", 429)
                resp.raise_for_status()
                data = resp.json()
        except RoutingError:
            raise
        except httpx.HTTPError as exc:
            logger.warning("Mapbox directions error: %s", exc)
            raise RoutingError("ROUTING_UNAVAILABLE", "Routing service unavailable.", 502) from exc

        raw_routes = data.get("routes", [])
        if not raw_routes:
            raise RoutingError("NO_ROUTE_FOUND", "No driving route found between origin and destination.", 404)

        parsed: list[RawRoute] = []
        for idx, r in enumerate(raw_routes[:3]):
            geom = r.get("geometry", {})
            coords = [(float(c[0]), float(c[1])) for c in geom.get("coordinates", [])]
            legs = r.get("legs", [])
            summary = legs[0].get("summary", f"Route {chr(65 + idx)}") if legs else f"Route {chr(65 + idx)}"

            seg_durations: list[float] = []
            for leg in legs:
                ann = leg.get("annotation", {})
                if "duration" in ann:
                    seg_durations.extend(float(d) for d in ann["duration"])

            parsed.append(
                RawRoute(
                    id=f"r{idx + 1}",
                    summary=f"via {summary}" if summary and not summary.startswith("via ") else summary,
                    distance_m=float(r.get("distance", 0.0)),
                    duration_sec=float(r.get("duration", 0.0)),
                    coordinates=coords,
                    segment_durations_sec=seg_durations if len(seg_durations) == len(coords) - 1 else None,
                )
            )
        return parsed
