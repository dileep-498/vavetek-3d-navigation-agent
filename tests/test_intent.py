
from agent.navigation_agent import NavigationAgent


def test_extracts_maximum_altitude_and_clearance_preference():
    request = (
        "Find two valid routes with maximum altitude 3 meters "
        "and maximum clearance."
    )

    result = NavigationAgent.extract_explicit_constraints(request)

    assert result["max_altitude"] == 3.0
    assert result["preference"] == "clearance"


def test_extracts_maximum_altitude():
    request = "Find three routes with maximum altitude 4 meters."

    result = NavigationAgent.extract_explicit_constraints(request)

    assert result["max_altitude"] == 4.0


def test_extracts_maximum_distance_and_required_clearance():
    request = (
        "Find two routes with maximum distance 20 meters "
        "and required clearance 1 meter."
    )

    result = NavigationAgent.extract_explicit_constraints(request)

    assert result["max_distance"] == 20.0
    assert result["required_clearance"] == 1.0


def test_extracts_shortest_preference():
    request = "Find three distinct routes and recommend the shortest route."

    result = NavigationAgent.extract_explicit_constraints(request)

    assert result["preference"] == "shortest"
