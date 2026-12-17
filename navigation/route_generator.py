
import heapq
import itertools
import copy
import math

from navigation.geometry import (
    euclidean_distance,
    point_to_box_distance,
    segment_to_box_distance,
)

from navigation.route_validator import validate_route

from navigation.route_metrics import (
    are_routes_distinct,
    rank_routes,
)


TOLERANCE = 1e-6
MAX_PLANNING_ATTEMPTS = 12


# --------------------------------------------------
# GRID CREATION
# --------------------------------------------------

def create_axis_values(minimum, maximum, start, goal, resolution):
    """Create grid coordinates and include exact start and goal."""

    values = []
    current = minimum

    while current <= maximum + TOLERANCE:
        values.append(min(current, maximum))
        current += resolution

    values.extend([start, goal])

    return sorted(set(round(value, 8) for value in values))


# --------------------------------------------------
# POINT VALIDATION
# --------------------------------------------------

def is_point_valid(point, scene):
    """Check whether a point satisfies scene constraints."""

    bounds = scene["bounds"]

    for axis in range(3):
        if (
            point[axis] < bounds["min"][axis] - TOLERANCE
            or point[axis] > bounds["max"][axis] + TOLERANCE
        ):
            return False

    if point[2] > scene["max_altitude"] + TOLERANCE:
        return False

    for obstacle in scene["obstacles"]:
        distance = point_to_box_distance(point, obstacle)

        if distance < scene["clearance"] - TOLERANCE:
            return False

    return True


# --------------------------------------------------
# EDGE VALIDATION
# --------------------------------------------------

def is_edge_valid(point1, point2, scene):
    """Check the complete segment between two points."""

    if not is_point_valid(point1, scene):
        return False

    if not is_point_valid(point2, scene):
        return False

    for obstacle in scene["obstacles"]:
        distance = segment_to_box_distance(
            point1,
            point2,
            obstacle
        )

        if distance < scene["clearance"] - TOLERANCE:
            return False

    return True


# --------------------------------------------------
# PATH SIMPLIFICATION
# --------------------------------------------------

def simplify_path(path, scene):
    """Remove unnecessary waypoints without cutting obstacles."""

    if len(path) <= 2:
        return path

    simplified = [path[0]]
    current = 0

    while current < len(path) - 1:

        next_index = len(path) - 1

        while next_index > current + 1:

            if is_edge_valid(
                path[current],
                path[next_index],
                scene
            ):
                break

            next_index -= 1

        simplified.append(path[next_index])
        current = next_index

    return simplified


# --------------------------------------------------
# A* 3D ROUTE GENERATION
# --------------------------------------------------

def generate_route(
    scene,
    resolution=0.5,
    max_expansions=200000
):
    """
    Generate one candidate 3D route using A*.

    Uses 26 possible neighboring grid movements.
    Uses Euclidean distance as the heuristic.
    """

    if resolution <= 0:
        raise ValueError("Resolution must be positive")

    start = list(scene["start"])
    goal = list(scene["goal"])

    if not is_point_valid(start, scene):
        return None

    if not is_point_valid(goal, scene):
        return None

    if euclidean_distance(start, goal) <= TOLERANCE:
        return [start, goal]

    bounds = scene["bounds"]

    # Build grid coordinates for X, Y and Z.
    axes = []

    for axis in range(3):

        values = create_axis_values(
            bounds["min"][axis],
            bounds["max"][axis],
            start[axis],
            goal[axis],
            resolution
        )

        axes.append(values)

    # Map coordinate values to their grid indices.
    coordinate_indices = []

    for values in axes:
        coordinate_indices.append({
            round(value, 8): index
            for index, value in enumerate(values)
        })

    start_index = tuple(
        coordinate_indices[axis][round(start[axis], 8)]
        for axis in range(3)
    )

    goal_index = tuple(
        coordinate_indices[axis][round(goal[axis], 8)]
        for axis in range(3)
    )

    def index_to_point(index):
        return [
            axes[axis][index[axis]]
            for axis in range(3)
        ]

    # Generate all 26 possible movement directions.
    directions = []

    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):

                if dx == 0 and dy == 0 and dz == 0:
                    continue

                directions.append((dx, dy, dz))

    # A* initialization.
    counter = itertools.count()

    open_heap = []

    heapq.heappush(
        open_heap,
        (
            euclidean_distance(start, goal),
            next(counter),
            start_index
        )
    )

    came_from = {}

    g_score = {
        start_index: 0.0
    }

    closed = set()

    max_distance = scene.get("max_distance", math.inf)

    expansions = 0

    while open_heap and expansions < max_expansions:

        _, _, current = heapq.heappop(open_heap)

        if current in closed:
            continue

        if current == goal_index:

            # Reconstruct the path.
            path_indices = [current]

            while current in came_from:
                current = came_from[current]
                path_indices.append(current)

            path_indices.reverse()

            path = [
                index_to_point(index)
                for index in path_indices
            ]

            path[0] = start
            path[-1] = goal

            # Remove unnecessary intermediate points.
            path = simplify_path(path, scene)

            validation = validate_route(path, scene)

            if not validation["valid"]:
                return None

            return path

        closed.add(current)
        expansions += 1

        current_point = index_to_point(current)

        for direction in directions:

            neighbor = (
                current[0] + direction[0],
                current[1] + direction[1],
                current[2] + direction[2]
            )

            # Check grid boundaries.
            if any(
                neighbor[axis] < 0
                or neighbor[axis] >= len(axes[axis])
                for axis in range(3)
            ):
                continue

            if neighbor in closed:
                continue

            neighbor_point = index_to_point(neighbor)

            # Check the complete movement segment.
            if not is_edge_valid(
                current_point,
                neighbor_point,
                scene
            ):
                continue

            movement_cost = euclidean_distance(
                current_point,
                neighbor_point
            )

            tentative_g = (
                g_score[current] + movement_cost
            )

            # Avoid paths exceeding the distance constraint.
            heuristic = euclidean_distance(
                neighbor_point,
                goal
            )

            if tentative_g + heuristic > max_distance + TOLERANCE:
                continue

            if tentative_g < g_score.get(neighbor, math.inf):

                came_from[neighbor] = current
                g_score[neighbor] = tentative_g

                f_score = tentative_g + heuristic

                heapq.heappush(
                    open_heap,
                    (
                        f_score,
                        next(counter),
                        neighbor
                    )
                )

    return None


