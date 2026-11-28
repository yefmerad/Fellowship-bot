"""
Unit tests for timezone and scheduling utilities.
"""

import unittest
from app.utils.timezone import parse_time_str, get_timezone, now_in_tz, today_date_str


class TestTimezone(unittest.TestCase):
    def test_parse_valid_time(self):
        self.assertEqual(parse_time_str("07:00"), (7, 0))
        self.assertEqual(parse_time_str("7:30"), (7, 30))
        self.assertEqual(parse_time_str("23:59"), (23, 59))
        self.assertEqual(parse_time_str("00:00"), (0, 0))

    def test_parse_invalid_time(self):
        self.assertIsNone(parse_time_str("25:00"))
        self.assertIsNone(parse_time_str("12:60"))
        self.assertIsNone(parse_time_str("abc"))
        self.assertIsNone(parse_time_str(""))

    def test_get_timezone(self):
        tz = get_timezone("Africa/Addis_Ababa")
        self.assertEqual(tz.zone, "Africa/Addis_Ababa")
        fallback_tz = get_timezone("Invalid/Zone")
        self.assertEqual(fallback_tz.zone, "Africa/Addis_Ababa")

    def test_now_and_today(self):
        date_str = today_date_str("Africa/Addis_Ababa")
        self.assertEqual(len(date_str), 10)
        self.assertEqual(date_str.count("-"), 2)


if __name__ == "__main__":
    unittest.main()

