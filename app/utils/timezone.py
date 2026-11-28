"""
Timezone and scheduling helper utilities for SIT CSF Fellowship Bot.
"""

from datetime import datetime, time
import pytz
from app.constants import DEFAULT_TIMEZONE


def get_timezone(tz_name: str | None = None) -> pytz.BaseTzInfo:
    """Return a pytz timezone instance, falling back to DEFAULT_TIMEZONE."""
    if not tz_name:
        tz_name = DEFAULT_TIMEZONE
    try:
        return pytz.timezone(tz_name)
    except pytz.UnknownTimeZoneError:
        return pytz.timezone(DEFAULT_TIMEZONE)


def now_in_tz(tz_name: str | None = None) -> datetime:
    """Return the current datetime localized to the given timezone."""
    tz = get_timezone(tz_name)
    return datetime.now(tz)


def now_str(tz_name: str | None = None, fmt: str = "%Y-%m-%d %H:%M") -> str:
    """Return formatted current time string."""
    return now_in_tz(tz_name).strftime(fmt)


def today_date_str(tz_name: str | None = None) -> str:
    """Return today's date formatted as YYYY-MM-DD."""
    return now_in_tz(tz_name).strftime("%Y-%m-%d")


def parse_time_str(time_str: str) -> tuple[int, int] | None:
    """Parse 'HH:MM' string (e.g. '07:00' or '7:30') into (hour, minute)."""
    try:
        parts = time_str.strip().split(":")
        if len(parts) != 2:
            return None
        h, m = int(parts[0]), int(parts[1])
        if 0 <= h < 24 and 0 <= m < 60:
            return h, m
    except Exception:
        pass
    return None


def is_delivery_window(user_time_str: str, tz_name: str | None = None, window_minutes: int = 15) -> bool:
    """
    Check if the current local time in the user's timezone is within the delivery window.
    Default window is 15 minutes to allow scheduler runs.
    """
    parsed = parse_time_str(user_time_str)
    if not parsed:
        parsed = (7, 0)
    target_h, target_m = parsed

    user_now = now_in_tz(tz_name)
    current_minutes = user_now.hour * 60 + user_now.minute
    target_minutes = target_h * 60 + target_m

    diff = current_minutes - target_minutes
    return 0 <= diff < window_minutes

