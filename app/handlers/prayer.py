"""
Prayer Request handler for SIT CSF Fellowship Bot.
Guides users through submitting prayer requests with category and privacy selection.
"""

from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.services.prayer_service import PrayerService
from app.repositories.user_repository import UserRepository
from app.repositories.state_repository import StateRepository
from app.keyboards.user_keyboards import kb_prayer_categories, kb_prayer_privacy, kb_main_menu
from app.utils.permissions import is_admin
from app.utils.formatting import format_prayer_card
from app.constants import DEFAULT_TEAM_LEADERS


async def start_prayer_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start prayer submission by selecting category."""
    uid = str(update.effective_user.id)
    StateRepository.set_stage(uid, "PRAYER_SELECT_CATEGORY")

    text = (
        "🙏 *SIT CSF Prayer Center*\n\n"
        "_'The prayer of a righteous person is powerful and effective.' — James 5:16_\n\n"
        "Our Intercessory Prayer Team considers it a sacred honor to stand with you in faith. "
        "Please select a category for your prayer request:"
    )
    markup = kb_prayer_categories()

    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")


async def handle_prayer_category_selected(update: Update, context: ContextTypes.DEFAULT_TYPE, category: str):
    """User chose category; now ask privacy setting."""
    uid = str(update.effective_user.id)
    StateRepository.set_stage(uid, "PRAYER_SELECT_PRIVACY", {"category": category})

    text = (
        f"🏷️ *Category selected:* {category}\n\n"
        "🔒 *Choose your privacy preference:*\n"
        "• *Share with Prayer Team:* Our dedicated intercessors will pray over this.\n"
        "• *Confidential:* Only primary fellowship pastoral leaders will see this."
    )
    await update.callback_query.message.edit_text(text, reply_markup=kb_prayer_privacy(), parse_mode="Markdown")


async def handle_prayer_privacy_selected(update: Update, context: ContextTypes.DEFAULT_TYPE, privacy: str):
    """User chose privacy; now prompt for Name or confirm existing name."""
    uid = str(update.effective_user.id)
    state = StateRepository.get_state(uid)
    is_private = (privacy == "private")

    user = UserRepository.get_user(uid) or {}
    existing_name = user.get("name")

    StateRepository.set_stage(uid, "PRAYER_INPUT_NAME", {
        "category": state.get("category", "Personal"),
        "is_private": is_private,
    })

    prompt = "👤 *Please enter your full name:*"
    if existing_name and existing_name != "Fellowship Member":
        prompt += f"\n(Or tap below to use '{existing_name}')"
        reply_kb = ReplyKeyboardMarkup([[existing_name], ["🔙 Back"]], resize_keyboard=True)
        await context.bot.send_message(chat_id=int(uid), text=prompt, reply_markup=reply_kb, parse_mode="Markdown")
    else:
        await context.bot.send_message(chat_id=int(uid), text=prompt, parse_mode="Markdown")


async def process_prayer_submission_text(update: Update, context: ContextTypes.DEFAULT_TYPE, stage: str, text: str) -> bool:
    """Process multi-step conversational input for prayer request."""
    uid = str(update.effective_user.id)
    state = StateRepository.get_state(uid)
    admin_flag = is_admin(uid)
    qual_flag = UserRepository.is_qualified(uid)

    if stage == "PRAYER_INPUT_NAME":
        name = text.strip()
        user = UserRepository.get_user(uid) or {}
        existing_phone = user.get("phone")

        StateRepository.set_stage(uid, "PRAYER_INPUT_PHONE", {"name": name})
        prompt = f"📞 Thank you, *{name}*. Please enter your contact phone number:"
        if existing_phone:
            reply_kb = ReplyKeyboardMarkup([[existing_phone], ["🔙 Back"]], resize_keyboard=True)
            await update.message.reply_text(prompt, reply_markup=reply_kb, parse_mode="Markdown")
        else:
            await update.message.reply_text(prompt, parse_mode="Markdown")
        return True

    if stage == "PRAYER_INPUT_PHONE":
        phone = text.strip()
        # Save phone to user profile if not set
        UserRepository.save_user({"user_id": uid, "phone": phone})
        StateRepository.set_stage(uid, "PRAYER_INPUT_TEXT", {"phone": phone})
        await update.message.reply_text(
            "🙏 *Please type your prayer request:*\n"
            "_Pour out your heart freely. God knows every detail._",
            parse_mode="Markdown",
        )
        return True

    if stage == "PRAYER_INPUT_TEXT":
        prayer_text = text.strip()
        name = state.get("name", update.effective_user.full_name or "Friend")
        phone = state.get("phone", "N/A")
        category = state.get("category", "Personal")
        is_private = state.get("is_private", False)
        username = update.effective_user.username or "Unknown"

        pid = PrayerService.submit_request(
            user_id=uid,
            name=name,
            phone=phone,
            username=username,
            text=prayer_text,
            category=category,
            is_private=is_private,
        )

        # Notify Prayer Team Leader
        prayer_leader_id = DEFAULT_TEAM_LEADERS.get("Prayer")
        if prayer_leader_id:
            try:
                alert_text = (
                    f"🔔 *New Prayer Request #{pid}*\n"
                    f"🏷️ Category: {category}\n"
                    f"👤 Member: {name} (@{username})\n"
                    f"📞 Phone: {phone}\n"
                    f"🔒 Privacy: {'Confidential' if is_private else 'Open'}\n\n"
                    f"📜 *Request:*\n{prayer_text}"
                )
                await context.bot.send_message(chat_id=prayer_leader_id, text=alert_text, parse_mode="Markdown")
            except Exception:
                pass

        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ *Your prayer request has been received!* 🙏\n\n"
            f"Reference: *#{pid}*\n"
            f"Category: *{category}*\n\n"
            f"Our prayer team has been notified and will stand in intercession with you. "
            f"May the Lord bless you and keep you.",
            reply_markup=kb_main_menu(is_admin=admin_flag, is_qual=qual_flag),
            parse_mode="Markdown",
        )
        return True

    return False

