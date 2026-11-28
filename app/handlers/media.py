"""
Media upload handler for SIT CSF Fellowship Bot.
Processes photos and videos uploaded by administrators and stores them in Cloudinary.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from app.services.media_service import MediaService
from app.repositories.state_repository import StateRepository
from app.utils.permissions import is_admin, is_media_manager

log = logging.getLogger(__name__)


async def handle_admin_media_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo or video uploads by authorized administrators."""
    if not update.effective_user or not update.message:
        return

    uid = str(update.effective_user.id)
    if not is_media_manager(uid) and not is_admin(uid):
        return

    state = StateRepository.get_state(uid)
    if state.get("stage") != "GALLERY_UPLOAD_MEDIA":
        return

    program = state.get("program")
    event_title = state.get("event_title")
    if not program or not event_title:
        await update.message.reply_text("❌ Upload session expired. Please start the upload again from the Admin Panel.")
        StateRepository.clear_state(uid)
        return

    # Identify media type and Telegram file
    if update.message.photo:
        tg_file = await context.bot.get_file(update.message.photo[-1].file_id)
        file_type = "photo"
    elif update.message.video:
        tg_file = await context.bot.get_file(update.message.video.file_id)
        file_type = "video"
    else:
        await update.message.reply_text("❌ Unsupported file format. Please send a photo or video.")
        return

    status_msg = await update.message.reply_text("⏳ Uploading to Cloudinary media storage…")

    media_obj = await MediaService.upload_telegram_file(tg_file, file_type, uid)
    if not media_obj:
        await status_msg.edit_text("❌ Upload to Cloudinary failed. Please check credentials or try again.")
        return

    # Add media to program repository
    MediaService.add_media_to_program(program, event_title, media_obj)

    prog_title = program.replace("_", " ").title()
    await status_msg.edit_text(
        f"✅ *Media Uploaded Successfully!*\n\n"
        f"Program: *{prog_title}*\n"
        f"Event: *{event_title}*\n\n"
        f"Send another photo/video, or tap 🔙 Back when finished.",
        parse_mode="Markdown",
    )

