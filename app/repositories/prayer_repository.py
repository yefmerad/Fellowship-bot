"""
Prayer Request and Prayer Journal repository for SIT CSF Fellowship Bot.
Preserves existing prayer_requests records while enhancing with categories, status, notes, and journal.
"""

from typing import Any, Dict, List, Optional, Tuple
from app.database import col_prayer, col_prayer_journal
from app.utils.timezone import now_str


def _next_prayer_id() -> str:
    """Generate next sequential integer string ID for prayer requests."""
    highest = 0
    for doc in col_prayer().find({}, {"pid": 1}):
        try:
            val = int(doc.get("pid", 0))
            if val > highest:
                highest = val
        except (ValueError, TypeError):
            pass
    return str(highest + 1)


class PrayerRepository:
    @staticmethod
    def create_prayer(data: Dict[str, Any]) -> str:
        """Create new prayer request and persist to MongoDB."""
        pid = _next_prayer_id()
        data["pid"] = pid
        data.setdefault("time", now_str())
        data.setdefault("status", "Received")
        data.setdefault("category", "Personal")
        data.setdefault("is_private", False)
        data.setdefault("notes", "")
        data.setdefault("response", "")
        col_prayer().insert_one(data)
        return pid

    @staticmethod
    def get_prayer(pid: str) -> Optional[Dict[str, Any]]:
        """Fetch a prayer request by ID."""
        return col_prayer().find_one({"pid": str(pid)}, {"_id": 0})

    @staticmethod
    def list_prayers(
        category: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 0,
        page_size: int = 8
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List prayer requests with optional filtering and pagination."""
        query = {}
        if category and category != "All":
            query["category"] = category
        if status and status != "All":
            query["status"] = status

        total = col_prayer().count_documents(query)
        cursor = col_prayer().find(query, {"_id": 0}).sort("time", -1).skip(page * page_size).limit(page_size)
        return list(cursor), total

    @staticmethod
    def update_prayer(pid: str, updates: Dict[str, Any]) -> bool:
        """Update prayer request fields."""
        updates["updated_at"] = now_str()
        res = col_prayer().update_one({"pid": str(pid)}, {"$set": updates})
        return res.modified_count > 0

    @staticmethod
    def delete_prayer(pid: str) -> bool:
        """Delete prayer request."""
        res = col_prayer().delete_one({"pid": str(pid)})
        return res.deleted_count > 0

    @staticmethod
    def get_user_prayers(user_id: str) -> List[Dict[str, Any]]:
        """Get all prayer requests submitted by a specific user."""
        cursor = col_prayer().find({"user_id": str(user_id)}, {"_id": 0}).sort("time", -1)
        return list(cursor)

    @staticmethod
    def count_prayers(query: Optional[Dict[str, Any]] = None) -> int:
        """Count prayer requests matching query."""
        return col_prayer().count_documents(query or {})

    # ── Personal Prayer Journal ───────────────────────────────────

    @staticmethod
    def add_journal_entry(user_id: str, title: str, text: str) -> None:
        """Add entry to user's private prayer journal."""
        doc = {
            "user_id": str(user_id),
            "title": title or "Personal Prayer",
            "text": text,
            "created_at": now_str(),
            "is_answered": False,
        }
        col_prayer_journal().insert_one(doc)

    @staticmethod
    def get_user_journal(user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Fetch user's private prayer journal entries."""
        cursor = col_prayer_journal().find({"user_id": str(user_id)}, {"_id": 0}).sort("created_at", -1).limit(limit)
        return list(cursor)

    @staticmethod
    def mark_journal_answered(user_id: str, entry_id_or_title: str) -> bool:
        """Mark a journal prayer as answered."""
        res = col_prayer_journal().update_one(
            {"user_id": str(user_id), "title": entry_id_or_title},
            {"$set": {"is_answered": True, "answered_at": now_str()}}
        )
        return res.modified_count > 0

