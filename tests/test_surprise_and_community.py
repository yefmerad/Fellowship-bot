"""
Unit tests for SurpriseService and Community Features (Comments, Surprises).
"""

import unittest
from app.services.surprise_service import SurpriseService, CURATED_SURPRISES
from app.keyboards.user_keyboards import kb_support_options, kb_comment_mode, kb_timezone_selection


class TestSurpriseAndCommunity(unittest.TestCase):
    def test_curated_surprises_not_empty(self):
        self.assertGreaterEqual(len(CURATED_SURPRISES), 5)
        for s in CURATED_SURPRISES:
            self.assertIn("text", s)
            self.assertIn("reference", s)
            self.assertIn("reflection", s)

    def test_random_surprise(self):
        s = SurpriseService.get_random_surprise()
        self.assertIsInstance(s, dict)
        self.assertTrue(len(s.get("text", "")) > 0)

    def test_format_surprise_card(self):
        sample = {
            "text": "The Lord is my shepherd",
            "reference": "Psalm 23:1",
            "reflection": "Trust in His guidance."
        }
        card = SurpriseService.format_surprise_card(sample)
        self.assertIn("The Lord is my shepherd", card)
        self.assertIn("Psalm 23:1", card)
        self.assertIn("Trust in His guidance", card)

    def test_keyboards(self):
        support_kb = kb_support_options()
        self.assertIsNotNone(support_kb)
        
        comment_kb = kb_comment_mode()
        self.assertEqual(len(comment_kb.inline_keyboard), 3)

        tz_kb = kb_timezone_selection()
        self.assertGreaterEqual(len(tz_kb.inline_keyboard), 5)

    def test_contact_request_recipients(self):
        from app.utils.permissions import get_all_leader_ids
        recipients = get_all_leader_ids()
        self.assertGreaterEqual(len(recipients), 5)
        self.assertIn(1000000001, recipients)
        self.assertIn(1000000002, recipients)
        self.assertIn(1000000003, recipients)
        self.assertIn(1000000004, recipients)
        self.assertIn(1000000005, recipients)


if __name__ == "__main__":
    unittest.main()
