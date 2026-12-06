from .models import Checkpoint, Risk, RouteMetrics, RouteOption


def compute_metrics(checkpoints: list[Checkpoint]) -> RouteMetrics:
    """Compute distance-weighted risk metrics from checkpoints."""
    no_travel = 0.0
    severe = 0.0
    high = 0.0
    moderate = 0.0
    low = 0.0
    unknown = 0.0
    weighted_sum = 0.0
    known_miles = 0.0

    for cp in checkpoints:
        m = cp.owns_miles
        if cp.risk is None:
            unknown += m
            continue
        known_miles += m
        weighted_sum += int(cp.risk.level) * m
        if cp.risk.level == Risk.NO_TRAVEL:
            no_travel += m
        elif cp.risk.level == Risk.SEVERE:
            severe += m
        elif cp.risk.level == Risk.HIGH:
            high += m
        elif cp.risk.level == Risk.MODERATE:
            moderate += m
        else:
            low += m

    avg_risk = (weighted_sum / known_miles) if known_miles > 0 else 0.0
    return RouteMetrics(
        no_travel_miles=round(no_travel, 1),
        severe_miles=round(severe, 1),
        high_miles=round(high, 1),
        moderate_miles=round(moderate, 1),
        low_miles=round(low, 1),
        avg_risk=round(avg_risk, 2),
        unknown_miles=round(unknown, 1),
    )


def sort_key(route: RouteOption, eps_miles: float = 1.0) -> tuple:
    """Lexicographic ranking key (lower is better)."""
    m = route.metrics
    return (
        round(m.no_travel_miles / eps_miles),
        round(m.severe_miles / eps_miles),
        round(m.high_miles / eps_miles),
        round(m.avg_risk, 2),
        route.duration_sec,
    )


def rank_routes(routes: list[RouteOption], eps_miles: float = 1.0) -> list[RouteOption]:
    """Rank routes in place and assign 1-based rank."""
    ordered = sorted(routes, key=lambda r: sort_key(r, eps_miles))
    for idx, r in enumerate(ordered, start=1):
        r.rank = idx
    return ordered


def build_explanation(ordered_routes: list[RouteOption]) -> str:
    """Build a plain-language explanation for why the top route was recommended."""
    if not ordered_routes:
        return "No routes available."

    winner = ordered_routes[0]
    label_map = {r.id: f"Route {chr(65 + i)}" for i, r in enumerate(ordered_routes)}
    # Use route's own id if it's already like r1/r2, or Route A/B/C
    w_name = winner.summary or label_map.get(winner.id, winner.id)

    if len(ordered_routes) == 1:
        if winner.blocked:
            return f"Only one route found ({w_name}), and it crosses {winner.metrics.no_travel_miles:.0f} No-Travel miles."
        return f"Only one route found ({w_name}) with {winner.metrics.severe_miles:.0f} Severe miles."

    runner_up = ordered_routes[1]
    fastest = min(ordered_routes, key=lambda r: r.duration_sec)
    parts: list[str] = []

    if winner.blocked:
        parts.append(
            f"All routes cross No-Travel conditions; {w_name} has the fewest No-Travel miles ({winner.metrics.no_travel_miles:.0f} mi)."
        )
    elif runner_up.metrics.no_travel_miles > winner.metrics.no_travel_miles:
        parts.append(
            f"{w_name} avoids {runner_up.metrics.no_travel_miles:.0f} No-Travel miles on the next alternative."
        )
    elif runner_up.metrics.severe_miles > winner.metrics.severe_miles:
        parts.append(
            f"{w_name} has {winner.metrics.severe_miles:.0f} Severe miles vs {runner_up.metrics.severe_miles:.0f} on the next alternative."
        )
    elif runner_up.metrics.high_miles > winner.metrics.high_miles:
        parts.append(
            f"{w_name} has {winner.metrics.high_miles:.0f} High-risk miles vs {runner_up.metrics.high_miles:.0f} on the next alternative."
        )
    elif runner_up.metrics.avg_risk > winner.metrics.avg_risk:
        parts.append(
            f"{w_name} has lower average weather risk ({winner.metrics.avg_risk:.2f} vs {runner_up.metrics.avg_risk:.2f})."
        )
    else:
        parts.append(f"{w_name} is the fastest option with comparable weather risk.")

    if fastest.id != winner.id:
        diff_min = round((winner.duration_sec - fastest.duration_sec) / 60)
        if diff_min > 0:
            parts.append(f"+{diff_min} min vs fastest route.")

    return " ".join(parts)
