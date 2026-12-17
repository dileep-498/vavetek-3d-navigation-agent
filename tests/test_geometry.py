
import pytest

from navigation.geometry import (
    point_to_box_distance,
    segment_to_box_distance,
    polyline_length,
)

box = {
    "min": [4, 3, 0],
    "max": [6, 7, 5]
}


def test_point_to_box_distance():
    point = [3, 5, 2]
    assert point_to_box_distance(point, box) == pytest.approx(1.0)


def test_segment_crossing_obstacle():
    start = [1, 5, 2]
    goal = [9, 5, 2]

    distance = segment_to_box_distance(start, goal, box)
    assert distance == pytest.approx(0.0)


def test_segment_avoiding_obstacle():
    start = [1, 2, 2]
    goal = [9, 2, 2]

    distance = segment_to_box_distance(start, goal, box)
    assert distance == pytest.approx(1.0)


def test_polyline_length():
    route = [
        [1, 5, 2],
        [3, 2, 2],
        [7, 2, 2],
        [9, 5, 2]
    ]

    expected = 4 + 2 * (13 ** 0.5)
    assert polyline_length(route) == pytest.approx(expected)
