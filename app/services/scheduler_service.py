"""
Persistent, timezone-aware background scheduler for SIT CSF Fellowship Bot.
Reliably delivers daily Bible verses and scheduled announcements.

Adheres strictly to delivery requirements:
- Database-backed tracking per user.
- Absolute prevention of duplicate messages (unique constraint + check).
- Zero infinite sleeps per user; runs periodic evaluation ticks.
- Handles Telegram rate limits, blocked bots, and server restart recovery.
- Resilient: failure for one user never stops delivery to others.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from telegram import Bot
from telegram.error import Forbidden, RetryAfter, TelegramError

from app.config import config
from app.constants import DEFAULT_TIMEZONE, DEFAULT_DELIVERY_TIME
from app.repositories.user_repository import UserRepository
from app.repositories.daily_verse_repository import DailyVerseRepository
from app.repositories.announcement_repository import AnnouncementRepository
from app.services.daily_verse_service import DailyVerseService
from app.utils.timezone import now_in_tz, today_date_str, parse_time_str
from app.utils.formatting import format_announcement_card

log = logging.getLogger(__name__)


def _parse_announcement_datetime(value: Any) -> Optional[datetime]:
    """Parse current and legacy announcement timestamp formats."""
    if not isinstance(value, str):
        return None

    for date_format in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue
    return None


def _announcement_is_due(ann: Dict[str, Any], now: datetime) -> bool:
    """Return whether an announcement is due at the supplied local time."""
    start = _parse_announcement_datetime(ann.get("start", ""))
    if start is None or now < start:
        return False

    last_sent_value = ann.get("last_sent")
    if not last_sent_value:
        return True

    last_sent = _parse_announcement_datetime(last_sent_value)
    if last_sent is None:
        log.error("Announcement %s has an invalid last_sent value: %r", ann.get("aid"), last_sent_value)
        return False

    repeat = ann.get("repeat", "none")
    if repeat == "daily":
        repeat_days = 1
    elif repeat == "weekly":
        repeat_days = 7
    elif repeat == "custom":
        repeat_days = ann.get("repeat_days")
    else:
        return False

    if not isinstance(repeat_days, int) or isinstance(repeat_days, bool) or repeat_days < 1:
        log.error("Announcement %s has an invalid repeat interval: %r", ann.get("aid"), repeat_days)
        return False

    repeat_time = ann.get("repeat_time")
    if repeat_time:
        parsed_time = parse_time_str(repeat_time)
        if parsed_time is None:
            log.error("Announcement %s has an invalid repeat time: %r", ann.get("aid"), repeat_time)
            return False
        next_date = last_sent.date() + timedelta(days=repeat_days)
        next_due = datetime.combine(next_date, datetime.min.time()).replace(
            hour=parsed_time[0],
            minute=parsed_time[1],
        )
        return now >= next_due

    return now - last_sent >= timedelta(days=repeat_days)


def _announcement_group_key(ann: Dict[str, Any]) -> tuple:
    """Identify copies created by the old scheduler without merging separate schedules."""
    created_at = ann.get("created_at")
    if not created_at:
        return ("aid", str(ann.get("aid")))
    return (
        "legacy-copy",
        created_at,
        ann.get("start"),
        ann.get("text"),
        ann.get("category"),
        ann.get("repeat", "none"),
        ann.get("repeat_days"),
        ann.get("repeat_time"),
    )


class SchedulerService:
    _instance: Optional["SchedulerService"] = None
    _running: bool = False
    _bot: Optional[Bot] = None
    _task: Optional[asyncio.Task] = None

    def __init__(self, bot: Bot):
        self._bot = bot
        SchedulerService._instance = self

    @classmethod
    def get_instance(cls) -> Optional["SchedulerService"]:
        return cls._instance

    def start(self):
        """Start the background scheduler loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._scheduler_loop())
        log.info("⏰ Timezone-aware persistent scheduler started.")

    def stop(self):
        """Stop the background scheduler loop."""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
        log.info("⏰ Scheduler stopped.")

    async def _scheduler_loop(self):
        """Main periodic evaluation loop running every 60 seconds."""
        # Initial brief wait to allow PTB app to fully initialize
        await asyncio.sleep(5)
        while self._running:
            try:
                await self.tick_daily_verses()
                await self.tick_announcements()
            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Error in scheduler tick: {e}", exc_info=True)

            # Wait 60 seconds before next evaluation
            try:
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                break

    # ═══════════════════════════════════════════════════════════
    #  DAILY BIBLE VERSE DISPATCHER
    # ═══════════════════════════════════════════════════════════

    async def tick_daily_verses(self):
        """Evaluate and send daily Bible verses according to each user's timezone & time."""
        if not self._bot:
            return

        # Fetch all users subscribed to daily verses
        subscribed_users = UserRepository.get_subscribed_users()
        if not subscribed_users:
            return

        for settings in subscribed_users:
            uid = settings.get("user_id")
            if not uid:
                continue

            tz_name = settings.get("timezone", DEFAULT_TIMEZONE)
            target_time_str = settings.get("delivery_time", DEFAULT_DELIVERY_TIME)

            parsed = parse_time_str(target_time_str) or (7, 0)
            target_hour, target_minute = parsed

            # Check user's current local time
            user_now = now_in_tz(tz_name)
            user_date = today_date_str(tz_name)

            # Check if current local time matches target delivery hour and minute
            if user_now.hour == target_hour and user_now.minute == target_minute:
                # Check if already delivered today
                if not DailyVerseRepository.has_delivered_today(uid, user_date):
                    await self.deliver_daily_verse_to_user(uid, user_date)
                    # Brief pause between users to respect Telegram rate limits
                    await asyncio.sleep(0.05)

    async def deliver_daily_verse_to_user(self, user_id: str, date_str: str) -> bool:
        """
        Deliver today's verse to an individual user safely.
        Tracks success, failure, or bot block.
        """
        # Ensure verse is ready for this date
        verse_data = DailyVerseService.get_or_create_daily_verse(date_str)
        if not verse_data.get("is_approved", True):
            log.info(f"Daily verse for {date_str} awaiting approval. Delivery paused.")
            return False

        message_text = DailyVerseService.format_daily_message(verse_data)

        try:
            await self._bot.send_message(
                chat_id=int(user_id),
                text=message_text,
                parse_mode="Markdown",
            )
            DailyVerseRepository.record_delivery(user_id, date_str, "success")
            log.info(f"✅ Delivered Daily Word to user {user_id} for {date_str}")
            return True

        except Forbidden:
            log.warning(f"User {user_id} has blocked the bot or deleted chat.")
            DailyVerseRepository.record_delivery(user_id, date_str, "blocked", error="User blocked bot")
            # Optionally mark user inactive in settings
            UserRepository.save_settings(user_id, {"daily_verse_enabled": False})
            return False

        except RetryAfter as e:
            log.warning(f"Rate limited by Telegram. Need to sleep {e.retry_after}s")
            await asyncio.sleep(e.retry_after)
            # Safe retry once
            try:
                await self._bot.send_message(chat_id=int(user_id), text=message_text, parse_mode="Markdown")
                DailyVerseRepository.record_delivery(user_id, date_str, "success")
                return True
            except Exception as e2:
                DailyVerseRepository.record_delivery(user_id, date_str, "failed", error=str(e2))
                return False

        except TelegramError as te:
            log.error(f"Telegram error delivering to {user_id}: {te}")
            DailyVerseRepository.record_delivery(user_id, date_str, "failed", error=str(te))
            return False

        except Exception as ex:
            log.error(f"Unexpected error delivering to {user_id}: {ex}")
            DailyVerseRepository.record_delivery(user_id, date_str, "failed", error=str(ex))
            return False

    # ═══════════════════════════════════════════════════════════
    #  SCHEDULED ANNOUNCEMENTS DISPATCHER
    # ═══════════════════════════════════════════════════════════

    async def tick_announcements(self):
        """Evaluate scheduled announcements that should be broadcast now."""
        if not self._bot:
            return

        active_announcements = AnnouncementRepository.list_active_announcements()
        now = now_in_tz(DEFAULT_TIMEZONE).replace(tzinfo=None)

        announcement_groups: Dict[tuple, List[Dict[str, Any]]] = {}
        for ann in active_announcements:
            announcement_groups.setdefault(_announcement_group_key(ann), []).append(ann)

        for duplicates in announcement_groups.values():
            if any(_announcement_is_due(ann, now) for ann in duplicates):
                duplicate_aids = [str(ann["aid"]) for ann in duplicates if ann.get("aid") is not None]
                await self.broadcast_announcement(duplicates[0], duplicate_aids)

    async def broadcast_announcement(self, ann: Dict[str, Any], duplicate_aids: Optional[List[str]] = None):
        """Broadcast announcement to all users in controlled batches."""
        aid = ann.get("aid")
        if aid is None:
            log.error("Cannot broadcast an announcement without an ID")
            return
        aid = str(aid)
        bot = self._bot
        if bot is None:
            return

        card = format_announcement_card(ann)
        users = UserRepository.get_announcement_subscribers()
        sent_count = 0

        sent_at = now_in_tz(DEFAULT_TIMEZONE).strftime("%Y-%m-%d %H:%M:%S")
        for duplicate_aid in duplicate_aids or [aid]:
            updates = {"last_sent": sent_at}
            if duplicate_aid != aid:
                updates["active"] = False
            if not AnnouncementRepository.update_announcement(duplicate_aid, updates):
                log.error(
                    "Could not claim announcement #%s before broadcast; delivery skipped",
                    duplicate_aid,
                )
                return

        for s in users:
            uid = s.get("user_id")
            if not uid:
                continue
            try:
                await bot.send_message(chat_id=int(uid), text=card, parse_mode="Markdown")
                sent_count += 1
                await asyncio.sleep(0.04)  # Rate limiting pause
            except Exception as exc:
                log.warning("Failed to send announcement #%s to user %s: %s", aid, uid, exc)

        log.info(f"📢 Broadcasted announcement #{aid} to {sent_count} members.")

