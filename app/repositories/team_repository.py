"""
Repository for Fellowship Team join requests.
Preserves existing team_col records while enhancing with status, review notes, and user notifications.
"""

from typing import Any, Dict, List, Optional
from app.database import col_team_requests
from app.utils.timezone import now_str


def _next_team_rid() -> str:
    """Generate next sequential integer string ID for team requests."""
    highest = 0
    for doc in col_team_requests().find({}, {"rid": 1}):
        try:
            val = int(doc.get("rid", 0))
            if val > highest:
                highest = val
        except (ValueError, TypeError):
            pass
    return str(highest + 1)


class TeamRepository:
    @staticmethod
    def create_request(data: Dict[str, Any]) -> str:
        """Create team join request."""
        rid = _next_team_rid()
        data["rid"] = rid
        data.setdefault("time", now_str())
        data.setdefault("status", "pending")
        data.setdefault("notes", "")
        col_team_requests().insert_one(data)
        return rid

    @staticmethod
    def get_request(rid: str) -> Optional[Dict[str, Any]]:
        """Fetch request by ID."""
        return col_team_requests().find_one({"rid": str(rid)}, {"_id": 0})

    @staticmethod
    def list_requests(team: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """List team join requests with optional team/status filter."""
        query = {}
        if team and team != "All":
            query["team"] = team
        if status and status != "All":
            query["status"] = status
        cursor = col_team_requests().find(query, {"_id": 0}).sort("time", -1)
        return list(cursor)

    @staticmethod
    def update_request_status(
        rid: str,
        status: str,
        reviewer_id: str,
        notes: str = ""
    ) -> bool:
        """Approve or reject team application."""
        updates = {
            "status": status,
            "reviewed_by": str(reviewer_id),
            "reviewed_at": now_str(),
        }
        if notes:
            updates["notes"] = notes
        res = col_team_requests().update_one({"rid": str(rid)}, {"$set": updates})
        return res.modified_count > 0

    @staticmethod
    def delete_request(rid: str) -> bool:
        """Delete request."""
        res = col_team_requests().delete_one({"rid": str(rid)})
        return res.deleted_count > 0

    @staticmethod
    def get_user_requests(username: str, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch team requests for a given user."""
        conditions = []
        if username and username != "Unknown":
            conditions.append({"username": username})
        if user_id:
            conditions.append({"user_id": str(user_id)})
        if not conditions:
            return []
        cursor = col_team_requests().find({"$or": conditions}, {"_id": 0}).sort("time", -1)
        return list(cursor)

    @staticmethod
    def count_pending(team: Optional[str] = None) -> int:
        """Count pending requests."""
        query = {"status": "pending"}
        if team:
            query["team"] = team
        return col_team_requests().count_documents(query)

