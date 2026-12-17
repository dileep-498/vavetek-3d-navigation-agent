
import json
import copy
import re
import math

from llm.olllama_provider import OllamaProvider
import os
from dotenv import load_dotenv

from llm.olllama_provider import OllamaProvider
from llm.openai_provider import OpenAIProvider

class NavigationAgent:

    SYSTEM_PROMPT = """
You are an AI assistant for a 3D drone navigation system.

Understand the user's natural language request.

Extract these fields:

1. number_of_routes: integer
2. preference: "shortest" or "clearance"
3. max_altitude: number or null
4. max_distance: number or null
5. required_clearance: number or null

Rules:
- Identify the requested number of routes.
- Shortest route means preference "shortest".
- Maximum clearance means preference "clearance".
- Do not invent numerical constraints.
- Use null for unspecified constraints.
- Return only a valid JSON object.
"""

    def __init__(self):

        load_dotenv()

        provider = os.getenv("LLM_PROVIDER", "ollama").lower()

        if provider == "ollama":

            self.llm = OllamaProvider(
                model=os.getenv("LLM_MODEL", "qwen2.5:1.5b"),
                base_url=os.getenv(
                    "LLM_BASE_URL",
                    "http://localhost:11434"
                )
            )

        elif provider in ("openai", "openai-compatible"):

            self.llm = OpenAIProvider()

        else:
            raise ValueError(
                f"Unsupported LLM provider: {provider}"
            )

    @staticmethod
    def parse_json(response):

        response = response.strip()

        if response.startswith("```"):

            lines = response.splitlines()

            if lines and lines[0].strip().startswith("```"):
                lines = lines[1:]

            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]

            response = "\n".join(lines).strip()

        try:

            result = json.loads(response)

            if not isinstance(result, dict):
                raise ValueError(
                    "LLM response must be a JSON object"
                )

            return result

        except json.JSONDecodeError as error:

            raise ValueError(
                f"LLM did not return valid JSON: {response}"
            ) from error

    @staticmethod
    def extract_number(patterns, text):

        for pattern in patterns:

            match = re.search(
                pattern,
                text,
                re.IGNORECASE
            )

            if match:

                value = float(match.group(1))

                if not math.isfinite(value):
                    raise ValueError(
                        "Constraint must be a finite number"
                    )

                return value

        return None

    @classmethod
    def extract_explicit_constraints(cls, user_request):

        text = user_request.lower()

        extracted = {}

        # Extract number of requested routes.
        route_match = re.search(
            r"\b(\d+)\s+(?:distinct\s+|valid\s+)*routes?\b",
            text
        )

        if route_match:
            extracted["number_of_routes"] = int(
                route_match.group(1)
            )

        # Extract maximum altitude.
        altitude_patterns = [
            r"\b(?:maximum|max)\s+altitude"
            r"\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)",

            r"\baltitude\s+(?:limit|cap)"
            r"\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)"
        ]

        altitude = cls.extract_number(
            altitude_patterns,
            text
        )

        if altitude is not None:
            extracted["max_altitude"] = altitude

        # Extract maximum distance.
        distance_patterns = [
            r"\b(?:maximum|max)\s+distance"
            r"\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)",

            r"\bdistance\s+limit"
            r"\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)"
        ]

        distance = cls.extract_number(
            distance_patterns,
            text
        )

        if distance is not None:
            extracted["max_distance"] = distance

        # Extract required/minimum clearance.
        # "Maximum clearance" is a ranking preference,
        # not a minimum-clearance constraint.
        clearance_patterns = [
            r"\b(?:required|minimum|min)\s+clearance"
            r"\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)",

            r"\bclearance\s+(?:at least|minimum)"
            r"\s*(\d+(?:\.\d+)?)"
        ]

        clearance = cls.extract_number(
            clearance_patterns,
            text
        )

        if clearance is not None:
            extracted["required_clearance"] = clearance

        # Extract preference.
        if re.search(
            r"\b(maximum|max|highest|greatest)\s+clearance\b",
            text
        ):
            extracted["preference"] = "clearance"

        elif re.search(
            r"\b(shortest|minimum length|least distance)\b",
            text
        ):
            extracted["preference"] = "shortest"

        return extracted

    def understand_request(self, user_request):

        response = self.llm.generate(
            prompt=user_request,
            system=self.SYSTEM_PROMPT
        )

        print("\nREQUEST UNDERSTANDING:")
        print(response)

        # First understand the request using the LLM.
        intent = self.parse_json(response)

        # Independently extract explicit constraints using Python.
        explicit = self.extract_explicit_constraints(
            user_request
        )

        # Explicit user instructions take priority over
        # incomplete or incorrect LLM extraction.
        intent.update(explicit)

        # Apply safe defaults.
        intent.setdefault("number_of_routes", 1)
        intent.setdefault("preference", "shortest")
        intent.setdefault("max_altitude", None)
        intent.setdefault("max_distance", None)
        intent.setdefault("required_clearance", None)

        print("\nFINAL VERIFIED INTENT:")
        print(json.dumps(intent, indent=4))

        return intent

    def apply_intent(self, scene, intent):

        planning_scene = copy.deepcopy(scene)

        number_of_routes = intent.get(
            "number_of_routes", 1
        )

        if (
            not isinstance(number_of_routes, int)
            or isinstance(number_of_routes, bool)
            or number_of_routes < 1
        ):
            raise ValueError(
                "Invalid number_of_routes"
            )

        max_altitude = intent.get("max_altitude")

        if max_altitude is not None:

            if (
                not isinstance(max_altitude, (int, float))
                or isinstance(max_altitude, bool)
                or not math.isfinite(max_altitude)
                or max_altitude < 0
            ):
                raise ValueError("Invalid max_altitude")

            planning_scene["max_altitude"] = min(
                planning_scene["max_altitude"],
                max_altitude
            )

        max_distance = intent.get("max_distance")

        if max_distance is not None:

            if (
                not isinstance(max_distance, (int, float))
                or isinstance(max_distance, bool)
                or not math.isfinite(max_distance)
                or max_distance <= 0
            ):
                raise ValueError("Invalid max_distance")

            planning_scene["max_distance"] = min(
                planning_scene["max_distance"],
                max_distance
            )

        required_clearance = intent.get(
            "required_clearance"
        )

        if required_clearance is not None:

            if (
                not isinstance(required_clearance, (int, float))
                or isinstance(required_clearance, bool)
                or not math.isfinite(required_clearance)
                or required_clearance < 0
            ):
                raise ValueError(
                    "Invalid required_clearance"
                )

            planning_scene["clearance"] = max(
                planning_scene["clearance"],
                required_clearance
            )

        preference = intent.get(
            "preference",
            "shortest"
        )

        if preference not in ["shortest", "clearance"]:
            preference = "shortest"

        planning_scene["preference"] = preference

        return planning_scene, number_of_routes
