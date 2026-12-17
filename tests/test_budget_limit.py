
from pathlib import Path

from navigation.route_generator import (
    MAX_PLANNING_ATTEMPTS,
    generate_routes
)
from navigation.scene_loader import load_scene


BASE_DIR = Path(__file__).resolve().parent.parent


def load_case_a():
    return load_scene(BASE_DIR / "datasets" / "case_a.json")


def test_maximum_planning_attempts_is_twelve():
    assert MAX_PLANNING_ATTEMPTS == 12


def test_one_generator_call_counts_as_one_attempt():
    scene = load_case_a()

    budget = {
        "limit": 12,
        "used": 0
    }

    generate_routes(scene, 3, budget)

    assert budget["used"] == 1


def test_generator_does_not_exceed_planning_limit():
    scene = load_case_a()

    budget = {
        "limit": 12,
        "used": 11
    }

    generate_routes(scene, 3, budget)

    assert budget["used"] == 12
    assert budget["used"] <= MAX_PLANNING_ATTEMPTS


def test_generator_stops_when_budget_is_exhausted():
    scene = load_case_a()

    budget = {
        "limit": 12,
        "used": 12
    }

    routes = generate_routes(scene, 3, budget)

    assert routes == []
    assert budget["used"] == 12


def test_shared_budget_counts_multiple_generator_calls():
    scene = load_case_a()

    budget = {
        "limit": 12,
        "used": 0
    }

    generate_routes(scene, 3, budget)
    assert budget["used"] == 1

    generate_routes(scene, 3, budget)
    assert budget["used"] == 2
