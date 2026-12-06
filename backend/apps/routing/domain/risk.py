from .models import Risk, RiskResult, RISK_LABELS, Weather


def _wind_level(wind_mph: float) -> Risk:
    w = round(wind_mph, 1)
    if w >= 55:
        return Risk.NO_TRAVEL
    if w >= 45:
        return Risk.SEVERE
    if w >= 35:
        return Risk.HIGH
    if w >= 25:
        return Risk.MODERATE
    return Risk.LOW


def _rain_level(rain_in_hr: float) -> Risk:
    if rain_in_hr > 1.00:
        return Risk.NO_TRAVEL
    if rain_in_hr >= 0.50:
        return Risk.SEVERE
    if rain_in_hr >= 0.25:
        return Risk.HIGH
    if rain_in_hr >= 0.10:
        return Risk.MODERATE
    return Risk.LOW


def _snow_level(snow_in_hr: float) -> Risk:
    if snow_in_hr > 3.0:
        return Risk.NO_TRAVEL
    if snow_in_hr >= 2.0:
        return Risk.SEVERE
    if snow_in_hr >= 1.0:
        return Risk.HIGH
    if snow_in_hr >= 0.5:
        return Risk.MODERATE
    return Risk.LOW


def classify(weather: Weather, load_lb: int) -> RiskResult:
    """Classify weather + load weight into a RiskResult.

    Boundaries are lower-bound inclusive, upper-bound exclusive, except:
    - Rain > 1.00 in/hr -> No Travel (1.00 is Severe)
    - Snow > 3.0 in/hr -> No Travel (3.0 is Severe)
    Load rules only ever escalate risk, never lower it.
    """
    wind_lvl = _wind_level(weather.wind_mph)
    rain_lvl = _rain_level(weather.rain_in_hr)
    snow_lvl = _snow_level(weather.snow_in_hr)

    level = max(wind_lvl, rain_lvl, snow_lvl)

    drivers: list[str] = []
    if wind_lvl > Risk.LOW:
        drivers.append(f"Wind {weather.wind_mph:.1f} mph -> {RISK_LABELS[wind_lvl]}")
    if rain_lvl > Risk.LOW:
        drivers.append(f"Rain {weather.rain_in_hr:.2f} in/hr -> {RISK_LABELS[rain_lvl]}")
    if snow_lvl > Risk.LOW:
        drivers.append(f"Snow {weather.snow_in_hr:.2f} in/hr -> {RISK_LABELS[snow_lvl]}")

    load_rule: str | None = None
    w = round(weather.wind_mph, 1)
    if w >= 55:
        pass  # Already NO_TRAVEL for any load
    elif 45 <= w < 55 and load_lb > 30_000:
        if level < Risk.NO_TRAVEL:
            level = Risk.NO_TRAVEL
        load_rule = "45-54 mph with load > 30,000 lb -> No Travel"
        drivers.append(f"Load {load_lb:,} lb + {weather.wind_mph:.1f} mph wind -> No Travel")
    elif 35 <= w < 45 and load_lb > 40_000:
        if level < Risk.SEVERE:
            level = Risk.SEVERE
        load_rule = "35-44 mph with load > 40,000 lb -> Severe"
        drivers.append(f"Load {load_lb:,} lb + {weather.wind_mph:.1f} mph wind -> Severe")

    return RiskResult(level=level, drivers=drivers, load_rule=load_rule)
