
import json

from navigation.route_generator import generate_routes
from navigation.route_ranker import rank_routes


def plan_routes(scene, preference="shortest", max_routes=3):
    """
    Generate routes, calculate their metrics, and rank them.
    """

    if preference not in ("shortest", "clearance"):
        raise ValueError("Invalid route preference")

    if not isinstance(max_routes, int) or isinstance(max_routes, bool):
        raise ValueError("max_routes must be an integer")

    if not 1 <= max_routes <= 3:
        raise ValueError("max_routes must be between 1 and 3")

    # Step 1: Generate candidate routes.
    routes = generate_routes(
        scene,
        max_routes=max_routes
    )

    # Step 2: Rank the generated routes.
    ranked_routes = rank_routes(
        routes,
        scene["obstacles"],
        preference
    )

    # Step 3: Determine the result status.
    if len(ranked_routes) >= max_routes:
        status = "ok"
    elif len(ranked_routes) > 0:
        status = "partial"
    else:
        status = "not_found"

    return {
        "status": status,
        "preference": preference,
        "requested_routes": max_routes,
        "generated_routes": len(ranked_routes),
        "routes": ranked_routes
    }


def create_tool_definitions():
    """
    Describe the Python function to the LLM.
    """

    return [
        {
            "type": "function",
            "function": {
                "name": "plan_routes",
                "description": (
                    "Generate valid, distinct 3D drone routes "
                    "and rank them according to the requested preference."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "preference": {
                            "type": "string",
                            "enum": ["shortest", "clearance"],
                            "description": (
                                "Whether to recommend the shortest route "
                                "or the route with greatest obstacle clearance."
                            )
                        },
                        "max_routes": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 3,
                            "description": (
                                "Number of distinct routes requested."
                            )
                        }
                    },
                    "required": [
                        "preference",
                        "max_routes"
                    ],
                    "additionalProperties": False
                },
                "strict": True
            }
        }
    ]


def execute_tool(tool_name, arguments, scene):
    """
    Execute the tool requested by the LLM.
    """

    if tool_name != "plan_routes":
        raise ValueError(f"Unknown tool: {tool_name}")

    if isinstance(arguments, str):
        arguments = json.loads(arguments)

    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object")

    return plan_routes(
        scene=scene,
        preference=arguments["preference"],
        max_routes=arguments["max_routes"]
    )
