"""Load and validate assignment scene JSON files."""

import json
from pathlib import Path


def load_scene(file_path):
    """
    Load a navigation scenario from a JSON file.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        scene = json.load(file)

    if not isinstance(scene, dict):
        raise ValueError("Scene data must be a JSON object")

    required_fields = [
        "id",
        "start",
        "goal",
        "obstacles"
    ]

    for field in required_fields:
        if field not in scene:
            raise ValueError(
                f"Missing required field: {field}"
            )

    return scene


def print_scene_summary(scene):
    """
    Display basic information about the loaded scene.
    """

    print("\n========== SCENE SUMMARY ==========")

    print("Scene ID:", scene["id"])
    print("Start:", scene["start"])
    print("Goal:", scene["goal"])
    print("Number of obstacles:", len(scene["obstacles"]))

    print("Bounds:", scene.get("bounds"))
    print("Maximum altitude:", scene.get("max_altitude"))
    print("Maximum distance:", scene.get("max_distance"))
    print("Required clearance:", scene.get("clearance"))

    print("===================================\n")
