"""
Unit tests for Reading Plan structure and progress calculations.
"""

import unittest
from app.services.reading_plan_service import ReadingPlanService, READING_PLANS


class TestReadingPlans(unittest.TestCase):
    def test_reading_plans_definitions(self):
        plans = ReadingPlanService.list_available_plans()
        self.assertGreaterEqual(len(plans), 4)

        foundations = ReadingPlanService.get_plan("foundations_7d")
        self.assertIsNotNone(foundations)
        self.assertEqual(foundations["duration_days"], 7)
        self.assertEqual(len(foundations["days"]), 7)

    def test_gospels_plan_passages(self):
        gospels = ReadingPlanService.get_plan("gospels_14d")
        self.assertIsNotNone(gospels)
        self.assertEqual(gospels["duration_days"], 14)
        for day in gospels["days"]:
            self.assertIn("passage", day)
            self.assertIn("focus", day)


if __name__ == "__main__":
    unittest.main()

