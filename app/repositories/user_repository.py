"""
User and Settings repository for SIT CSF Fellowship Bot.
Maintains full backward compatibility with existing users_col and qualified_col.
"""

from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
from app.database import col_users, col_qualified, col_user_settings
from app.constants import DEFAULT_TIMEZONE, DEFAULT_DELIVERY_TIME, DEFAULT_BIBLE_TRANSLATION
from app.utils.timezone import now_str


class UserRepository:
    @staticmethod
    def get_user(user_id: str) -> Optional[Dict[str, Any]]:
        """Fetch user by string ID."""
        return col_users().find_one({"user_id": str(user_id)}, {"_id": 0})

    @staticmethod
    def save_user(user_data: Dict[str, Any]) -> None:
        """Upsert user record in MongoDB."""
        uid = str(user_data["user_id"])
        col_users().update_one({"user_id": uid}, {"$set": user_data}, upsert=True)

    @staticmethod
    def ensure_user(user_id: str, name: str, username: str) -> Dict[str, Any]:
        """Ensure user exists; create with defaults if first time."""
        uid = str(user_id)
        user = UserRepository.get_user(uid)
        if not user:
            user = {
                "user_id": uid,
                "name": name or "Fellowship Member",
                "username": username or "Unknown",
                "phone": None,
                "language": "English",
                "joined": now_str()[:10],
                "last_active": now_str(),
            }
            UserRepository.save_user(user)
            # Create default settings
            UserRepository.save_settings(uid, {
                "user_id": uid,
                "daily_verse_enabled": True,
                "delivery_time": DEFAULT_DELIVERY_TIME,
                "timezone": DEFAULT_TIMEZONE,
                "translation": DEFAULT_BIBLE_TRANSLATION,
                "language": "English",
                "announcement_notifications": True,
                "reading_plan_reminders": True,
            })
        else:
            # Update last active and username/name if changed
            updates = {"last_active": now_str()}
            if username and username != "Unknown" and user.get("username") != username:
                updates["username"] = username
            if name and user.get("name") != name:
                updates["name"] = name
            col_users().update_one({"user_id": uid}, {"$set": updates})
            user.update(updates)
        return user

    @staticmethod
    def count_users() -> int:
        """Return total count of registered users."""
        return col_users().count_documents({})

    @staticmethod
    def list_users(page: int = 0, page_size: int = 8, search_query: Optional[str] = None) -> Tuple[List[Dict[str, Any]], int]:
        """List paginated users with optional search."""
        query = {}
        if search_query:
            sq = search_query.strip()
            query = {
                "$or": [
                    {"name": {"$regex": sq, "$options": "i"}},
                    {"username": {"$regex": sq, "$options": "i"}},
                    {"user_id": {"$regex": sq, "$options": "i"}},
                    {"phone": {"$regex": sq, "$options": "i"}},
                ]
            }
        total = col_users().count_documents(query)
        cursor = col_users().find(query, {"_id": 0}).sort("joined", -1).skip(page * page_size).limit(page_size)
        return list(cursor), total

    @staticmethod
    def is_qualified(user_id: str) -> bool:
        """Check if user has qualified privileges to view programs/gallery."""
        return col_qualified().find_one({"user_id": str(user_id)}) is not None

    @staticmethod
    def qualify_user(user_id: str) -> None:
        """Grant qualified permission."""
        col_qualified().update_one({"user_id": str(user_id)}, {"$set": {"user_id": str(user_id)}}, upsert=True)

    @staticmethod
    def unqualify_user(user_id: str) -> None:
        """Revoke qualified permission."""
        col_qualified().delete_one({"user_id": str(user_id)})

    @staticmethod
    def count_qualified() -> int:
        """Count qualified users."""
        return col_qualified().count_documents({})

    @staticmethod
    def get_settings(user_id: str) -> Dict[str, Any]:
        """Fetch user delivery & notification preferences."""
        uid = str(user_id)
        doc = col_user_settings().find_one({"user_id": uid}, {"_id": 0})
        if not doc:
            return {
                "user_id": uid,
                "daily_verse_enabled": True,
                "delivery_time": DEFAULT_DELIVERY_TIME,
                "timezone": DEFAULT_TIMEZONE,
                "translation": DEFAULT_BIBLE_TRANSLATION,
                "language": "English",
                "announcement_notifications": True,
                "reading_plan_reminders": True,
            }
        return doc

    @staticmethod
    def save_settings(user_id: str, settings: Dict[str, Any]) -> None:
        """Save user preferences."""
        uid = str(user_id)
        settings["user_id"] = uid
        col_user_settings().update_one({"user_id": uid}, {"$set": settings}, upsert=True)

    @staticmethod
    def get_subscribed_users() -> List[Dict[str, Any]]:
        """Fetch all users who have daily verse notifications enabled."""
        subscribed_settings = col_user_settings().find(
            {"daily_verse_enabled": {"$ne": False}},
            {"_id": 0}
        )
        return list(subscribed_settings)

    @staticmethod
    def get_announcement_subscribers() -> List[Dict[str, Any]]:
        """Fetch all users who have announcement notifications enabled."""
        subscribed_settings = col_user_settings().find(
            {"announcement_notifications": {"$ne": False}},
            {"_id": 0}
        )
        return list(subscribed_settings)
