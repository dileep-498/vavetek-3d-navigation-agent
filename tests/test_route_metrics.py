
from pathlib import Path

import pytest

from navigation.scene_loader import load_scene
from navigation.route_metrics import calculate_route_metrics


BASE_DIR = Path(__file__).resolve().parent.parent

scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

route = [
    [1, 5, 2],
    [3, 2, 2],
    [7, 2, 2],
    [9, 5, 2]
]


def test_route_metrics_returns_expected_fields():
    metrics = calculate_route_metrics(route, scene["obstacles"])

    assert isinstance(metrics, dict)
    assert "length" in metrics
    assert "clearance" in metrics


def test_route_length_is_correct():
    metrics = calculate_route_metrics(route, scene["obstacles"])

    expected_length = 4 + 2 * (13 ** 0.5)
    assert metrics["length"] == pytest.approx(expected_length)


def test_route_clearance_is_nonnegative():
    metrics = calculate_route_metrics(route, scene["obstacles"])

    assert metrics["clearance"] >= 0