# --------------------------------------------------
# ROUTE GENERATION THROUGH CHECKPOINTS
# --------------------------------------------------

def generate_route_via_checkpoints(
    scene,
    checkpoints,
    resolution=0.5
):
    """
    Generate a complete route by running A* between checkpoints.
    """

    points = [
        scene["start"],
        *checkpoints,
        scene["goal"]
    ]

    complete_route = []

    for index in range(len(points) - 1):

        leg_scene = copy.deepcopy(scene)

        leg_scene["start"] = list(points[index])
        leg_scene["goal"] = list(points[index + 1])

        leg = generate_route(
            leg_scene,
            resolution=resolution
        )

        if leg is None:
            return None

        if not complete_route:
            complete_route.extend(leg)
        else:
            # Avoid adding the shared checkpoint twice.
            complete_route.extend(leg[1:])

    # Validate the complete route against the original scene.
    result = validate_route(
        complete_route,
        scene
    )

    if not result["valid"]:
        return None

    return complete_route


# --------------------------------------------------
# GENERATE MULTIPLE DISTINCT ROUTES
# --------------------------------------------------

def generate_routes(
    scene,
    number_of_routes=3,
    attempt_budget=None
):
    """
    Generate alternative routes using obstacle-aware checkpoints.

    One invocation, including candidate generation and validation,
    consumes one planning attempt.

    Multiple candidate routes from the same invocation still count
    as one planning attempt.

    The shared planning budget is capped at 12 attempts.
    """

    if (
        not isinstance(number_of_routes, int)
        or isinstance(number_of_routes, bool)
        or number_of_routes < 1
    ):
        raise ValueError("Number of routes must be a positive integer")

    if attempt_budget is None:
        attempt_budget = {
            "limit": MAX_PLANNING_ATTEMPTS,
            "used": 0
        }

    if not isinstance(attempt_budget, dict):
        raise ValueError("Attempt budget must be a dictionary")

    limit = attempt_budget.get("limit", MAX_PLANNING_ATTEMPTS)
    used = attempt_budget.get("used", 0)

    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or not isinstance(used, int)
        or isinstance(used, bool)
        or limit < 0
        or used < 0
    ):
        raise ValueError("Invalid planning attempt budget")

    limit = min(limit, MAX_PLANNING_ATTEMPTS)

    attempt_budget["limit"] = limit
    attempt_budget["used"] = used

    # Stop if the shared planning budget is exhausted.
    if attempt_budget["used"] >= limit:
        return []

    # One complete generator invocation is one attempt.
    # All corridor candidates explored below share this attempt.
    attempt_budget["used"] += 1

    candidates = []

    # No obstacles: generate a direct route.
    if not scene["obstacles"]:

        route = generate_route(scene)

        if route is not None:
            candidates.append(route)

    # Generate alternative corridors around obstacles.
    for obstacle in scene["obstacles"]:

        obstacle_min = obstacle["min"]
        obstacle_max = obstacle["max"]

        clearance = scene["clearance"]
        margin = 0.5

        x_before = obstacle_min[0] - clearance - margin
        x_after = obstacle_max[0] + clearance + margin

        lower_y = obstacle_min[1] - clearance - margin
        upper_y = obstacle_max[1] + clearance + margin

        upper_z = obstacle_max[2] + clearance + margin

        middle_y = (
            obstacle_min[1] + obstacle_max[1]
        ) / 2

        # Additional Y corridors are clamped to environment bounds.
        y_min = scene["bounds"]["min"][1]
        y_max = scene["bounds"]["max"][1]

        corridor_y_values = [
            lower_y,
            upper_y,
            upper_y + 1.5,
            upper_y + 2.5,
            y_max - 0.5
        ]

        possible_corridors = []

        # Generate lateral corridor candidates.
        for corridor_y in corridor_y_values:

            corridor_y = max(
                y_min,
                min(corridor_y, y_max)
            )

            checkpoints = [
                [x_before, corridor_y, scene["start"][2]],
                [x_after, corridor_y, scene["goal"][2]]
            ]

            if checkpoints not in possible_corridors:
                possible_corridors.append(checkpoints)

        # Candidate over the obstacle.
        possible_corridors.append([
            [x_before, middle_y, upper_z],
            [x_after, middle_y, upper_z]
        ])

        for checkpoints in possible_corridors:

            # Skip invalid checkpoints.
            if not all(
                is_point_valid(point, scene)
                for point in checkpoints
            ):
                continue

            route = generate_route_via_checkpoints(
                scene,
                checkpoints
            )

            if route is None:
                continue

            validation = validate_route(route, scene)

            if not validation["valid"]:
                continue

            # Reject insufficiently distinct routes.
            if any(
                not are_routes_distinct(route, existing)
                for existing in candidates
            ):
                continue

            candidates.append(route)

    # Rank successfully generated routes.
    ranked_routes = rank_routes(
        candidates,
        scene,
        scene.get("preference", "shortest")
    )

    return ranked_routes[:number_of_routes]
