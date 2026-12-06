from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


RISK_LABELS: dict[Risk, str] = {
    Risk.LOW: "Low",
    Risk.MODERATE: "Moderate",
    Risk.HIGH: "High",
    Risk.SEVERE: "Severe",
    Risk.NO_TRAVEL: "No Travel",
}


@dataclass(frozen=True)
class Location:
    lat: float
    lng: float
    label: str


@dataclass(frozen=True)
class Weather:
    wind_mph: float
    gust_mph: float | None
    rain_in_hr: float
    snow_in_hr: float


@dataclass(frozen=True)
class RiskResult:
    level: Risk
    drivers: list[str]
    load_rule: str | None = None

    @property
    def label(self) -> str:
        return RISK_LABELS[self.level]


@dataclass
class Checkpoint:
    index: int
    mile: float
    lat: float
    lng: float
    eta_utc: datetime
    utc_offset_sec: int | None
    weather: Weather | None
    risk: RiskResult | None
    owns_miles: float


@dataclass(frozen=True)
class RouteMetrics:
    no_travel_miles: float
    severe_miles: float
    high_miles: float
    moderate_miles: float
    low_miles: float
    avg_risk: float
    unknown_miles: float


@dataclass(frozen=True)
class RawRoute:
    id: str
    summary: str
    distance_m: float
    duration_sec: float
    coordinates: list[tuple[float, float]]  # (lng, lat)
    segment_durations_sec: list[float] | None = None


@dataclass
class RouteOption:
    id: str
    summary: str
    distance_mi: float
    duration_sec: float
    arrival_utc: datetime
    coordinates: list[tuple[float, float]]
    checkpoints: list[Checkpoint]
    metrics: RouteMetrics
    segments: dict
    blocked: bool
    rank: int = 0
    warnings: list[str] = field(default_factory=list)
