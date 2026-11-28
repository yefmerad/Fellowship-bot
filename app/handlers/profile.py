"""
User Profile and Personal Settings handler for SIT CSF Fellowship Bot.
Provides an interactive personal dashboard with delivery preferences and notification toggles.
"""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

from app.repositories.user_repository import UserRepository
from app.repositories.prayer_repository import PrayerRepository
from app.repositories.team_repository import TeamRepository
from app.repositories.state_repository import StateRepository
from app.services.ai_service import AIService
from app.keyboards.user_keyboards import kb_profile_settings, kb_language_selection, kb_main_menu, kb_back_btn
from app.utils.permissions import is_admin, get_user_role_label
from app.utils.validation import validate_time_format


async def show_profile_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Render the user personal dashboard."""
    uid = str(update.effective_user.id)
    user = UserRepository.get_user(uid) or {}
    settings = UserRepository.get_settings(uid)

    name = user.get("name", "Fellowship Member")
    username = user.get("username", "Unknown")
    phone = user.get("phone") or "Not set"
    joined = user.get("joined", "N/A")
    role_label = get_user_role_label(uid)

    dv_enabled = settings.get("daily_verse_enabled", True)
    dv_status = "🔔 Active" if dv_enabled else "🔕 Muted"
    delivery_time = settings.get("delivery_time", "07:00")
    timezone = settings.get("timezone", "Africa/Addis_Ababa")
    lang = settings.get("language", "English")

    prayers_count = len(PrayerRepository.get_user_prayers(uid))
    teams_count = len(TeamRepository.get_user_requests(username, uid))

    msg = [
        f"👤 *Personal Fellowship Dashboard*",
        f"_{role_label}_",
        "",
        f"🏷️ *Name:* {name}",
        f"📩 *Telegram:* @{username}",
        f"📞 *Phone:* {phone}",
        f"📅 *Member Since:* {joined}",
        "",
        f"⚙️ *Devotional & Delivery Preferences:*",
        f"• 🌅 Daily Word: {dv_status}",
        f"• ⏰ Delivery Time: `{delivery_time}` ({timezone.split('/')[-1]})",
        f"• 🌐 Interface Language: {lang}",
        "",
        f"📊 *Fellowship Activity:*",
        f"• 🙏 Submitted Prayer Requests: {prayers_count}",
        f"• 👥 Team Applications: {teams_count}",
        "",
        "👇 *Tap a button below to update your settings:*",
    ]

    markup = kb_profile_settings()
    if update.callback_query:
        await update.callback_query.message.edit_text("\n".join(msg), reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text("\n".join(msg), reply_markup=markup, parse_mode="Markdown")


async def handle_toggle_notifications(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Toggle daily verse subscription on or off."""
    uid = str(update.effective_user.id)
    settings = UserRepository.get_settings(uid)
    current = settings.get("daily_verse_enabled", True)
    new_status = not current

    UserRepository.save_settings(uid, {"daily_verse_enabled": new_status})
    status_label = "enabled 🔔" if new_status else "disabled 🔕"
    await update.callback_query.answer(f"Daily Word notifications {status_label}", show_alert=True)
    await show_profile_dashboard(update, context)


async def prompt_set_delivery_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Prompt user to choose or type delivery time."""
    uid = str(update.effective_user.id)
    StateRepository.set_stage(uid, "PROFILE_INPUT_TIME")

    buttons = [
        [InlineKeyboardButton("🌅 06:00 AM", callback_data="set_quick_time|06:00"),
         InlineKeyboardButton("🌅 06:30 AM", callback_data="set_quick_time|06:30")],
        [InlineKeyboardButton("☀️ 07:00 AM (Default)", callback_data="set_quick_time|07:00"),
         InlineKeyboardButton("☀️ 07:30 AM", callback_data="set_quick_time|07:30")],
        [InlineKeyboardButton("☕ 08:00 AM", callback_data="set_quick_time|08:00"),
         InlineKeyboardButton("🌙 09:00 PM", callback_data="set_quick_time|21:00")],
        [InlineKeyboardButton("🔙 Back to Profile", callback_data="menu_profile_hub")],
    ]
    text = (
        "⏰ *Select Your Daily Word Delivery Time*\n\n"
        "Choose a morning hour when you want to receive your daily scripture encouragement, "
        "or type a custom 24-hour time in the chat (e.g. `06:45`):"
    )
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")


async def handle_quick_time_selected(update: Update, context: ContextTypes.DEFAULT_TYPE, time_str: str):
    """Save selected time."""
    uid = str(update.effective_user.id)
    UserRepository.save_settings(uid, {"delivery_time": time_str})
    StateRepository.clear_state(uid)
    await update.callback_query.answer(f"Daily delivery time updated to {time_str}!", show_alert=True)
    await show_profile_dashboard(update, context)


async def handle_set_language(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    """Update preferred language."""
    uid = str(update.effective_user.id)
    UserRepository.save_user({"user_id": uid, "language": lang})
    UserRepository.save_settings(uid, {"language": lang})
    await update.callback_query.answer(f"Language set to {lang}!", show_alert=True)
    await show_profile_dashboard(update, context)


async def handle_clear_ai_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Clear user AI conversation history."""
    uid = str(update.effective_user.id)
    AIService.clear_history(uid)
    await update.callback_query.answer("AI conversation history cleared.", show_alert=True)

