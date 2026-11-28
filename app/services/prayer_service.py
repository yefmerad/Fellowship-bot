"""
Prayer Service for SIT CSF Fellowship Bot.
Handles intercessory prayer requests, privacy management, category filtering,
and prayer team communication.
"""

from typing import Any, Dict, List, Optional, Tuple
from app.repositories.prayer_repository import PrayerRepository
from app.constants import PRAYER_CATEGORIES, DEFAULT_TEAM_LEADERS


class PrayerService:
    @staticmethod
    def submit_request(
        user_id: str,
        name: str,
        phone: str,
        username: str,
        text: str,
        category: str = "Personal",
        is_private: bool = False
    ) -> str:
        """Create and persist prayer request."""
        data = {
            "user_id": str(user_id),
            "name": name.strip(),
            "phone": phone.strip(),
            "username": username or "Unknown",
            "text": text.strip(),
            "category": category if category in PRAYER_CATEGORIES else "Personal",
            "is_private": bool(is_private),
            "status": "Received",
            "notes": "",
            "response": "",
        }
        return PrayerRepository.create_prayer(data)

    @staticmethod
    def get_categories() -> List[str]:
        """Return allowed prayer request categories."""
        return PRAYER_CATEGORIES

    @staticmethod
    def get_prayer(pid: str) -> Optional[Dict[str, Any]]:
        """Fetch prayer by ID."""
        return PrayerRepository.get_prayer(pid)

    @staticmethod
    def list_prayers_for_team(
        category: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 0,
        page_size: int = 8
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Fetch prayers for authorized prayer leaders and admins."""
        return PrayerRepository.list_prayers(category, status, page, page_size)

    @staticmethod
    def update_status(pid: str, new_status: str, notes: str = "", response: str = "") -> bool:
        """Update prayer status and add notes/response."""
        updates: Dict[str, Any] = {"status": new_status}
        if notes:
            updates["notes"] = notes
        if response:
            updates["response"] = response
        return PrayerRepository.update_prayer(pid, updates)

    @staticmethod
    def delete_prayer(pid: str) -> bool:
        """Delete prayer request."""
        return PrayerRepository.delete_prayer(pid)

    @staticmethod
    def get_user_prayers(user_id: str) -> List[Dict[str, Any]]:
        """Fetch prayer requests submitted by a user."""
        return PrayerRepository.get_user_prayers(user_id)

