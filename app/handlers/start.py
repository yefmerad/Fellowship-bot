"""
Start command handler for SIT CSF Fellowship Bot.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from app.repositories.user_repository import UserRepository
from app.repositories.state_repository import StateRepository
from app.utils.permissions import is_admin
from app.utils.formatting import format_welcome_message
from app.keyboards.user_keyboards import kb_main_menu

log = logging.getLogger(__name__)


async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    if not update.effective_user or not update.message:
        return

    uid = str(update.effective_user.id)
    full_name = update.effective_user.full_name or "Friend"
    username = update.effective_user.username or "Unknown"

    # Ensure user record exists in MongoDB
    user = UserRepository.ensure_user(uid, full_name, username)
    user_lang = user.get("language", "English")

    # Reset state to MAIN
    StateRepository.clear_state(uid)

    admin_flag = is_admin(uid)
    qual_flag = UserRepository.is_qualified(uid)

    welcome_text = format_welcome_message(update.effective_user.first_name or full_name)
    reply_markup = kb_main_menu(is_admin=admin_flag, is_qual=qual_flag, language=user_lang)

    await update.message.reply_text(
        welcome_text,
        reply_markup=reply_markup,
        parse_mode="Markdown",
    )
    log.info(f"User {uid} (@{username}) initiated /start")

