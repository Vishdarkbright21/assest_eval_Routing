from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from rest_framework.test import APIClient

from apps.routing.domain.models import RawRoute


@pytest.fixture
def api_client():
    return APIClient()


def test_health_endpoint(api_client):
    resp = api_client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_analyze_validation_error_same_origin_dest(api_client):
    dep = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    resp = api_client.post(
        "/api/analyze",
        data={
            "origin": {"lat": 39.74, "lng": -104.99, "label": "Denver, CO"},
            "destination": {"lat": 39.74, "lng": -104.99, "label": "Denver, CO"},
            "departure_time": dep,
            "load_weight_lb": 42000,
            "interval_miles": "auto",
        },
        format="json",
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_analyze_and_heatmap_happy_path(api_client):
    dep = (datetime.now(timezone.utc) + timedelta(hours=2)).replace(minute=0, second=0, microsecond=0)
    mock_routes = [
        RawRoute(
            id="r1",
            summary="via I-80 E",
            distance_m=160934.0,
            duration_sec=7200.0,
            coordinates=[(-104.99, 39.74), (-104.0, 40.0), (-103.0, 40.2)],
        ),
        RawRoute(
            id="r2",
            summary="via I-70 E",
            distance_m=170000.0,
            duration_sec=7800.0,
            coordinates=[(-104.99, 39.74), (-104.0, 39.5), (-103.0, 40.2)],
        ),
    ]
    base_ts = int(dep.timestamp())
    times = [base_ts + h * 3600 for h in range(60)]
    mock_wx = {
        "times": times,
        "wind": [15.0] * 60,
        "gust": [20.0] * 60,
        "rain": [0.0] * 60,
        "snow": [0.0] * 60,
        "utc_offset_sec": -25200,
    }

    with (
        patch("apps.routing.clients.mapbox.MapboxClient.get_routes", return_value=mock_routes),
        patch(
            "apps.routing.clients.openmeteo.OpenMeteoClient.fetch_cells",
            side_effect=lambda cells: {c: mock_wx for c in cells},
        ),
    ):
        resp = api_client.post(
            "/api/analyze",
            data={
                "origin": {"lat": 39.74, "lng": -104.99, "label": "Denver, CO"},
                "destination": {"lat": 40.2, "lng": -103.0, "label": "Test Dest"},
                "departure_time": dep.isoformat(),
                "load_weight_lb": 42000,
                "interval_miles": "auto",
            },
            format="json",
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["recommended_route_id"] == "r1"
        assert len(body["routes"]) == 2
        assert "Only 2 distinct route(s) found." in body["warnings"]

        hm_resp = api_client.get(f"/api/analysis/{body['analysis_id']}/heatmap")
        assert hm_resp.status_code == 200
        hm = hm_resp.json()
        assert hm["hours"] == 49
        assert len(hm["points"]) > 0
        assert len(hm["points"][0]["risks"]) == 49
