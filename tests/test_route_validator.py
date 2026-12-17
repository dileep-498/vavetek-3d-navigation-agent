
from pathlib import Path

from navigation.scene_loader import load_scene
from navigation.route_validator import validate_route

BASE_DIR = Path(__file__).resolve().parent.parent


def test_valid_route_is_accepted():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    route = [
        [1, 5, 2],
        [3, 2, 2],
        [7, 2, 2],
        [9, 5, 2]
    ]

    result = validate_route(route, scene)

    assert result["valid"] is True


def test_route_through_obstacle_is_rejected():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    route = [
        [1, 5, 2],
        [9, 5, 2]
    ]

    result = validate_route(route, scene)

    assert result["valid"] is False


def test_route_exceeding_altitude_is_rejected():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    route = [
        [1, 5, 2],
        [5, 5, 10],
        [9, 5, 2]
    ]

    result = validate_route(route, scene)

    assert result["valid"] is False


def test_wrong_start_position_is_rejected():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    route = [
        [2, 5, 2],
        [3, 2, 2],
        [7, 2, 2],
        [9, 5, 2]
    ]

    result = validate_route(route, scene)

    assert result["valid"] is False
