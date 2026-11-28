"""
Unit tests for input validation and sanitization.
"""

import unittest
from app.utils.validation import sanitize_text, validate_phone, validate_time_format, is_valid_media_type


class TestValidation(unittest.TestCase):
    def test_sanitize_text(self):
        dirty = "Hello\x00 World!   "
        self.assertEqual(sanitize_text(dirty), "Hello World!")
        long_text = "A" * 3000
        self.assertEqual(len(sanitize_text(long_text, max_length=500)), 500)

    def test_validate_phone(self):
        valid, formatted = validate_phone("0929222199")
        self.assertTrue(valid)
        self.assertEqual(formatted, "0929222199")

        valid2, formatted2 = validate_phone("+251929222199")
        self.assertTrue(valid2)

        valid3, _ = validate_phone("123")
        self.assertFalse(valid3)

    def test_validate_time_format(self):
        self.assertTrue(validate_time_format("07:00"))
        self.assertTrue(validate_time_format("23:45"))
        self.assertFalse(validate_time_format("7:0"))
        self.assertFalse(validate_time_format("25:00"))

    def test_valid_media_type(self):
        self.assertTrue(is_valid_media_type("jpg"))
        self.assertTrue(is_valid_media_type("mp4"))
        self.assertTrue(is_valid_media_type("image/jpeg"))
        self.assertFalse(is_valid_media_type("exe"))
        self.assertFalse(is_valid_media_type("sh"))


if __name__ == "__main__":
    unittest.main()

