
from pathlib import Path

from navigation.scene_loader import load_scene
from agent.session_manager import SessionManager


BASE_DIR = Path(__file__).resolve().parent.parent


def test_session_constraints_persist_after_reload(tmp_path):
    scene = load_scene(BASE_DIR / "datasets" / "case_a.json")
    manager = SessionManager(tmp_path / "test_session.json")

    session = manager.create_session(scene)

    intent = {
        "max_altitude": 3,
        "max_distance": None,
        "required_clearance": 1.0,
        "preference": "clearance"
    }

    manager.update_session(
        session,
        intent,
        "Find routes with altitude 3 and maximum clearance."
    )

    loaded = manager.load_session()

    assert loaded["scene"]["max_altitude"] == 3
    assert loaded["scene"]["clearance"] >= 1.0
    assert loaded["scene"]["preference"] == "clearance"
    assert len(loaded["request_history"]) == 1
