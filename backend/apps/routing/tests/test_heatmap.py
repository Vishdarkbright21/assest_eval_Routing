from datetime import datetime, timezone

from apps.routing.domain.heatmap import build_corridor_points, score_heatmap_points
from apps.routing.domain.models import Risk, Weather
from apps.routing.domain.risk import classify


def test_heatmap_49_values_and_hour0_matches_classify():
    coords = [(-105.0, 39.0), (-104.5, 39.5), (-104.0, 40.0)]
    cells = build_corridor_points([coords])
    assert 1 <= len(cells) <= 300

    dep = datetime(2026, 12, 5, 14, 0, tzinfo=timezone.utc)
    w = Weather(wind_mph=40.0, gust_mph=50.0, rain_in_hr=0.0, snow_in_hr=0.0)
    pts = score_heatmap_points(cells[:5], dep, load_lb=45_000, weather_lookup=lambda _c, _t: w)
    assert len(pts) == min(5, len(cells))
    for p in pts:
        assert len(p["risks"]) == 49
        assert p["risks"][0] == int(classify(w, 45_000).level) == int(Risk.SEVERE)
