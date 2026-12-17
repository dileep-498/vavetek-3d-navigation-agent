"""Deterministic 3D obstacle and bounds checks."""

from navigation.geometry import segment_to_box_distance


def is_segment_collision_free(
    point1,
    point2,
    obstacles,
    required_clearance,
    tolerance=1e-6
):
    """
    Check whether a straight 3D segment maintains
    the required clearance from every obstacle.

    Returns:
        True  -> Segment is safe.
        False -> Segment violates the clearance requirement.
    """

    if required_clearance < 0:
        raise ValueError("Required clearance cannot be negative")

    for obstacle in obstacles:

        distance = segment_to_box_distance(
            point1,
            point2,
            obstacle
        )

        if distance < required_clearance - tolerance:
            return False

    return True


def is_route_collision_free(
    waypoints,
    obstacles,
    required_clearance,
    tolerance=1e-6
):
    """
    Check whether every segment in a route is safe.

    A route is safe only when all its segments
    maintain the required obstacle clearance.
    """

    if len(waypoints) < 2:
        raise ValueError("A route must contain at least two waypoints")

    for i in range(len(waypoints) - 1):

        point1 = waypoints[i]
        point2 = waypoints[i + 1]

        is_safe = is_segment_collision_free(
            point1,
            point2,
            obstacles,
            required_clearance,
            tolerance
        )

        if not is_safe:
            return False

    return True
