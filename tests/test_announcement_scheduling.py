"""Tests for scheduled announcement recurrence and persistence."""

import asyncio
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

from app.repositories.announcement_repository import AnnouncementRepository
from app.services.scheduler_service import SchedulerService, _announcement_group_key, _announcement_is_due
from app.utils.formatting import format_announcement_card


class TestAnnouncementScheduling(unittest.TestCase):
    def test_one_time_announcement_is_due_only_before_first_send(self):
        now = datetime(2026, 12, 5, 18, 30)
        announcement = {"start": "2026-12-05 18:00", "repeat": "none"}

        self.assertTrue(_announcement_is_due(announcement, now))
        announcement["last_sent"] = "2026-12-05 18:00"
        self.assertFalse(_announcement_is_due(announcement, now))

    def test_weekly_announcement_waits_a_full_week(self):
        announcement = {
            "start": "2026-11-28 18:00",
            "last_sent": "2026-11-28 18:00",
            "repeat": "weekly",
        }

        self.assertFalse(_announcement_is_due(announcement, datetime(2026, 12, 5, 17, 59)))
        self.assertTrue(_announcement_is_due(announcement, datetime(2026, 12, 5, 18, 0)))

    def test_custom_announcement_uses_configured_day_interval(self):
        announcement = {
            "start": "2026-11-21 18:00",
            "last_sent": "2026-11-21 18:00:00",
            "repeat": "custom",
            "repeat_days": 14,
            "repeat_time": "18:00",
        }

        self.assertFalse(_announcement_is_due(announcement, datetime(2026, 12, 5, 17, 59)))
        self.assertTrue(_announcement_is_due(announcement, datetime(2026, 12, 5, 18, 0)))

    def test_recurring_announcement_waits_for_configured_time(self):
        announcement = {
            "start": "2026-11-28 18:00",
            "last_sent": "2026-11-28 18:45",
            "repeat": "weekly",
            "repeat_time": "18:30",
        }

        self.assertFalse(_announcement_is_due(announcement, datetime(2026, 12, 5, 18, 29)))
        self.assertTrue(_announcement_is_due(announcement, datetime(2026, 12, 5, 18, 30)))

    def test_old_scheduler_copies_share_a_schedule_group(self):
        original = {
            "aid": "1",
            "created_at": "2026-11-01 10:00",
            "start": "2026-11-05 18:00",
            "text": "Gathering",
            "category": "Scheduled",
            "repeat": "weekly",
        }
        old_copy = dict(original, aid="2", last_sent="2026-11-05 18:00")

        self.assertEqual(_announcement_group_key(original), _announcement_group_key(old_copy))

    def test_scheduler_broadcasts_old_copies_as_one_schedule(self):
        original = {
            "aid": "1",
            "created_at": "2026-11-01 10:00",
            "start": "2026-11-05 18:00",
            "last_sent": "2026-11-28 18:00",
            "text": "Gathering",
            "category": "Scheduled",
            "repeat": "weekly",
        }
        old_copy = dict(original, aid="2")
        scheduler = SchedulerService(Mock())
        scheduler.broadcast_announcement = AsyncMock()

        with (
            patch("app.services.scheduler_service.AnnouncementRepository.list_active_announcements", return_value=[original, old_copy]),
            patch("app.services.scheduler_service.now_in_tz", return_value=datetime(2026, 12, 5, 18, 0)),
        ):
            asyncio.run(scheduler.tick_announcements())

        scheduler.broadcast_announcement.assert_awaited_once_with(original, ["1", "2"])

    def test_invalid_last_sent_does_not_trigger_repeated_broadcasts(self):
        announcement = {
            "start": "2026-12-01 18:00",
            "last_sent": "not-a-date",
            "repeat": "daily",
        }

        self.assertFalse(_announcement_is_due(announcement, datetime(2026, 12, 5, 18, 0)))

    def test_announcement_card_shows_repeat_frequency(self):
        card = format_announcement_card({
            "text": "Weekly gathering",
            "start": "2026-12-05 18:00",
            "repeat": "custom",
            "repeat_days": 14,
            "repeat_time": "18:00",
        })

        self.assertIn("Repeats:* every 14 days at 18:00", card)

    def test_update_announcement_updates_existing_record(self):
        collection = Mock()
        collection.update_many.return_value.matched_count = 1

        with patch("app.repositories.announcement_repository.col_announcements", return_value=collection):
            self.assertTrue(AnnouncementRepository.update_announcement("42", {"last_sent": "2026-12-05 18:00:00"}))

        collection.update_many.assert_called_once_with(
            {"aid": {"$in": ["42", 42]}},
            {"$set": {"last_sent": "2026-12-05 18:00:00"}},
        )

    def test_broadcast_is_skipped_when_delivery_claim_cannot_be_saved(self):
        bot = Mock()
        bot.send_message = AsyncMock()
        scheduler = SchedulerService(bot)

        with (
            patch("app.services.scheduler_service.UserRepository.get_announcement_subscribers", return_value=[{"user_id": "123"}]),
            patch("app.services.scheduler_service.AnnouncementRepository.update_announcement", return_value=False),
        ):
            asyncio.run(scheduler.broadcast_announcement(
                {"aid": "42", "text": "Test", "start": "2026-12-05 18:00"}
            ))

        bot.send_message.assert_not_awaited()

    def test_broadcast_marks_existing_announcement_as_sent(self):
        bot = Mock()
        bot.send_message = AsyncMock()
        scheduler = SchedulerService(bot)

        with (
            patch("app.services.scheduler_service.UserRepository.get_announcement_subscribers", return_value=[{"user_id": "123"}]),
            patch("app.services.scheduler_service.AnnouncementRepository.update_announcement", return_value=True) as update,
            patch("app.services.scheduler_service.AnnouncementRepository.create_announcement") as create,
            patch("app.services.scheduler_service.now_in_tz", return_value=datetime(2026, 12, 5, 18, 0)),
        ):
            asyncio.run(scheduler.broadcast_announcement(
                {"aid": "42", "text": "Test", "start": "2026-12-05 18:00"},
                ["42", "43"],
            ))

        self.assertEqual(update.call_count, 2)
        self.assertEqual(update.call_args_list[0].args[0], "42")
        self.assertEqual(update.call_args_list[0].args[1]["last_sent"][:10], "2026-12-05")
        self.assertEqual(update.call_args_list[1].args[0], "43")
        self.assertFalse(update.call_args_list[1].args[1]["active"])
        create.assert_not_called()
        bot.send_message.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
