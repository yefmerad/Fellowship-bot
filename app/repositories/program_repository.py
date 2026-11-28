"""
Repository for Fellowship Programs and Media Gallery.
Preserves existing programs_col structure:
{ "program_key": "sunday_service", "events": [ { "title": "...", "media": [ { "type": "photo", "url": "...", "public_id": "..." } ] } ] }
"""

from typing import Any, Dict, List, Optional
from app.database import col_programs


class ProgramRepository:
    @staticmethod
    def list_programs() -> Dict[str, List[Dict[str, Any]]]:
        """Fetch all programs as a dictionary {program_key: events_list}."""
        programs = {}
        for doc in col_programs().find({}, {"_id": 0}):
            key = doc.get("program_key")
            if key:
                programs[key] = doc.get("events", [])
        return programs

    @staticmethod
    def get_program(program_key: str) -> Optional[List[Dict[str, Any]]]:
        """Fetch events for a single program key."""
        doc = col_programs().find_one({"program_key": program_key}, {"_id": 0})
        return doc.get("events", []) if doc else None

    @staticmethod
    def save_program(program_key: str, events: List[Dict[str, Any]]) -> None:
        """Upsert a program and its events."""
        col_programs().update_one(
            {"program_key": program_key},
            {"$set": {"program_key": program_key, "events": events}},
            upsert=True
        )

    @staticmethod
    def delete_program(program_key: str) -> bool:
        """Delete an entire program."""
        res = col_programs().delete_one({"program_key": program_key})
        return res.deleted_count > 0

    @staticmethod
    def add_media_to_event(
        program_key: str,
        event_title: str,
        media_obj: Dict[str, str]
    ) -> None:
        """Append media object to an event under a program."""
        events = ProgramRepository.get_program(program_key) or []
        event_found = False
        for ev in events:
            if ev.get("title") == event_title:
                ev.setdefault("media", []).append(media_obj)
                event_found = True
                break
        if not event_found:
            events.append({"title": event_title, "media": [media_obj]})
        ProgramRepository.save_program(program_key, events)

    @staticmethod
    def delete_event(program_key: str, event_index: int) -> bool:
        """Delete an event by its index."""
        events = ProgramRepository.get_program(program_key) or []
        if 0 <= event_index < len(events):
            events.pop(event_index)
            ProgramRepository.save_program(program_key, events)
            return True
        return False

