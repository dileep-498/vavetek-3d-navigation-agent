
from pathlib import Path

from navigation.scene_loader import load_scene
from navigation.route_generator import generate_routes
from navigation.route_validator import validate_route
from agent.session_manager import SessionManager


BASE_DIR = Path(__file__).resolve().parent.parent


def test_case_b_replanning_preserves_constraints_and_routes(tmp_path):
    scene = load_scene(BASE_DIR / "datasets" / "case_b.json")
    manager = SessionManager(tmp_path / "case_b_session.json")

    # Create the initial session.
    session = manager.create_session(scene)

    # Generate and save initial routes.
    initial_routes = generate_routes(
        session["scene"],
        number_of_routes=3
    )

    session = manager.record_routes(session, initial_routes)

    # Apply stricter constraints.
    new_intent = {
        "max_altitude": 3,
        "max_distance": None,
        "required_clearance": 0.8,
        "preference": "clearance"
    }

    session = manager.update_session(
        session,
        new_intent,
        "Replan with maximum altitude 3m and clearance 0.8m."
    )

    updated_scene = session["scene"]

    assert updated_scene["max_altitude"] == 3
    assert updated_scene["clearance"] == 0.8

    # Generate routes using updated constraints.
    replanned_routes = generate_routes(
        updated_scene,
        number_of_routes=3
    )

    for item in replanned_routes:
        validation = validate_route(item["waypoints"], updated_scene)
        assert validation["valid"] is True

        highest_altitude = max(
            point[2] for point in item["waypoints"]
        )
        assert highest_altitude <= 3

    # Save and restore the session.
    manager.record_routes(session, replanned_routes)
    loaded_session = manager.load_session()

    assert len(loaded_session["previous_routes"]) == len(replanned_routes)
    assert loaded_session["constraints"]["max_altitude"] == 3
    assert loaded_session["constraints"]["clearance"] == 0.8
    assert len(loaded_session["request_history"]) == 1


def test_replanning_does_not_relax_constraints(tmp_path):
    scene = load_scene(BASE_DIR / "datasets" / "case_b.json")
    manager = SessionManager(tmp_path / "case_b_session.json")

    session = manager.create_session(scene)

    session = manager.update_session(
        session,
        {
            "max_altitude": 3,
            "max_distance": None,
            "required_clearance": 0.8,
            "preference": "clearance"
        }
    )

    session = manager.update_session(
        session,
        {
            "max_altitude": 8,
            "max_distance": None,
            "required_clearance": 0.2,
            "preference": "shortest"
        }
    )

    assert session["scene"]["max_altitude"] == 3
    assert session["scene"]["clearance"] == 0.8
    assert session["scene"]["preference"] == "shortest"
