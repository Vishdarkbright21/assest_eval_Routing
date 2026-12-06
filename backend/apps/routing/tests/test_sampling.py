from datetime import datetime, timezone

from apps.routing.domain.models import Risk, RiskResult
from apps.routing.domain.sampling import build_risk_segments, sample_checkpoints


def test_sample_checkpoints_basic_and_owned_miles():
    # Roughly ~69 miles per degree of latitude
    coords = [(-105.0, 39.0), (-105.0, 40.0), (-105.0, 41.0)]
    dep = datetime(2026, 12, 5, 14, 0, tzinfo=timezone.utc)
    cps, total_miles = sample_checkpoints(
        coords,
        total_duration_sec=7200.0,
        departure_utc=dep,
        interval_req=25,
    )
    assert total_miles > 130
    assert cps[0].mile == 0.0
    assert abs(cps[-1].mile - total_miles) < 0.05
    assert cps[-1].lat == coords[-1][1]
    assert cps[-1].lng == coords[-1][0]

    # ETAs strictly monotonic
    for i in range(1, len(cps)):
        assert cps[i].eta_utc > cps[i - 1].eta_utc

    # Owned miles sum equals total_miles
    assert abs(sum(cp.owns_miles for cp in cps) - total_miles) < 0.2


def test_sample_checkpoints_with_segment_durations():
    coords = [(-105.0, 39.0), (-105.0, 40.0), (-105.0, 41.0)]
    dep = datetime(2026, 12, 5, 14, 0, tzinfo=timezone.utc)
    cps, _ = sample_checkpoints(
        coords,
        total_duration_sec=10000.0,
        departure_utc=dep,
        interval_req=50,
        segment_durations_sec=[3000.0, 7000.0],
    )
    assert (cps[-1].eta_utc - dep).total_seconds() == 10000.0


def test_build_risk_segments_merges_consecutive():
    coords = [(-105.0, 39.0), (-105.0, 39.5), (-105.0, 40.0)]
    dep = datetime(2026, 12, 5, 14, 0, tzinfo=timezone.utc)
    cps, _ = sample_checkpoints(coords, 3600.0, dep, interval_req=25)
    for cp in cps:
        cp.risk = RiskResult(level=Risk.LOW, drivers=[])
    fc = build_risk_segments(coords, cps)
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 1
    assert fc["features"][0]["properties"]["risk"] == int(Risk.LOW)
