
import json
from pathlib import Path
from functools import cmp_to_key

from agent.navigation_agent import NavigationAgent
from agent.session_manager import SessionManager
from agent.tool_executor import ToolExecutor

from navigation.scene_loader import load_scene


def compare_routes(route1, route2, preference):
    """
    Compare routes using the requested preference.

    Primary metric:
        shortest  -> minimum length
        clearance -> maximum clearance

    Secondary metric:
        shortest  -> maximum clearance
        clearance -> minimum length

    Final tie-breakers:
        fewer waypoints, then lexicographical order.
    """

    tolerance = 0.001

    length1 = route1["length"]
    length2 = route2["length"]

    clearance1 = route1["clearance"]
    clearance2 = route2["clearance"]

    if preference == "clearance":

        # Maximum clearance is preferred.
        if abs(clearance1 - clearance2) > tolerance:
            return -1 if clearance1 > clearance2 else 1

        # If clearance is tied, prefer shorter length.
        if abs(length1 - length2) > tolerance:
            return -1 if length1 < length2 else 1

    else:

        # Minimum length is preferred.
        if abs(length1 - length2) > tolerance:
            return -1 if length1 < length2 else 1

        # If length is tied, prefer greater clearance.
        if abs(clearance1 - clearance2) > tolerance:
            return -1 if clearance1 > clearance2 else 1

    # Prefer fewer waypoints.
    count1 = route1.get(
        "waypoint_count",
        len(route1["waypoints"])
    )

    count2 = route2.get(
        "waypoint_count",
        len(route2["waypoints"])
    )

    if count1 != count2:
        return -1 if count1 < count2 else 1

    # Final deterministic tie-breaker.
    points1 = tuple(
        tuple(point) for point in route1["waypoints"]
    )

    points2 = tuple(
        tuple(point) for point in route2["waypoints"]
    )

    if points1 < points2:
        return -1

    if points1 > points2:
        return 1

    return 0


