"""
Repository for Bible Reading Plans and User Progress in SIT CSF Fellowship Bot.
"""

from typing import Any, Dict, List, Optional
from app.database import col_reading_progress
from app.utils.timezone import now_str


class ReadingPlanRepository:
    @staticmethod
    def get_user_progress(user_id: str, plan_id: str) -> Optional[Dict[str, Any]]:
        """Fetch user's reading plan progress."""
        return col_reading_progress().find_one(
            {"user_id": str(user_id), "plan_id": plan_id},
            {"_id": 0}
        )

    @staticmethod
    def enroll_user(user_id: str, plan_id: str) -> Dict[str, Any]:
        """Enroll a user in a reading plan."""
        uid = str(user_id)
        doc = {
            "user_id": uid,
            "plan_id": plan_id,
            "started_at": now_str(),
            "completed_days": [],
            "last_completed_at": None,
            "status": "active",
        }
        col_reading_progress().update_one(
            {"user_id": uid, "plan_id": plan_id},
            {"$set": doc},
            upsert=True
        )
        return doc

    @staticmethod
    def mark_day_completed(user_id: str, plan_id: str, day: int) -> Dict[str, Any]:
        """Mark a specific day as read in the plan."""
        uid = str(user_id)
        col_reading_progress().update_one(
            {"user_id": uid, "plan_id": plan_id},
            {
                "$addToSet": {"completed_days": day},
                "$set": {"last_completed_at": now_str(), "status": "active"}
            },
            upsert=True
        )
        return ReadingPlanRepository.get_user_progress(uid, plan_id) or {}

    @staticmethod
    def get_all_user_plans(user_id: str) -> List[Dict[str, Any]]:
        """Get all plans the user has joined."""
        cursor = col_reading_progress().find({"user_id": str(user_id)}, {"_id": 0})
        return list(cursor)

    @staticmethod
    def leave_plan(user_id: str, plan_id: str) -> bool:
        """User leaves/resets a plan."""
        res = col_reading_progress().delete_one({"user_id": str(user_id), "plan_id": plan_id})
        return res.deleted_count > 0

