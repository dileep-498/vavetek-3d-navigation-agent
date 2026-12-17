"""Check whether candidate routes are sufficiently distinct."""

from navigation.geometry import interpolate_segment, euclidean_distance

SAMPLE_SPACING = 0.02
MIN_ROUTE_SEPARATION = 1.5


def sample_route(waypoints):
    """
    Convert a complete route into points spaced approximately
    0.02 metres apart.
    """

    sampled_points = []

    for i in range(len(waypoints) - 1):
        segment_points = interpolate_segment(
            waypoints[i],
            waypoints[i + 1],
            SAMPLE_SPACING
        )

        # Avoid adding the shared waypoint twice.
        if i == 0:
            sampled_points.extend(segment_points)
        else:
            sampled_points.extend(segment_points[1:])

    return sampled_points


def has_distant_point(route_a_points, route_b_points):
    """
    Check whether at least one point in route A is at least
    1.5 metres away from every point in route B.
    """

    for point_a in route_a_points:

        minimum_distance = float("inf")

        for point_b in route_b_points:
            distance = euclidean_distance(point_a, point_b)

            minimum_distance = min(
                minimum_distance,
                distance
            )

        if minimum_distance >= MIN_ROUTE_SEPARATION:
            return True

    return False


def are_routes_distinct(route_a, route_b):
    """
    Check the assignment's bidirectional route-distinctness rule.
    """

    sampled_a = sample_route(route_a)
    sampled_b = sample_route(route_b)

    if not sampled_a or not sampled_b:
        return False

    a_is_different = has_distant_point(sampled_a, sampled_b)
    b_is_different = has_distant_point(sampled_b, sampled_a)

    return a_is_different and b_is_different
