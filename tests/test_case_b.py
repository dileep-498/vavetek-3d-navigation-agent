
from pathlib import Path
import copy

from navigation.scene_loader import load_scene
from navigation.route_generator import generate_routes
from navigation.route_validator import validate_route


BASE_DIR = Path(__file__).resolve().parent.parent


def get_case_b_routes():
    scene = load_scene(BASE_DIR / "datasets" / "case_b.json")

    planning_scene = copy.deepcopy(scene)
    planning_scene["max_altitude"] = 4
    planning_scene["preference"] = "clearance"

    return planning_scene, generate_routes(
        planning_scene,
        number_of_routes=3
    )


def test_case_b_generates_three_routes():
    _, routes = get_case_b_routes()
    assert len(routes) == 3


def test_case_b_routes_are_valid():
    scene, routes = get_case_b_routes()

    for item in routes:
        validation = validate_route(item["waypoints"], scene)
        assert validation["valid"] is True


def test_case_b_routes_respect_altitude_limit():
    _, routes = get_case_b_routes()

    for item in routes:
        highest_altitude = max(
            point[2] for point in item["waypoints"]
        )
        assert highest_altitude <= 4


def test_case_b_recommends_maximum_clearance():
    _, routes = get_case_b_routes()

    if routes:
        recommended = routes[0]
        maximum_clearance = max(
            item["clearance"] for item in routes
        )
        assert recommended["clearance"] == maximum_clearance
