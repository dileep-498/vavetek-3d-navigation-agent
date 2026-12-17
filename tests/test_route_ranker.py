
from pathlib import Path

from navigation.scene_loader import load_scene
from navigation.route_generator import generate_routes
from navigation.route_metrics import rank_routes

BASE_DIR = Path(__file__).resolve().parent.parent

scene = load_scene(BASE_DIR / "datasets" / "case_a.json")

routes = generate_routes(scene, number_of_routes=3)

print("\n========== SHORTEST ROUTE RANKING ==========")

shortest = rank_routes(routes, scene, "shortest")

for index, item in enumerate(shortest, start=1):
    print(f"\nRank {index}")
    print("Length:", item["length"])
    print("Clearance:", item["clearance"])
    print("Waypoints:", item["waypoints"])

print("\n========== MAXIMUM CLEARANCE RANKING ==========")

clearance = rank_routes(routes, scene, "clearance")

for index, item in enumerate(clearance, start=1):
    print(f"\nRank {index}")
    print("Length:", item["length"])
    print("Clearance:", item["clearance"])
    print("Waypoints:", item["waypoints"])
