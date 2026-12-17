
from pathlib import Path

from navigation.scene_loader import load_scene
from navigation.feasibility_checker import prove_infeasible


BASE_DIR = Path(__file__).resolve().parent.parent


def test_case_c_is_proven_infeasible():
    scene = load_scene(BASE_DIR / "datasets" / "case_c.json")

    result = prove_infeasible(scene)

    assert result["infeasible"] is True
    assert result["reason"]


def test_case_c_returns_a_reason():
    scene = load_scene(BASE_DIR / "datasets" / "case_c.json")

    result = prove_infeasible(scene)

    assert isinstance(result["reason"], str)
    assert len(result["reason"]) > 0
