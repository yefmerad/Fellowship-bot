"""
State repository for managing conversation state across sessions and restarts.
Backed by MongoDB with in-memory caching for speed.
"""

from typing import Any, Dict, Optional
from app.database import col_bot_state

_MEMORY_STATE: Dict[str, Dict[str, Any]] = {}


class StateRepository:
    @staticmethod
    def get_state(user_id: str) -> Dict[str, Any]:
        """Retrieve conversation state for a user."""
        uid = str(user_id)
        if uid in _MEMORY_STATE:
            return _MEMORY_STATE[uid]

        doc = col_bot_state().find_one({"user_id": uid}, {"_id": 0})
        if doc and "data" in doc:
            _MEMORY_STATE[uid] = doc["data"]
            return doc["data"]

        default_state = {"stage": "MAIN"}
        _MEMORY_STATE[uid] = default_state
        return default_state

    @staticmethod
    def set_stage(user_id: str, stage: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Set user conversation stage and optional extra context."""
        uid = str(user_id)
        current = StateRepository.get_state(uid).copy()
        current["stage"] = stage
        if extra:
            current.update(extra)

        _MEMORY_STATE[uid] = current
        col_bot_state().update_one(
            {"user_id": uid},
            {"$set": {"user_id": uid, "data": current}},
            upsert=True
        )

    @staticmethod
    def clear_state(user_id: str) -> None:
        """Reset conversation state back to MAIN."""
        uid = str(user_id)
        default_state = {"stage": "MAIN"}
        _MEMORY_STATE[uid] = default_state
        col_bot_state().update_one(
            {"user_id": uid},
            {"$set": {"user_id": uid, "data": default_state}},
            upsert=True
        )

