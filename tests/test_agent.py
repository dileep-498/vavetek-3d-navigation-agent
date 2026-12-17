
import json

from agent.navigation_agent import NavigationAgent
from navigation.scene_loader import load_scene
from pathlib import Path

agent = NavigationAgent()


BASE_DIR = Path(__file__).resolve().parent.parent

scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

request = """
Find three different routes for the drone.
Keep the drone below 4 metres.
Recommend the route with the greatest clearance.
"""

intent = agent.understand_request(request)

updated_scene, number_of_routes = agent.apply_intent(
    scene,
    intent
)

print("\n========== EXTRACTED INTENT ==========")
print(json.dumps(intent, indent=4))

print("\n========== UPDATED SCENE CONSTRAINTS ==========")
print("Number of routes:", number_of_routes)
print("Maximum altitude:", updated_scene["max_altitude"])
print("Maximum distance:", updated_scene["max_distance"])
print("Required clearance:", updated_scene["clearance"])
print("Preference:", updated_scene["preference"])
