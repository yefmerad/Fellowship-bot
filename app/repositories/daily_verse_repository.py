"""
Repository for Daily Bible Verse selections and deliveries.
Ensures zero duplicate deliveries, persistent storage, and full administrative auditability.
"""

from typing import Any, Dict, List, Optional
from pymongo.errors import DuplicateKeyError
from app.database import col_daily_verses, col_daily_deliveries
from app.utils.timezone import now_str, today_date_str


class DailyVerseRepository:
    @staticmethod
    def get_verse_for_date(date_str: str) -> Optional[Dict[str, Any]]:
        """Fetch daily verse selection for a given date (YYYY-MM-DD)."""
        return col_daily_verses().find_one({"date": date_str}, {"_id": 0})

    @staticmethod
    def save_daily_verse(verse_data: Dict[str, Any]) -> None:
        """Upsert daily verse selection for the day."""
        date_str = verse_data["date"]
        col_daily_verses().update_one(
            {"date": date_str},
            {"$set": verse_data},
            upsert=True
        )

    @staticmethod
    def list_past_verses(limit: int = 30) -> List[Dict[str, Any]]:
        """Fetch previously delivered verses to avoid repetition and support archive browsing."""
        cursor = col_daily_verses().find(
            {"is_approved": {"$ne": False}},
            {"_id": 0}
        ).sort("date", -1).limit(limit)
        return list(cursor)

    @staticmethod
    def get_recent_references(days: int = 60) -> List[str]:
        """Get list of scripture references used in the past N days."""
        past = DailyVerseRepository.list_past_verses(limit=days)
        return [p.get("reference", "") for p in past if p.get("reference")]

    @staticmethod
    def has_delivered_today(user_id: str, date_str: str) -> bool:
        """Check if user has already received the daily verse for the given date."""
        doc = col_daily_deliveries().find_one({
            "user_id": str(user_id),
            "date": date_str,
            "status": "success"
        })
        return doc is not None

    @staticmethod
    def record_delivery(
        user_id: str,
        date_str: str,
        status: str,
        error: Optional[str] = None
    ) -> bool:
        """
        Record delivery attempt. Returns True if successfully recorded or updated.
        Uses MongoDB unique index on (user_id, date) to prevent duplicates.
        """
        uid = str(user_id)
        doc = {
            "user_id": uid,
            "date": date_str,
            "status": status,
            "error": error,
            "timestamp": now_str(),
        }
        try:
            col_daily_deliveries().update_one(
                {"user_id": uid, "date": date_str},
                {"$set": doc},
                upsert=True
            )
            return True
        except DuplicateKeyError:
            return False

    @staticmethod
    def get_delivery_stats(date_str: str) -> Dict[str, int]:
        """Return delivery statistics for a specific day."""
        total = col_daily_deliveries().count_documents({"date": date_str})
        success = col_daily_deliveries().count_documents({"date": date_str, "status": "success"})
        failed = col_daily_deliveries().count_documents({"date": date_str, "status": "failed"})
        blocked = col_daily_deliveries().count_documents({"date": date_str, "status": "blocked"})
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "blocked": blocked,
        }

    @staticmethod
    def get_failed_deliveries(date_str: str) -> List[Dict[str, Any]]:
        """Fetch list of failed deliveries for retry."""
        cursor = col_daily_deliveries().find(
            {"date": date_str, "status": "failed"},
            {"_id": 0}
        )
        return list(cursor)

