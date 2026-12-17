
from pathlib import Path

from navigation.scene_loader import load_scene
from agent.session_manager import SessionManager


BASE_DIR = Path(__file__).resolve().parent.parent


def test_session_creation_and_constraint_updates(tmp_path):
    scene = load_scene(BASE_DIR / "datasets" / "case_b.json")
    manager = SessionManager(tmp_path / "session.json")

    session = manager.create_session(scene)

    assert session["scene_id"] == scene["id"]

    intent = {
        "max_altitude": 3,
        "max_distance": None,
        "required_clearance": 0.8,
        "preference": "clearance"
    }

    session = manager.update_session(
        session,
        intent,
        "Replan with maximum altitude 3m and clearance 0.8m."
    )

    assert session["constraints"]["max_altitude"] == 3
    assert session["constraints"]["clearance"] == 0.8
    assert session["scene"]["preference"] == "clearance"


def test_session_does_not_allow_relaxing_constraints(tmp_path):
    scene = load_scene(BASE_DIR / "datasets" / "case_b.json")
    manager = SessionManager(tmp_path / "session.json")

    session = manager.create_session(scene)

    strict_intent = {
        "max_altitude": 3,
        "max_distance": None,
        "required_clearance": 0.8,
        "preference": "clearance"
    }

    session = manager.update_session(session, strict_intent)

    relax_intent = {
        "max_altitude": 8,
        "max_distance": None,
        "required_clearance": 0.2,
        "preference": "shortest"
    }

    session = manager.update_session(session, relax_intent)

    assert session["constraints"]["max_altitude"] == 3
    assert session["constraints"]["clearance"] == 0.8
    assert session["scene"]["preference"] == "shortest"


def test_session_request_history_is_preserved(tmp_path):
    scene = load_scene(BASE_DIR / "datasets" / "case_b.json")
    manager = SessionManager(tmp_path / "session.json")

    session = manager.create_session(scene)

    manager.update_session(
        session,
        {},
        "First request"
    )

    loaded = manager.load_session()

    assert "First request" in loaded["request_history"]
