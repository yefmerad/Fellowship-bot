"""
Announcements handler for SIT CSF Fellowship Bot.
"""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.repositories.announcement_repository import AnnouncementRepository
from app.keyboards.user_keyboards import kb_back_btn
from app.utils.formatting import format_announcement_card


async def show_announcements(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Display active fellowship announcements."""
    anns = AnnouncementRepository.list_active_announcements()

    if not anns:
        text = (
            "📢 *SIT CSF Announcements*\n\n"
            "📭 There are no active announcements at this moment.\n"
            "Check back regularly for updates on services, conferences, and prayer meetings!"
        )
        markup = kb_back_btn("back_to_main")
    else:
        cards = [format_announcement_card(a) for a in anns[:5]]
        text = "📢 *SIT CSF Active Announcements:*\n\n" + "\n\n━━━━━━━━━━━━━━━━━━━━\n\n".join(cards)
        markup = kb_back_btn("back_to_main")

    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")

