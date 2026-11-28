"""
Repository for recording sensitive administrator actions and audit logs.
"""

from typing import Any, Dict, List
from app.database import col_admin_audit_logs
from app.utils.timezone import now_str


class AuditRepository:
    @staticmethod
    def log_action(
        admin_id: str,
        action: str,
        target: str = "",
        details: str = ""
    ) -> None:
        """Record an administrative action to MongoDB."""
        col_admin_audit_logs().insert_one({
            "admin_id": str(admin_id),
            "action": action,
            "target": target,
            "details": details,
            "timestamp": now_str(),
        })

    @staticmethod
    def list_recent_logs(limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch recent audit logs."""
        cursor = col_admin_audit_logs().find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
        return list(cursor)

