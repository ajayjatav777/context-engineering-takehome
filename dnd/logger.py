import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict


class SessionLogger:
    """Handles persistent storage and retrieval of game sessions"""

    def __init__(self, log_dir: str = "game_sessions"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

    def create_session(self) -> str:
        """Create a new session ID with timestamp"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"session_{timestamp}"

    def log_event(self, session_id: str, event: Dict):
        """Append an event to the session log"""
        log_file = self.log_dir / f"{session_id}.jsonl"
        event["timestamp"] = event.get("timestamp", datetime.now().isoformat())

        with open(log_file, "a") as f:
            f.write(json.dumps(event) + "\n")

    def get_session_log(self, session_id: str) -> List[Dict]:
        """Retrieve all events from a session"""
        log_file = self.log_dir / f"{session_id}.jsonl"

        if not log_file.exists():
            return []

        events = []
        with open(log_file, "r") as f:
            for line in f:
                if line.strip():
                    events.append(json.loads(line))
        return events

    def list_sessions(self) -> List[str]:
        """List all available session IDs"""
        return sorted([f.stem for f in self.log_dir.glob("session_*.jsonl")], reverse=True)

    def session_exists(self, session_id: str) -> bool:
        """Check if a session exists"""
        log_file = self.log_dir / f"{session_id}.jsonl"
        return log_file.exists()