import json
import threading
from datetime import date, datetime
from pathlib import Path

CALENDAR_FILE = Path(__file__).resolve().parent.parent / "calendar.json"

_WRITE_LOCK = threading.RLock()

CALENDAR_TOOLS = [
    {
        "name": "list_events",
        "description": "List the user's calendar events between two dates, inclusive.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "YYYY-MM-DD"},
            },
            "required": ["start_date", "end_date"],
        },
    },
    {
        "name": "add_event",
        "description": "Add an event to the user's calendar. Use only when the user asks to add one.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "start": {"type": "string", "description": "Local time, YYYY-MM-DDTHH:MM"},
            },
            "required": ["title", "start"],
        },
    },
]


def _load() -> list:
    with _WRITE_LOCK:
        if not CALENDAR_FILE.exists():
            return []
        return json.loads(CALENDAR_FILE.read_text(encoding="utf-8"))


def list_events(start_date: str, end_date: str) -> list:
    first, last = date.fromisoformat(start_date), date.fromisoformat(end_date)
    matches = [e for e in _load() if first <= datetime.fromisoformat(e["start"]).date() <= last]
    return sorted(matches, key=lambda e: e["start"])


def add_event(title: str, start: str) -> dict:
    event = {"title": title, "start": datetime.fromisoformat(start).isoformat(timespec="minutes")}
    with _WRITE_LOCK:  # parallel adds must not overwrite each other
        events = _load() + [event]
        CALENDAR_FILE.write_text(json.dumps(events, indent=2), encoding="utf-8")
    return event
