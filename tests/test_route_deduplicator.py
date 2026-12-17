
from navigation.route_deduplicator import (
    are_routes_distinct,
    sample_route
)


route_a = [
    [1, 5, 2],
    [3, 2, 2],
    [7, 2, 2],
    [9, 5, 2]
]

route_b = [
    [1, 5, 2],
    [3, 2.1, 2],
    [7, 2.1, 2],
    [9, 5, 2]
]

route_c = [
    [1, 5, 2],
    [3, 0, 2],
    [7, 0, 2],
    [9, 5, 2]
]


def test_route_sampling_returns_samples():
    samples = sample_route(route_a)
    assert len(samples) > 0


def test_similar_routes_are_not_distinct():
    assert are_routes_distinct(route_a, route_b) is False


def test_different_routes_are_distinct():
    assert are_routes_distinct(route_a, route_c) is True


def test_identical_routes_are_not_distinct():
    assert are_routes_distinct(route_a, route_a) is False
