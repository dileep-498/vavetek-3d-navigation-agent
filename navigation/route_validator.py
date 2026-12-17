"""Validate candidate routes against scene constraints."""

import math

from navigation.geometry import polyline_length
from navigation.collision_checker import is_route_collision_free


TOLERANCE = 1e-6
MAX_WAYPOINTS = 30


def validate_route(route, scene):
    """
    Validate a complete drone route against scene constraints.

    Returns:
        {
            "valid": bool,
            "errors": list,
            "length": float
        }
    """

    errors = []

    # 1. Check basic route structure
    if not isinstance(route, list) or len(route) < 2:
        return {
            "valid": False,
            "errors": ["Route must contain at least two waypoints"],
            "length": 0.0
        }

    if len(route) > MAX_WAYPOINTS:
        errors.append("Route exceeds the maximum of 30 waypoints")

    # 2. Check every waypoint
    for index, point in enumerate(route):

        if not isinstance(point, (list, tuple)) or len(point) != 3:
            errors.append(
                f"Waypoint {index} must contain exactly 3 coordinates"
            )
            continue

        if not all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            for value in point
        ):
            errors.append(
                f"Waypoint {index} contains invalid coordinates"
            )

    # Do not perform geometric calculations on malformed points.
    if errors:
        return {
            "valid": False,
            "errors": errors,
            "length": 0.0
        }

    # 3. Check starting position
    start = scene["start"]

    if any(
        abs(route[0][i] - start[i]) > TOLERANCE
        for i in range(3)
    ):
        errors.append("Route does not start at the required start position")

    # 4. Check goal position
    goal = scene["goal"]

    if any(
        abs(route[-1][i] - goal[i]) > TOLERANCE
        for i in range(3)
    ):
        errors.append("Route does not end at the required goal position")

    # 5. Check scene boundaries
    bounds = scene["bounds"]
    minimum = bounds["min"]
    maximum = bounds["max"]

    for index, point in enumerate(route):

        for axis in range(3):

            if (
                point[axis] < minimum[axis] - TOLERANCE
                or point[axis] > maximum[axis] + TOLERANCE
            ):
                errors.append(
                    f"Waypoint {index} is outside scene boundaries"
                )
                break

    # 6. Check maximum altitude
    max_altitude = scene["max_altitude"]

    for index, point in enumerate(route):

        if point[2] > max_altitude + TOLERANCE:
            errors.append(
                f"Waypoint {index} exceeds maximum altitude"
            )

    # 7. Calculate total route length
    length = polyline_length(route)

    # 8. Check maximum permitted distance
    max_distance = scene["max_distance"]

    if length > max_distance + TOLERANCE:
        errors.append("Route exceeds maximum permitted distance")

    # 9. Check obstacle clearance
    collision_free = is_route_collision_free(
        route,
        scene["obstacles"],
        scene["clearance"],
        TOLERANCE
    )

    if not collision_free:
        errors.append(
            "Route violates the required obstacle clearance"
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "length": length
    }
