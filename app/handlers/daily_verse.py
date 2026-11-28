"""
Daily Bible Verse handler for SIT CSF Fellowship Bot.
"""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.services.daily_verse_service import DailyVerseService
from app.repositories.daily_verse_repository import DailyVerseRepository
from app.repositories.bible_repository import BibleRepository
from app.repositories.user_repository import UserRepository
from app.repositories.state_repository import StateRepository
from app.utils.permissions import is_admin
from app.utils.timezone import today_date_str
from app.keyboards.user_keyboards import kb_main_menu


async def show_daily_verse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show today's authentic daily verse."""
    uid = str(update.effective_user.id)
    settings = UserRepository.get_settings(uid)
    tz_name = settings.get("timezone")

    today_str = today_date_str(tz_name)
    verse_data = DailyVerseService.get_or_create_daily_verse(today_str)
    card_text = DailyVerseService.format_daily_message(verse_data)

    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🕊️ Browse by Mood / Need", callback_data="user_browse_moods")],
        [InlineKeyboardButton("📜 Past Daily Words Archive", callback_data="sp_past_words|0")],
        [InlineKeyboardButton("⚙️ Delivery Settings", callback_data="prof_set_time")],
    ])

    if update.callback_query:
        await update.callback_query.message.edit_text(card_text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(card_text, reply_markup=markup, parse_mode="Markdown")


async def show_mood_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Allow user to pick a mood for personalized scripture encouragement."""
    moods = BibleRepository.list_all_moods()
    rows = []
    for i in range(0, len(moods), 2):
        pair = moods[i:i+2]
        rows.append([
            InlineKeyboardButton(f"📖 {m}", callback_data=f"user_pick_mood|{m}") for m in pair
        ])
    rows.append([InlineKeyboardButton("🔙 Back to Daily Word", callback_data="sp_today_word")])
    markup = InlineKeyboardMarkup(rows)

    text = "🌿 *How is your heart feeling today?*\nChoose a mood to receive scripture tailored to your need:"
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")


async def handle_mood_choice(update: Update, context: ContextTypes.DEFAULT_TYPE, mood: str):
    """Deliver a verse for the chosen mood."""
    verses = BibleRepository.get_verses_for_mood(mood)
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Another Verse in " + mood, callback_data=f"user_pick_mood|{mood}")],
        [InlineKeyboardButton("🔙 Back to Moods", callback_data="user_browse_moods")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="back_to_main")],
    ])

    if not verses:
        text = f"📭 *{mood}*\nNo verses currently categorized under this mood. May God bless and strengthen you today!"
    else:
        import random
        v = random.choice(verses)
        text = (
            f"🌅 *Word for when you are feeling {mood}*\n\n"
            f"📖 *{v['verse']}*\n"
            f"_{v['text']}_\n\n"
            f"✨ *Hold firmly to God's promises. He is faithful.*"
        )

    await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")

