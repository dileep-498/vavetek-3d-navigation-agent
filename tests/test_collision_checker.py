
from navigation.collision_checker import (
    is_segment_collision_free,
    is_route_collision_free
)

obstacles = [
    {
        "id": "O1",
        "min": [4, 3, 0],
        "max": [6, 7, 5]
    }
]

clearance = 0.5


def test_segment_through_obstacle_is_rejected():
    start = [1, 5, 2]
    goal = [9, 5, 2]

    result = is_segment_collision_free(
        start, goal, obstacles, clearance
    )

    assert result is False


def test_safe_segment_is_accepted():
    start = [1, 2, 2]
    goal = [9, 2, 2]

    result = is_segment_collision_free(
        start, goal, obstacles, clearance
    )

    assert result is True


def test_safe_complete_route_is_accepted():
    route = [
        [1, 5, 2],
        [3, 2, 2],
        [7, 2, 2],
        [9, 5, 2]
    ]

    result = is_route_collision_free(
        route, obstacles, clearance
    )

    assert result is True
