"""
Team Service for SIT CSF Fellowship Bot.
Manages fellowship ministry teams, member join requests, and team leader workflows.
"""

from typing import Any, Dict, List, Optional
from app.constants import FELLOWSHIP_TEAMS, DEFAULT_TEAM_LEADERS
from app.repositories.team_repository import TeamRepository


class TeamService:
    @staticmethod
    def list_teams() -> Dict[str, Dict[str, Any]]:
        """Return all available fellowship teams and descriptions."""
        return FELLOWSHIP_TEAMS

    @staticmethod
    def get_team_info(team_name: str) -> Optional[Dict[str, Any]]:
        """Return team details."""
        return FELLOWSHIP_TEAMS.get(team_name)

    @staticmethod
    def submit_join_request(
        user_id: str,
        team_name: str,
        name: str,
        phone: str,
        username: str,
        reason: str
    ) -> Optional[str]:
        """Submit application to join a team."""
        if team_name not in FELLOWSHIP_TEAMS:
            return None

        data = {
            "user_id": str(user_id),
            "team": team_name,
            "name": name.strip(),
            "phone": phone.strip(),
            "username": username or "Unknown",
            "text": reason.strip(),
            "status": "pending",
        }
        return TeamRepository.create_request(data)

    @staticmethod
    def get_team_leader_id(team_name: str) -> Optional[int]:
        """Get Telegram user ID of designated team leader."""
        clean = (team_name or "").strip()
        for k, v in DEFAULT_TEAM_LEADERS.items():
            if k.lower() in clean.lower():
                return v
        return DEFAULT_TEAM_LEADERS.get(clean)

    @staticmethod
    def list_requests_for_leader(team_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """List join requests for team leader or admin."""
        return TeamRepository.list_requests(team_name)

    @staticmethod
    def get_request(rid: str) -> Optional[Dict[str, Any]]:
        """Fetch join request by ID."""
        return TeamRepository.get_request(rid)

    @staticmethod
    def review_request(
        rid: str,
        action: str,  # "approved" or "rejected"
        reviewer_id: str,
        notes: str = ""
    ) -> bool:
        """Approve or reject application."""
        return TeamRepository.update_request_status(rid, action, reviewer_id, notes)

    @staticmethod
    def delete_request(rid: str) -> bool:
        """Delete request."""
        return TeamRepository.delete_request(rid)

    @staticmethod
    def get_user_applications(username: str, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch applications submitted by a user."""
        return TeamRepository.get_user_requests(username, user_id)

