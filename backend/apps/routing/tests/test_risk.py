import pytest

from apps.routing.domain.models import Risk, Weather
from apps.routing.domain.risk import classify


@pytest.mark.parametrize(
    "wind,rain,snow,load,expected",
    [
        (10, 0, 0, 50_000, Risk.LOW),
        (25, 0, 0, 10_000, Risk.MODERATE),
        (35, 0, 0, 40_000, Risk.HIGH),        # not > 40k
        (35, 0, 0, 40_001, Risk.SEVERE),      # load rule
        (44.9, 0, 0, 45_000, Risk.SEVERE),    # load rule
        (45, 0, 0, 30_000, Risk.SEVERE),      # not > 30k
        (45, 0, 0, 30_001, Risk.NO_TRAVEL),   # load rule
        (54.9, 0, 0, 10_000, Risk.SEVERE),
        (55, 0, 0, 1_000, Risk.NO_TRAVEL),    # any load
        (5, 0.25, 0, 0, Risk.HIGH),
        (5, 1.00, 0, 0, Risk.SEVERE),
        (5, 1.01, 0, 0, Risk.NO_TRAVEL),
        (5, 0, 3.0, 0, Risk.SEVERE),
        (5, 0, 3.01, 0, Risk.NO_TRAVEL),
        (20, 0.30, 1.2, 0, Risk.HIGH),        # max of High, High
        (40, 0.6, 0, 45_000, Risk.SEVERE),    # rain Severe, wind->Severe
    ],
)
def test_classify_spec_table(wind, rain, snow, load, expected):
    res = classify(Weather(wind_mph=wind, gust_mph=None, rain_in_hr=rain, snow_in_hr=snow), load)
    assert res.level == expected


def test_classify_rain_boundaries():
    assert classify(Weather(0, None, 0.099, 0), 10_000).level == Risk.LOW
    assert classify(Weather(0, None, 0.10, 0), 10_000).level == Risk.MODERATE
    assert classify(Weather(0, None, 0.249, 0), 10_000).level == Risk.MODERATE
    assert classify(Weather(0, None, 0.25, 0), 10_000).level == Risk.HIGH
    assert classify(Weather(0, None, 0.499, 0), 10_000).level == Risk.HIGH
    assert classify(Weather(0, None, 0.50, 0), 10_000).level == Risk.SEVERE


def test_classify_snow_boundaries():
    assert classify(Weather(0, None, 0, 0.49), 10_000).level == Risk.LOW
    assert classify(Weather(0, None, 0, 0.50), 10_000).level == Risk.MODERATE
    assert classify(Weather(0, None, 0, 0.99), 10_000).level == Risk.MODERATE
    assert classify(Weather(0, None, 0, 1.00), 10_000).level == Risk.HIGH
    assert classify(Weather(0, None, 0, 1.99), 10_000).level == Risk.HIGH
    assert classify(Weather(0, None, 0, 2.00), 10_000).level == Risk.SEVERE


def test_load_rule_never_lowers_rain_no_travel():
    res = classify(Weather(35, None, 1.5, 0), 50_000)
    assert res.level == Risk.NO_TRAVEL
