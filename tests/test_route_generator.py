
from pathlib import Path

from navigation.scene_loader import load_scene
from navigation.route_generator import generate_routes
from navigation.route_validator import validate_route
from navigation.route_metrics import are_routes_distinct


BASE_DIR = Path(__file__).resolve().parent.parent


def test_case_a_generates_three_routes():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    routes = generate_routes(scene, number_of_routes=3)

    assert len(routes) == 3


def test_generated_routes_are_valid():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    routes = generate_routes(scene, number_of_routes=3)

    for item in routes:
        validation = validate_route(item["waypoints"], scene)
        assert validation["valid"] is True


def test_generated_routes_are_distinct():
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

    routes = generate_routes(scene, number_of_routes=3)

    for i in range(len(routes)):
        for j in range(i + 1, len(routes)):
            assert are_routes_distinct(
                routes[i]["waypoints"],
                routes[j]["waypoints"]
            ) is True
