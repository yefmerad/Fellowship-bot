"""
Role-based access control and authorization utilities for SIT CSF Fellowship Bot.
"""

from typing import Union, List
from app.config import config
from app.constants import DEFAULT_ADMIN_IDS, DEFAULT_TEAM_LEADERS, UserRole


def is_super_admin(user_id: Union[int, str]) -> bool:
    """Check if the user is the Super Administrator."""
    try:
        uid = int(user_id)
        return uid == config.SUPER_ADMIN_ID
    except (ValueError, TypeError):
        return False


def is_admin(user_id: Union[int, str]) -> bool:
    """Check if the user is an Administrator or Super Admin."""
    try:
        uid = int(user_id)
        return uid in config.ADMIN_IDS or uid == config.SUPER_ADMIN_ID
    except (ValueError, TypeError):
        return False


def is_team_leader(user_id: Union[int, str], team_name: str | None = None) -> bool:
    """Check if user is a designated team leader."""
    try:
        uid = int(user_id)
        if team_name:
            leader_id = DEFAULT_TEAM_LEADERS.get(team_name)
            return uid == leader_id or is_admin(uid)
        return uid in DEFAULT_TEAM_LEADERS.values() or is_admin(uid)
    except (ValueError, TypeError):
        return False


def is_prayer_leader(user_id: Union[int, str]) -> bool:
    """Check if user has permission to manage prayer requests."""
    return is_team_leader(user_id, "Prayer") or is_admin(user_id)


def is_media_manager(user_id: Union[int, str]) -> bool:
    """Check if user has permission to manage programs and gallery."""
    return is_team_leader(user_id, "Media") or is_admin(user_id)


def is_leader(user_id: Union[int, str]) -> bool:
    """Check if user is any fellowship leader (Admin, Super Admin, or Team Leader)."""
    try:
        uid = int(user_id)
        if uid == config.SUPER_ADMIN_ID or uid in config.ADMIN_IDS:
            return True
        if uid in DEFAULT_TEAM_LEADERS.values():
            return True
        return False
    except (ValueError, TypeError):
        return False


def get_all_leader_ids() -> List[int]:
    """Return sorted, unique list of all Administrator and Team Leader IDs."""
    leaders = set()
    if config.SUPER_ADMIN_ID:
        try:
            leaders.add(int(config.SUPER_ADMIN_ID))
        except (ValueError, TypeError):
            pass
    for aid in config.ADMIN_IDS:
        try:
            leaders.add(int(aid))
        except (ValueError, TypeError):
            pass
    for lid in DEFAULT_TEAM_LEADERS.values():
        try:
            leaders.add(int(lid))
        except (ValueError, TypeError):
            pass
    return sorted(list(leaders))


def get_user_role_label(user_id: Union[int, str]) -> str:
    """Return human-readable role string for the user."""
    if is_super_admin(user_id):
        return "👑 Super Administrator"
    if is_admin(user_id):
        return "🛠️ Administrator"
    for team, leader_id in DEFAULT_TEAM_LEADERS.items():
        if int(user_id) == leader_id:
            return f"👥 {team} Team Leader"
    return "🌿 Fellowship Member"

