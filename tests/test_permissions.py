"""
Unit tests for permissions and Role-Based Access Control.
"""

import unittest
from app.utils.permissions import (
    is_admin,
    is_super_admin,
    is_team_leader,
    is_leader,
    get_all_leader_ids,
    get_user_role_label,
)
from app.constants import DEFAULT_ADMIN_IDS, DEFAULT_SUPER_ADMIN_ID, DEFAULT_TEAM_LEADERS


class TestPermissions(unittest.TestCase):
    def test_default_super_admin(self):
        self.assertTrue(is_super_admin(DEFAULT_SUPER_ADMIN_ID))
        self.assertTrue(is_admin(DEFAULT_SUPER_ADMIN_ID))
        self.assertFalse(is_super_admin(9999999999))

    def test_default_admins(self):
        for aid in DEFAULT_ADMIN_IDS:
            self.assertTrue(is_admin(aid))
        self.assertFalse(is_admin(123456789))

    def test_team_leaders(self):
        worship_leader = DEFAULT_TEAM_LEADERS["Worship"]
        self.assertTrue(is_team_leader(worship_leader, "Worship"))
        self.assertFalse(is_team_leader(123456789, "Worship"))

    def test_all_leaders(self):
        all_leaders = get_all_leader_ids()
        self.assertGreaterEqual(len(all_leaders), 5)
        self.assertIn(DEFAULT_SUPER_ADMIN_ID, all_leaders)
        for lid in DEFAULT_TEAM_LEADERS.values():
            self.assertIn(lid, all_leaders)
            self.assertTrue(is_leader(lid))
        self.assertFalse(is_leader(9999999999))

    def test_role_labels(self):
        self.assertIn("Super Administrator", get_user_role_label(DEFAULT_SUPER_ADMIN_ID))
        self.assertIn("Fellowship Member", get_user_role_label(123456789))


if __name__ == "__main__":
    unittest.main()

