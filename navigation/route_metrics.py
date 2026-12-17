
from functools import cmp_to_key

from navigation.geometry import (
    interpolate_segment,
    segment_to_box_distance,
    polyline_length,
)

SAMPLE_SPACING = 0.02
DISTINCT_DISTANCE = 1.5
TIE_TOLERANCE = 0.001


def sample_route(route):
    samples = []

    for i in range(len(route) - 1):
        segment_samples = interpolate_segment(
            route[i],
            route[i + 1],
            SAMPLE_SPACING
        )

        if i > 0:
            segment_samples = segment_samples[1:]

        samples.extend(segment_samples)

    return samples


def minimum_distance(point, other_samples):
    return min(
        sum(
            (point[i] - other[i]) ** 2
            for i in range(3)
        ) ** 0.5
        for other in other_samples
    )


def are_routes_distinct(route1, route2):
    samples1 = sample_route(route1)
    samples2 = sample_route(route2)

    separated1 = any(
        minimum_distance(point, samples2) >= DISTINCT_DISTANCE
        for point in samples1
    )

    separated2 = any(
        minimum_distance(point, samples1) >= DISTINCT_DISTANCE
        for point in samples2
    )

    return separated1 and separated2


def calculate_route_clearance(route, obstacles):
    minimum_clearance = float("inf")

    for i in range(len(route) - 1):
        for obstacle in obstacles:
            distance = segment_to_box_distance(
                route[i],
                route[i + 1],
                obstacle
            )

            minimum_clearance = min(
                minimum_clearance,
                distance
            )

    return minimum_clearance


def calculate_route_metrics(route, obstacles):
    """
    Calculate length, clearance and waypoint count for one route.

    Accepts either a waypoint list or a route dictionary.
    """

    waypoints = (
        route["waypoints"]
        if isinstance(route, dict)
        else route
    )

    return {
        "length": polyline_length(waypoints),
        "clearance": calculate_route_clearance(
            waypoints,
            obstacles
        ),
        "waypoint_count": len(waypoints)
    }


def rank_routes(routes, scene, preference):

    if preference not in ["shortest", "clearance"]:
        raise ValueError(
            "Preference must be shortest or clearance"
        )

    route_data = []

    for route in routes:

        waypoints = (
            route["waypoints"]
            if isinstance(route, dict)
            else route
        )

        metrics = calculate_route_metrics(
            waypoints,
            scene["obstacles"]
        )

        route_data.append({
            "waypoints": waypoints,
            "length": metrics["length"],
            "clearance": metrics["clearance"],
            "waypoint_count": metrics["waypoint_count"]
        })

    def compare_routes(first, second):

        if preference == "shortest":

            if abs(
                first["length"] - second["length"]
            ) > TIE_TOLERANCE:

                return (
                    -1 if first["length"] < second["length"] else 1
                )

            if first["clearance"] != second["clearance"]:

                return (
                    -1 if first["clearance"] > second["clearance"] else 1
                )

        else:

            if abs(
                first["clearance"] - second["clearance"]
            ) > TIE_TOLERANCE:

                return (
                    -1 if first["clearance"] > second["clearance"] else 1
                )

            if first["length"] != second["length"]:

                return (
                    -1 if first["length"] < second["length"] else 1
                )

        if first["waypoint_count"] != second["waypoint_count"]:

            return (
                -1
                if first["waypoint_count"] < second["waypoint_count"]
                else 1
            )

        first_points = tuple(
            coordinate
            for point in first["waypoints"]
            for coordinate in point
        )

        second_points = tuple(
            coordinate
            for point in second["waypoints"]
            for coordinate in point
        )

        if first_points < second_points:
            return -1

        if first_points > second_points:
            return 1

        return 0

    route_data.sort(key=cmp_to_key(compare_routes))

    return route_data
