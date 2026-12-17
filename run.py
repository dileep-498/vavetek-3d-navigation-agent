
import argparse
from agent.navigation_workflow import run_navigation


def main():

    parser = argparse.ArgumentParser(
        description="Vavetek 3D Navigation Agent"
    )

    parser.add_argument(
        "--scene",
        required=True,
        help="Path to the scene JSON dataset"
    )

    parser.add_argument(
        "--request",
        required=True,
        help="Natural-language navigation request"
    )

    parser.add_argument(
        "--out",
        default="results/result.json",
        help="Path to save the result JSON"
    )

    parser.add_argument(
        "--session",
        default=None,
        help="Optional path to preserve session state"
    )

    args = parser.parse_args()

    try:
        result = run_navigation(
            scene_path=args.scene,
            user_request=args.request,
            output_path=args.out,
            session_path=args.session
        )

        print("\n========== NAVIGATION RESULT ==========")
        print("Scene:", result["scene_id"])
        print("Status:", result["status"])
        print("Requested routes:", result.get("requested_routes", "Not recorded"))
        print("Generated routes:", len(result["routes"]))

        for route in result["routes"]:

            print(f"\nROUTE {route['rank']}")
            print("Route ID:", route["id"])
            print("Waypoints:", route["waypoints"])
            print("Length:", route["length_m"])
            print("Clearance:", route["min_clearance_m"])
            print("Validation:", route["validation"]["status"])

        print("\nRecommended route:", result.get("recommended_route_id"))
        print("\nExplanation:", result["explanation"])
        print("\nResult saved successfully:", args.out)

    except Exception as error:
        print("\nNavigation failed:", str(error))
        raise


if __name__ == "__main__":
    main()
