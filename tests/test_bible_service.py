"""
Unit tests for BibleService and scripture verification.
"""

import unittest
import asyncio
from app.services.bible_service import BibleService


class TestBibleService(unittest.TestCase):
    def test_local_database_has_foundation_verses(self):
        verses = BibleService.get_database()
        self.assertGreater(len(verses), 20)

    def test_find_local_verse(self):
        john_3_16 = BibleService.find_local_verse("John 3:16")
        self.assertIsNotNone(john_3_16)
        self.assertEqual(john_3_16["reference"], "John 3:16")
        self.assertIn("For God so loved the world", john_3_16["text"])

        romans_8_28 = BibleService.find_local_verse("Romans 8:28")
        self.assertIsNotNone(romans_8_28)
        self.assertIn("work together for good", romans_8_28["text"])

    def test_verify_verse_local(self):
        result = asyncio.run(BibleService.verify_verse("John 3:16"))
        self.assertIsNotNone(result)
        self.assertEqual(result["reference"], "John 3:16")
        self.assertEqual(result["translation"], "WEB")

    def test_get_verses_by_theme(self):
        peace_verses = BibleService.get_verses_by_theme("Prayer")
        self.assertGreater(len(peace_verses), 0)


if __name__ == "__main__":
    unittest.main()

