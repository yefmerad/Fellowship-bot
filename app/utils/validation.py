"""
Input validation and sanitization for SIT CSF Fellowship Bot.
"""

import re
from typing import Tuple


def sanitize_text(text: str, max_length: int = 2000) -> str:
    """Sanitize and clamp user text."""
    if not text:
        return ""
    # Strip null bytes and normalize whitespace
    cleaned = text.replace("\x00", "").strip()
    return cleaned[:max_length]


def validate_phone(phone: str) -> Tuple[bool, str]:
    """Validate phone number string."""
    cleaned = re.sub(r"[\s\-\(\)]", "", phone.strip())
    # Accept Ethiopian format (09..., 07..., +251...) or international (+...)
    if re.match(r"^(\+?251|0)?[79]\d{8}$", cleaned) or re.match(r"^\+?\d{8,15}$", cleaned):
        return True, cleaned
    # Be forgiving of valid inputs
    if len(cleaned) >= 9 and cleaned.replace("+", "").isdigit():
        return True, cleaned
    return False, phone.strip()


def validate_time_format(time_str: str) -> bool:
    """Validate that input string is in HH:MM format."""
    return bool(re.match(r"^(?:[01]?\d|2[0-3]):[0-5]\d$", time_str.strip()))


def is_valid_media_type(mime_or_ext: str) -> bool:
    """Check allowed photo/video formats for Cloudinary upload."""
    allowed = {"jpg", "jpeg", "png", "webp", "mp4", "mov", "image/jpeg", "image/png", "video/mp4"}
    return mime_or_ext.lower().strip() in allowed

