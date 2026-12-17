"""Rank validated routes according to the requested preference."""

from functools import cmp_to_key

from navigation.route_metrics import calculate_route_metrics


TIE_TOLERANCE = 0.001


def compare_primary_metric(value_a, value_b, preference):
    """
    Compare the primary ranking metric.

    Differences within 0.001 metres are treated as ties.
    """

    if value_a == value_b:
        return 0

    if abs(value_a - value_b) <= TIE_TOLERANCE:
        return 0

    if preference == "shortest":
        return -1 if value_a < value_b else 1

    return -1 if value_a > value_b else 1


def compare_routes(route_a, route_b, preference):
    """
    Compare two route records using the assignment's
    ranking and tie-breaking rules.
    """

    metrics_a = route_a["metrics"]
    metrics_b = route_b["metrics"]

    # First: compare the primary metric.
    if preference == "shortest":
        primary_a = metrics_a["length"]
        primary_b = metrics_b["length"]
    else:
        primary_a = metrics_a["minimum_clearance"]
        primary_b = metrics_b["minimum_clearance"]

    result = compare_primary_metric(
        primary_a,
        primary_b,
        preference
    )

    if result != 0:
        return result

    # Second: compare the secondary metric.
    if preference == "shortest":
        secondary_a = metrics_a["minimum_clearance"]
        secondary_b = metrics_b["minimum_clearance"]

        # Greater clearance is better.
        if secondary_a != secondary_b:
            return -1 if secondary_a > secondary_b else 1

    else:
        secondary_a = metrics_a["length"]
        secondary_b = metrics_b["length"]

        # Shorter length is better.
        if secondary_a != secondary_b:
            return -1 if secondary_a < secondary_b else 1

    # Third: fewer waypoints are better.
    count_a = metrics_a["waypoint_count"]
    count_b = metrics_b["waypoint_count"]

    if count_a != count_b:
        return -1 if count_a < count_b else 1

    # Fourth: lexicographical waypoint order.
    waypoints_a = tuple(tuple(point) for point in route_a["waypoints"])
    waypoints_b = tuple(tuple(point) for point in route_b["waypoints"])

    if waypoints_a < waypoints_b:
        return -1

    if waypoints_a > waypoints_b:
        return 1

    return 0


def rank_routes(routes, obstacles, preference="shortest"):
    """
    Calculate route metrics and return routes in ranked order.
    """

    if preference not in ("shortest", "clearance"):
        raise ValueError(
            "Preference must be 'shortest' or 'clearance'"
        )

    route_records = []

    for waypoints in routes:
        metrics = calculate_route_metrics(
            waypoints,
            obstacles
        )

        route_records.append({
            "waypoints": waypoints,
            "metrics": metrics
        })

    route_records.sort(
        key=cmp_to_key(
            lambda a, b: compare_routes(a, b, preference)
        )
    )

    return route_records
