
import json
from pathlib import Path
from datetime import datetime, timezone
import copy


class SessionManager:

    def __init__(self, session_file="session.json"):
        self.session_file = Path(session_file)

    def create_session(self, scene):
        """Create a new session using the original scene."""

        session = {
            "session_id": f"session_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}",
            "scene_id": scene["id"],
            "scene": copy.deepcopy(scene),
            "constraints": {
                "max_altitude": scene["max_altitude"],
                "max_distance": scene["max_distance"],
                "clearance": scene["clearance"]
            },
            "previous_routes": [],
            "request_history": []
        }

        self.save_session(session)
        return session

    def save_session(self, session):
        """Persist the complete session to a JSON file."""

        self.session_file.parent.mkdir(parents=True, exist_ok=True)

        with open(self.session_file, "w", encoding="utf-8") as file:
            json.dump(session, file, indent=4)

    def load_session(self):
        """Load an existing session."""

        if not self.session_file.exists():
            raise FileNotFoundError(
                f"Session file not found: {self.session_file}"
            )

        with open(self.session_file, "r", encoding="utf-8") as file:
            session = json.load(file)

        return session

    def update_session(self, session, intent, user_request=None):
        """
        Apply new constraints without relaxing existing hard constraints.
        """

        updated_session = copy.deepcopy(session)
        scene = updated_session["scene"]

        user_altitude = intent.get("max_altitude")
        if user_altitude is not None:
            scene["max_altitude"] = min(
                scene["max_altitude"], user_altitude
            )

        user_distance = intent.get("max_distance")
        if user_distance is not None:
            scene["max_distance"] = min(
                scene["max_distance"], user_distance
            )

        user_clearance = intent.get("required_clearance")
        if user_clearance is not None:
            scene["clearance"] = max(
                scene["clearance"], user_clearance
            )

        preference = intent.get("preference")
        if preference is not None:
            if preference not in ["shortest", "clearance"]:
                raise ValueError("Invalid route preference")
            scene["preference"] = preference

        updated_session["constraints"] = {
            "max_altitude": scene["max_altitude"],
            "max_distance": scene["max_distance"],
            "clearance": scene["clearance"]
        }

        if user_request:
            updated_session["request_history"].append(user_request)

        self.save_session(updated_session)
        return updated_session

    def record_routes(self, session, routes):
        """Store the latest generated routes in the session."""

        updated_session = copy.deepcopy(session)
        updated_session["previous_routes"] = copy.deepcopy(routes)

        self.save_session(updated_session)
        return updated_session
