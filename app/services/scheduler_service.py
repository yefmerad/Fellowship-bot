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
        now = datetime.now()

        for ann in active_announcements:
            aid = ann.get("aid")
            start_str = ann.get("start")
            last_sent_str = ann.get("last_sent")

            if not start_str:
                continue

            try:
                start_dt = datetime.strptime(start_str, "%Y-%m-%d %H:%M")
            except Exception:
                continue

            # Check if announcement start time has arrived and hasn't been broadcast this minute
            if now >= start_dt:
                should_broadcast = False
                if not last_sent_str:
                    should_broadcast = True
                else:
                    try:
                        last_sent_dt = datetime.strptime(last_sent_str, "%Y-%m-%d %H:%M")
                        # Repeat logic if applicable
                        repeat = ann.get("repeat", "none")
                        if repeat == "daily" and (now - last_sent_dt).total_seconds() >= 86400:
                            should_broadcast = True
                        elif repeat == "weekly" and (now - last_sent_dt).total_seconds() >= 604800:
                            should_broadcast = True
                    except Exception:
                        pass

                if should_broadcast:
                    await self.broadcast_announcement(ann)

    async def broadcast_announcement(self, ann: Dict[str, Any]):
        """Broadcast announcement to all users in controlled batches."""
        aid = ann.get("aid")
        card = format_announcement_card(ann)
        users = UserRepository.get_subscribed_users()
        sent_count = 0

        for s in users:
            uid = s.get("user_id")
            if not uid:
                continue
            try:
                await self._bot.send_message(chat_id=int(uid), text=card, parse_mode="Markdown")
                sent_count += 1
                await asyncio.sleep(0.04)  # Rate limiting pause
            except Exception:
                pass

        # Update last_sent timestamp
        ann["last_sent"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        AnnouncementRepository.create_announcement(ann)
        log.info(f"📢 Broadcasted announcement #{aid} to {sent_count} members.")