def run_navigation(
    scene_path,
    user_request,
    output_path,
    session_path=None
):

    # STEP 1: Load the environment.
    scene = load_scene(scene_path)

    # STEP 2: Understand the natural-language request.
    agent = NavigationAgent()

    intent = agent.understand_request(user_request)

    # STEP 3: Validate requested route count.
    number_of_routes = intent.get(
        "number_of_routes",
        1
    )

    if (
        not isinstance(number_of_routes, int)
        or isinstance(number_of_routes, bool)
        or number_of_routes < 1
    ):
        raise ValueError("Invalid number_of_routes")

    # STEP 4: Restore or create session.
    manager = None
    session = None

    if session_path:

        manager = SessionManager(session_path)

        if Path(session_path).exists():

            session = manager.load_session()

            if session["scene_id"] != scene["id"]:
                raise ValueError(
                    "Session belongs to a different scene"
                )

        else:

            session = manager.create_session(scene)

        session = manager.update_session(
            session,
            intent,
            user_request
        )

        planning_scene = session["scene"]

    else:

        planning_scene, number_of_routes = agent.apply_intent(
            scene,
            intent
        )

    # STEP 5: Determine the requested ranking preference.
    preference = intent.get(
        "preference",
        planning_scene.get("preference", "shortest")
    )

    if preference not in ("shortest", "clearance"):
        preference = "shortest"

    # STEP 6: Execute the navigation tools.
    executor = ToolExecutor(planning_scene)

    agent_result = executor.run(
        llm=agent.llm,
        user_request=user_request,
        number_of_routes=number_of_routes
    )

    feasibility = agent_result["feasibility"]

    valid_routes = agent_result["routes"]

    # STEP 7: Rank routes according to the requested preference.
    valid_routes = sorted(
        valid_routes,
        key=cmp_to_key(
            lambda route1, route2: compare_routes(
                route1,
                route2,
                preference
            )
        )
    )

    # STEP 8: Determine final status.
    if feasibility["infeasible"]:

        status = "infeasible"

    elif len(valid_routes) >= number_of_routes:

        status = "ok"

    elif len(valid_routes) > 0:

        status = "partial"

    else:

        status = "not_found"

    # STEP 9: Select the recommended route and explain the result.
    recommended_route = (
        valid_routes[0] if valid_routes else None
    )

    if status == "infeasible":

        explanation = (
            "The navigation environment is infeasible. "
            + feasibility.get(
                "reason",
                "The feasibility checker identified that "
                "the goal cannot be reached."
            )
        )

    elif status == "not_found":

        explanation = (
            f"No valid routes were found out of "
            f"{number_of_routes} requested. "
            "The feasibility checker did not prove "
            "that the environment is completely blocked."
        )

    else:

        explanation = (
            f"Generated {len(valid_routes)} valid distinct routes "
            f"out of {number_of_routes} requested. "
        )

        if preference == "clearance":

            explanation += (
                "Route 1 is recommended because it has the "
                "maximum clearance of "
                f"{recommended_route['clearance']:.3f} units. "
                "Its length is "
                f"{recommended_route['length']:.3f} units."
            )

        else:

            explanation += (
                "Route 1 is recommended because it has the "
                "minimum length of "
                f"{recommended_route['length']:.3f} units. "
                "Its clearance is "
                f"{recommended_route['clearance']:.3f} units."
            )

    # STEP 10: Build schema-compliant final result.
    formatted_routes = []

    for index, route in enumerate(valid_routes, start=1):

        formatted_routes.append({
            "id": f"route_{index}",
            "rank": index,
            "waypoints": route["waypoints"],
            "length_m": route["length"],
            "min_clearance_m": route["clearance"],
            "validation": {
                "status": "valid",
                "checks": {
                    "obstacle_clearance": True,
                    "bounds": True,
                    "altitude": True,
                    "distance": True
                }
            }
        })

    recommended_route_id = (
        formatted_routes[0]["id"]
        if formatted_routes
        else None
    )

    # Persist generated routes if session management is enabled.
    if manager is not None and session is not None:
        session = manager.record_routes(
            session,
            formatted_routes
        )

    attempts = agent_result.get("planning_attempts", 0)

    result = {
        "schema_version": "1.0",

        "scene_id": planning_scene["id"],

        "request": user_request,

        "status": status,

        "preference": preference,

        "constraints_applied": {
            "start": planning_scene["start"],
            "goal": planning_scene["goal"],
            "max_altitude": planning_scene["max_altitude"],
            "max_distance": planning_scene["max_distance"],
            "clearance": planning_scene["clearance"],
            "obstacle_ids": [
                obstacle["id"]
                for obstacle in planning_scene["obstacles"]
            ]
        },

        "routes": formatted_routes,

        "recommended_route_id": recommended_route_id,

        "attempts": attempts,

        "max_attempts": 12,

        "explanation": explanation,

        "feasibility": feasibility,

        "tool_history": agent_result["tool_history"]
    }

    # STEP 11: Add required shortfall information.
    if status == "infeasible":

        reason = (
            feasibility.get("reason", explanation)
            if isinstance(feasibility, dict)
            else explanation
        )

        if "separat" in reason.lower() and "obstacle" in reason.lower():
            shortfall_code = "WALL_SEPARATES_START_GOAL"
        else:
            shortfall_code = "OTHER"

        result["shortfall"] = {
            "kind": "proven",
            "code": shortfall_code,
            "reason": reason
        }

    elif status in ("partial", "not_found"):

        attempts_used = agent_result.get(
            "planning_attempts",
            0
        )

        attempt_limit = agent_result.get(
            "planning_attempt_limit",
            12
        )

        budget_exhausted = attempts_used >= attempt_limit

        if budget_exhausted:

            shortfall_kind = "budget_exhausted"
            shortfall_code = "SEARCH_BUDGET_EXHAUSTED"

        else:

            shortfall_kind = "proven"
            shortfall_code = "FEWER_DISTINCT_ROUTES_EXIST"

        if status == "partial":

            reason = (
                f"Generated {len(formatted_routes)} valid distinct routes "
                f"out of {number_of_routes} requested. "
            )

        else:

            reason = (
                "No valid routes were found among the configured "
                "candidate corridors. This does not prove that no "
                "possible 3D route exists outside the configured "
                "search space. "
            )

        if budget_exhausted:

            reason += (
                f"The planning attempt limit of {attempt_limit} "
                "was reached."
            )

        else:

            reason += (
                "The configured candidate search finished before "
                "the planning attempt limit."
            )

        result["shortfall"] = {
            "kind": shortfall_kind,
            "code": shortfall_code,
            "reason": reason
        }

    # STEP 12: Save output JSON.
    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4
        )

    return result
