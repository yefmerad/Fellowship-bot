"""
Unit tests for daily verse message formatting and devotional cards.
"""

import unittest
from app.utils.formatting import format_daily_verse_card


class TestDailyVerseFormatting(unittest.TestCase):
    def test_daily_verse_card_structure(self):
        card = format_daily_verse_card(
            reference="John 3:16",
            verse_text="For God so loved the world, that he gave his one and only Son...",
            translation="WEB",
            theme="God's Love & Grace",
            title="Today's Word",
            reflection="God's love is unconditional and life-giving.",
            question="How does knowing God's love shape your actions today?",
            prayer="Lord, thank You for Your immense love. Amen.",
        )

        self.assertIn("🌅 *GOOD MORNING, FELLOWSHIP FAMILY!*", card)
        self.assertIn("📖 *John 3:16* `(WEB)`", card)
        self.assertIn("🌿 *TODAY'S REFLECTION*", card)
        self.assertIn("💭 *THINK ABOUT IT*", card)
        self.assertIn("🙏 *SHORT PRAYER*", card)
        self.assertIn("May God's Word guide your day. ❤️", card)


if __name__ == "__main__":
    unittest.main()

