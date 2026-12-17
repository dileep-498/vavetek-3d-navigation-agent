
def prove_infeasible(scene, tolerance=1e-6):
    """
    Detect whether an obstacle forms a complete wall
    separating the start and goal positions.
    """

    bounds_min = scene["bounds"]["min"]
    bounds_max = scene["bounds"]["max"]

    start = scene["start"]
    goal = scene["goal"]

    for obstacle in scene["obstacles"]:

        obstacle_min = obstacle["min"]
        obstacle_max = obstacle["max"]

        # Check each possible direction of separation.
        for axis in range(3):

            other_axes = [
                dimension
                for dimension in range(3)
                if dimension != axis
            ]

            # Does the obstacle span the complete environment
            # in both dimensions perpendicular to this axis?
            spans_environment = all(
                obstacle_min[dimension] <=
                bounds_min[dimension] + tolerance
                and
                obstacle_max[dimension] >=
                bounds_max[dimension] - tolerance
                for dimension in other_axes
            )

            if not spans_environment:
                continue

            # Is the wall between start and goal?
            separates_start_goal = (
                start[axis] < obstacle_min[axis] - tolerance
                and goal[axis] > obstacle_max[axis] + tolerance
            ) or (
                goal[axis] < obstacle_min[axis] - tolerance
                and start[axis] > obstacle_max[axis] + tolerance
            )

            if spans_environment and separates_start_goal:
                return {
                    "infeasible": True,
                    "reason": (
                        f"Obstacle '{obstacle['id']}' forms a complete "
                        f"barrier along axis {axis}, separating "
                        "the start and goal positions."
                    )
                }

    return {
        "infeasible": False,
        "reason": "No complete separating wall was detected."
    }
