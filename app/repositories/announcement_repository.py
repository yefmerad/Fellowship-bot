"""
Repository for Fellowship Announcements.
Preserves existing ann_col records while adding categories, priority, and scheduled state.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from app.database import col_announcements
from app.utils.timezone import now_str


def _next_aid() -> str:
    """Generate next sequential integer string ID for announcements."""
    highest = 0
    for doc in col_announcements().find({}, {"aid": 1}):
        try:
            val = int(doc.get("aid", 0))
            if val > highest:
                highest = val
        except (ValueError, TypeError):
            pass
    return str(highest + 1)


class AnnouncementRepository:
    @staticmethod
    def create_announcement(data: Dict[str, Any]) -> str:
        """Create new announcement and persist."""
        aid = _next_aid()
        data["aid"] = aid
        data.setdefault("created_at", now_str())
        data.setdefault("active", True)
        data.setdefault("category", "General")
        data.setdefault("priority", "Normal")
        col_announcements().insert_one(data)
        return aid

    @staticmethod
    def get_announcement(aid: str) -> Optional[Dict[str, Any]]:
        """Fetch announcement by ID."""
        return col_announcements().find_one({"aid": str(aid)}, {"_id": 0})

    @staticmethod
    def update_announcement(aid: str, updates: Dict[str, Any]) -> bool:
        """Update matching announcements, including legacy records with numeric IDs."""
        aid_values: List[Any] = [str(aid)]
        try:
            numeric_aid = int(aid)
            if numeric_aid not in aid_values:
                aid_values.append(numeric_aid)
        except (ValueError, TypeError):
            pass

        result = col_announcements().update_many(
            {"aid": {"$in": aid_values}},
            {"$set": updates},
        )
        return result.matched_count > 0

    @staticmethod
    def list_all_announcements() -> List[Dict[str, Any]]:
        """List all announcements."""
        cursor = col_announcements().find({}, {"_id": 0}).sort("start", -1)
        return list(cursor)

    @staticmethod
    def list_active_announcements() -> List[Dict[str, Any]]:
        """List active and non-expired announcements."""
        now = datetime.now()
        all_anns = col_announcements().find({"active": {"$ne": False}}, {"_id": 0}).sort("start", -1)
        active_list = []
        for a in all_anns:
            end_str = a.get("end")
            if end_str and end_str.lower() != "none":
                try:
                    end_dt = datetime.strptime(end_str, "%Y-%m-%d %H:%M")
                    if now > end_dt:
                        continue
                except Exception:
                    pass
            active_list.append(a)
        return active_list

    @staticmethod
    def delete_announcement(aid: str) -> bool:
        """Delete announcement."""
        res = col_announcements().delete_one({"aid": str(aid)})
        return res.deleted_count > 0

    @staticmethod
    def count_active() -> int:
        """Count active announcements."""
        return len(AnnouncementRepository.list_active_announcements())

