
import json
from navigation.route_validator import validate_route
from navigation.route_generator import generate_routes
from navigation.route_validator import validate_route
from navigation.feasibility_checker import prove_infeasible


class ToolExecutor:

    MAX_TOOL_RETRIES = 3

    def __init__(self, scene):
        self.scene = scene
        self.routes = []
        self.feasibility = None
        self.validation_results = []

        # Maximum 12 route-planning attempts per request
        self.planning_budget = {
            "limit": 12,
            "used": 0
        }

    SYSTEM_PROMPT = """
You are an AI agent controlling a 3D drone navigation system.

You have three available tools:

1. prove_infeasible
2. generate_routes
3. validate_routes

Your job is to select the first appropriate tool.

The feasibility check must always be performed first.

Return ONLY one JSON object.

Example:
{"tool":"prove_infeasible","arguments":{}}

Do not return multiple JSON objects.
Do not invent tool results.
"""

    # --------------------------------------------------
    # EXECUTE TOOL
    # --------------------------------------------------

    def execute_tool(self, tool_name, arguments):

        if not isinstance(arguments, dict):
            raise ValueError("Arguments must be a JSON object")

        # TOOL 1: FEASIBILITY CHECK

        if tool_name == "prove_infeasible":

            self.feasibility = prove_infeasible(self.scene)

            return self.feasibility

        # TOOL 2: GENERATE ROUTES

        elif tool_name == "generate_routes":

            if self.feasibility is None:
                raise ValueError("Check feasibility first")

            if self.feasibility["infeasible"]:
                raise ValueError("Scene is infeasible")

            number = arguments.get("number_of_routes", 1)

            if not isinstance(number, int) or isinstance(number, bool):
                raise ValueError("number_of_routes must be an integer")

            if number < 1:
                raise ValueError("number_of_routes must be at least 1")

            self.routes = generate_routes(
                self.scene,
                number_of_routes=number,
                attempt_budget=self.planning_budget
            )

            return {
                "generated_count": len(self.routes),
                "routes": self.routes,
                "planning_attempts": self.planning_budget["used"],
                "planning_attempt_limit": self.planning_budget["limit"]
            }

        # TOOL 3: VALIDATE ROUTES

        elif tool_name == "validate_routes":

            if self.feasibility is None:
                raise ValueError("Check feasibility first")

            if self.feasibility["infeasible"]:
                raise ValueError("Cannot validate routes in an infeasible scene")

            valid_routes = []
            self.validation_results = []

            for route in self.routes:

                result = validate_route(
                    route["waypoints"],
                    self.scene
                )

                self.validation_results.append(result)

                if result["valid"]:
                    valid_routes.append(route)

            self.routes = valid_routes

            valid_count = len(valid_routes)

            return {
                "valid_count": valid_count,
                "valid_routes": valid_routes,
                "validation_results": self.validation_results
            }

        else:
            raise ValueError(f"Unknown tool: {tool_name}")

    # --------------------------------------------------
    # RETRY FAILED TOOL EXECUTIONS
    # --------------------------------------------------

    def execute_with_retries(self, tool_name, arguments):

        last_error = None

        # Initial attempt + maximum 3 retries
        for attempt in range(self.MAX_TOOL_RETRIES + 1):

            try:

                result = self.execute_tool(
                    tool_name,
                    arguments
                )

                return {
                    "result": result,
                    "retry_count": attempt
                }

            except Exception as error:

                last_error = error

                print(
                    f"Tool {tool_name} failed "
                    f"(attempt {attempt + 1}/"
                    f"{self.MAX_TOOL_RETRIES + 1}): {error}"
                )

        raise RuntimeError(
            f"Tool {tool_name} failed after "
            f"{self.MAX_TOOL_RETRIES} retries: {last_error}"
        )

    # --------------------------------------------------
    # PARSE LLM JSON RESPONSE
    # --------------------------------------------------

    @staticmethod
    def parse_json(response):

        response = response.strip()

        if response.startswith("```"):

            lines = response.splitlines()

            if lines[-1].strip() == "```":
                lines = lines[1:-1]

            response = "\n".join(lines).strip()

        decoder = json.JSONDecoder()

        for index, character in enumerate(response):

            if character == "{":

                try:

                    result, _ = decoder.raw_decode(
                        response[index:]
                    )

                    if isinstance(result, dict):
                        return result

                except json.JSONDecodeError:
                    continue

        raise ValueError("LLM did not return valid JSON")

    # --------------------------------------------------
    # MAIN AGENT WORKFLOW
    # --------------------------------------------------

    def run(self, llm, user_request, number_of_routes):

        tool_history = []

        # STEP 1: ASK LLM TO SELECT FIRST TOOL

        prompt = f"""
USER REQUEST:
{user_request}

SCENE:
{json.dumps(self.scene)}

REQUESTED ROUTES:
{number_of_routes}

Select the first tool required for this task.

Return only:
{{"tool":"tool_name","arguments":{{}}}}
"""

        response = llm.generate(
            prompt=prompt,
            system=self.SYSTEM_PROMPT
        )

        print("\nLLM FIRST TOOL SELECTION:")
        print(response)

        try:

            action = self.parse_json(response)
            first_tool = action.get("tool")

        except (ValueError, AttributeError):

            first_tool = None

        # STEP 2: ALWAYS CHECK FEASIBILITY FIRST

        if first_tool != "prove_infeasible":

            print(
                "LLM selected an incorrect or invalid first tool:",
                first_tool,
                "- executing prove_infeasible instead."
            )

        execution = self.execute_with_retries(
            "prove_infeasible",
            {}
        )

        result = execution["result"]

        tool_history.append({
            "step": 1,
            "tool": "prove_infeasible",
            "arguments": {},
            "retry_count": execution["retry_count"],
            "result": result
        })

        # STEP 3: STOP IF SCENE IS INFEASIBLE

        if result["infeasible"]:

            return {
                "final": result["reason"],
                "routes": [],
                "valid_count": 0,
                "feasibility": result,
                "tool_history": tool_history,
                "planning_attempts": self.planning_budget["used"]
            }

        # STEP 4: GENERATE ROUTES

        generation_arguments = {
            "number_of_routes": number_of_routes
        }

        execution = self.execute_with_retries(
            "generate_routes",
            generation_arguments
        )

        result = execution["result"]

        tool_history.append({
            "step": 2,
            "tool": "generate_routes",
            "arguments": generation_arguments,
            "retry_count": execution["retry_count"],
            "result": result
        })

        # STEP 5: VALIDATE GENERATED ROUTES

        execution = self.execute_with_retries(
            "validate_routes",
            {}
        )

        result = execution["result"]

        tool_history.append({
            "step": 3,
            "tool": "validate_routes",
            "arguments": {},
            "retry_count": execution["retry_count"],
            "result": result
        })

        # STEP 6: PREPARE ACTUAL RESULTS FOR LLM

        valid_count = len(self.routes)

        final_prompt = f"""
USER REQUEST:
{user_request}

ACTUAL TOOL RESULTS:
{json.dumps(tool_history)}

VALID ROUTES:
{json.dumps(self.routes)}

VALID ROUTE COUNT:
{valid_count}

Explain the actual results.

Do not invent routes, distances, or coordinates.
Do not claim more routes were generated than the tool results show.
Mention if fewer routes were found than requested.
Return a short explanation only.
"""

        explanation = llm.generate(
            prompt=final_prompt,
            system="""
You explain the results of a 3D drone navigation agent.

Use only the supplied Python tool results.
Never invent coordinates, distances, or route information.
"""
        )

        # STEP 7: RETURN FINAL RESULTS

        return {
            "final": explanation.strip(),
            "routes": self.routes,
            "valid_count": valid_count,
            "feasibility": self.feasibility,
            "tool_history": tool_history,
            "planning_attempts": self.planning_budget["used"],
            "planning_attempt_limit": self.planning_budget["limit"]
        }
