from datetime import datetime, timezone

from apps.routing.domain.models import RouteMetrics, RouteOption
from apps.routing.domain.recommend import build_explanation, rank_routes


def _make_route(
    rid: str,
    summary: str,
    duration_sec: float,
    no_travel: float = 0.0,
    severe: float = 0.0,
    high: float = 0.0,
    avg_risk: float = 0.0,
) -> RouteOption:
    return RouteOption(
        id=rid,
        summary=summary,
        distance_mi=500.0,
        duration_sec=duration_sec,
        arrival_utc=datetime(2026, 12, 5, 22, 0, tzinfo=timezone.utc),
        coordinates=[],
        checkpoints=[],
        metrics=RouteMetrics(
            no_travel_miles=no_travel,
            severe_miles=severe,
            high_miles=high,
            moderate_miles=0.0,
            low_miles=500.0 - no_travel - severe - high,
            avg_risk=avg_risk,
            unknown_miles=0.0,
        ),
        segments={"type": "FeatureCollection", "features": []},
        blocked=no_travel > 0,
    )


def test_rank_routes_tie_breakers():
    r1 = _make_route("r1", "Route A", 10000, severe=20)
    r2 = _make_route("r2", "Route B", 12000, severe=0)
    ordered = rank_routes([r1, r2])
    assert ordered[0].id == "r2"
    assert ordered[0].rank == 1
    assert ordered[1].rank == 2


def test_rank_routes_epsilon_tie_favors_faster():
    r1 = _make_route("r1", "Route A", 10000, severe=0.4, avg_risk=0.1)
    r2 = _make_route("r2", "Route B", 12000, severe=0.0, avg_risk=0.1)
    ordered = rank_routes([r1, r2], eps_miles=1.0)
    assert ordered[0].id == "r1"


def test_all_blocked_still_recommends_least_bad():
    r1 = _make_route("r1", "Route A", 10000, no_travel=50)
    r2 = _make_route("r2", "Route B", 12000, no_travel=10)
    ordered = rank_routes([r1, r2])
    assert ordered[0].id == "r2"
    exp = build_explanation(ordered)
    assert "No-Travel" in exp
