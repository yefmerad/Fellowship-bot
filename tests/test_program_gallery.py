import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.handlers.programs import send_event_media_page, show_programs_menu


class TestProgramGallery(unittest.TestCase):
    def test_text_menu_lists_programs_with_working_inline_callbacks(self):
        message = SimpleNamespace(reply_text=AsyncMock())
        update = SimpleNamespace(
            effective_user=SimpleNamespace(id=123),
            callback_query=None,
            message=message,
        )

        with patch("app.handlers.programs.UserRepository.is_qualified", return_value=True), \
             patch("app.handlers.programs.is_admin", return_value=False), \
             patch("app.handlers.programs.ProgramRepository.list_programs", return_value={"annual_conference": []}):
            asyncio.run(show_programs_menu(update, None))

        markup = message.reply_text.await_args.kwargs["reply_markup"]
        callbacks = [
            button.callback_data
            for row in markup.inline_keyboard
            for button in row
        ]
        self.assertIn("open_prog|annual_conference", callbacks)

    def test_qualified_member_receives_uploaded_photo(self):
        uploaded_url = "https://cdn.example.org/fellowship-photo.jpg"
        message = SimpleNamespace(
            reply_photo=AsyncMock(),
            reply_video=AsyncMock(),
            reply_text=AsyncMock(),
            edit_text=AsyncMock(),
        )
        query = SimpleNamespace(
            from_user=SimpleNamespace(id=456),
            message=message,
        )

        with patch("app.handlers.programs.UserRepository.is_qualified", return_value=True), \
             patch("app.handlers.programs.ProgramRepository.get_program", return_value=[
                 {"title": "Annual _Conference_", "media": [{"type": "photo", "url": uploaded_url}]}
             ]):
            asyncio.run(send_event_media_page(query, "annual_conference", 0, 0, None))

        self.assertEqual(message.reply_photo.await_args.kwargs["photo"], uploaded_url)
        self.assertNotIn("parse_mode", message.reply_photo.await_args.kwargs)

    def test_failed_image_delivery_is_reported(self):
        message = SimpleNamespace(
            reply_photo=AsyncMock(side_effect=RuntimeError("remote image unavailable")),
            reply_video=AsyncMock(),
            reply_text=AsyncMock(),
            edit_text=AsyncMock(),
        )
        query = SimpleNamespace(
            from_user=SimpleNamespace(id=456),
            message=message,
        )

        with patch("app.handlers.programs.UserRepository.is_qualified", return_value=True), \
             patch("app.handlers.programs.ProgramRepository.get_program", return_value=[
                 {"title": "Annual Conference", "media": [{"type": "photo", "url": "https://cdn.example.org/photo.jpg"}]}
             ]):
            asyncio.run(send_event_media_page(query, "annual_conference", 0, 0, None))

        self.assertIn("could not be loaded", message.reply_text.await_args.args[0])

    def test_unqualified_member_cannot_open_uploaded_media(self):
        message = SimpleNamespace(
            reply_photo=AsyncMock(),
            reply_video=AsyncMock(),
            reply_text=AsyncMock(),
            edit_text=AsyncMock(),
        )
        query = SimpleNamespace(
            from_user=SimpleNamespace(id=789),
            message=message,
        )

        with patch("app.handlers.programs.UserRepository.is_qualified", return_value=False), \
             patch("app.handlers.programs.is_admin", return_value=False), \
             patch("app.handlers.programs.ProgramRepository.get_program") as get_program:
            asyncio.run(send_event_media_page(query, "annual_conference", 0, 0, None))

        message.reply_photo.assert_not_awaited()
        get_program.assert_not_called()
        self.assertIn("approved fellowship members", message.reply_text.await_args.args[0])
