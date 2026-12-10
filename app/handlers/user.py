"""
Central Text Handler and User Interaction Controller for SIT CSF Fellowship Bot.
Dispatches commands, menu shortcuts, multi-step conversational forms,
and routes natural language to the AI Fellowship Assistant.
"""

import logging
import random
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.constants import GIVING_INFO, DEFAULT_ADMIN_IDS, DEFAULT_TIMEZONE
from app.repositories.user_repository import UserRepository
from app.repositories.state_repository import StateRepository
from app.repositories.bible_repository import BibleRepository
from app.repositories.worship_repository import WorshipRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.announcement_repository import AnnouncementRepository
from app.repositories.team_repository import TeamRepository
from app.repositories.prayer_repository import PrayerRepository
from app.database import col_surprises, col_contact_requests, col_comments
from app.services.ai_service import AIService
from app.services.daily_verse_service import DailyVerseService
from app.services.reading_plan_service import ReadingPlanService
from app.services.surprise_service import SurpriseService
from app.services.contact_service import ContactService
from app.utils.permissions import is_admin, is_leader, get_all_leader_ids
from app.utils.formatting import format_welcome_message
from app.utils.timezone import now_str, parse_time_str
from app.keyboards.user_keyboards import (
    kb_main_menu,
    kb_spiritual_growth,
    kb_worship_menu,
    kb_prayer_categories,
    kb_teams_list,
    kb_profile_settings,
    kb_support_options,
    kb_comment_mode,
    kb_back_btn,
)
from app.handlers.prayer import process_prayer_submission_text, start_prayer_request
from app.handlers.teams import process_team_app_text, show_teams_menu
from app.handlers.daily_verse import show_daily_verse
from app.handlers.spiritual_growth import show_spiritual_growth_menu
from app.handlers.worship import show_worship_hub
from app.handlers.announcements import show_announcements
from app.handlers.programs import show_programs_menu
from app.handlers.profile import show_profile_dashboard
from app.handlers.admin import show_admin_dashboard

log = logging.getLogger(__name__)


def _next_contact_id() -> str:
    highest = 0
    for doc in col_contact_requests().find({}, {"cid": 1}):
        try:
            val = int(doc.get("cid", 0))
            if val > highest:
                highest = val
        except (ValueError, TypeError):
            pass
    return str(highest + 1)


def _next_comment_id() -> str:
    highest = 0
    for doc in col_comments().find({}, {"cid": 1}):
        try:
            val = int(doc.get("cid", 0))
            if val > highest:
                highest = val
        except (ValueError, TypeError):
            pass
    return str(highest + 1)


async def show_surprise_me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Deliver a randomized spiritual surprise card to the user."""
    s = SurpriseService.get_random_surprise()
    card = SurpriseService.format_surprise_card(s)
    buttons = [
        [InlineKeyboardButton("✨ Another Surprise", callback_data="user_surprise_me")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")],
    ]
    markup = InlineKeyboardMarkup(buttons)
    if update.callback_query and update.callback_query.message:
        await update.callback_query.message.edit_text(card, reply_markup=markup, parse_mode="Markdown")
    elif update.message:
        await update.message.reply_text(card, reply_markup=markup, parse_mode="Markdown")


async def handle_user_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Primary text router for all incoming text messages."""
    if not update.effective_user or not update.message or not update.message.text:
        return

    uid = str(update.effective_user.id)
    text = update.message.text.strip()
    state = StateRepository.get_state(uid)
    stage = state.get("stage", "MAIN")

    user = UserRepository.ensure_user(
        uid,
        update.effective_user.full_name or "Friend",
        update.effective_user.username or "Unknown"
    )
    user_lang = user.get("language", "English")

    admin_flag = is_admin(uid)
    qual_flag = UserRepository.is_qualified(uid)

    # ── Universal Back & Cancel ─────────────────────────────────
    if text in ["🔙 Back", "🏠 Main Menu", "❌ Cancel"]:
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            "🏠 *Main Menu*",
            reply_markup=kb_main_menu(is_admin=admin_flag, is_qual=qual_flag, language=user_lang),
            parse_mode="Markdown",
        )
        return

    # ── Multi-step Form Processing ──────────────────────────────
    if stage.startswith("PRAYER_"):
        if await process_prayer_submission_text(update, context, stage, text):
            return

    if stage.startswith("TEAM_APP_"):
        if await process_team_app_text(update, context, stage, text):
            return

    # ── Contact Leaders Conversational Flow ─────────────────────
    if stage == "CONTACT_CONFIRM":
        if text == "❌ No":
            StateRepository.clear_state(uid)
            await update.message.reply_text("👍 Okay! Reach out whenever you need us.", reply_markup=kb_main_menu(admin_flag, qual_flag))
        elif text == "✅ Yes":
            StateRepository.set_stage(uid, "CONTACT_NAME")
            await update.message.reply_text("👤 Please enter your full name:")
        return

    if stage == "CONTACT_NAME":
        StateRepository.set_stage(uid, "CONTACT_PHONE", {"name": text.strip()})
        await update.message.reply_text("📞 Please enter your phone number:")
        return

    if stage == "CONTACT_PHONE":
        StateRepository.set_stage(uid, "CONTACT_MESSAGE", {"name": state.get("name"), "phone": text.strip()})
        await update.message.reply_text("💬 Write a short message for the leaders, or type 'skip':")
        return

    if stage == "CONTACT_MESSAGE":
        msg_text = "" if text.lower() == "skip" else text.strip()
        name = state.get("name", update.effective_user.full_name or "Friend")
        phone = state.get("phone", "N/A")
        username = update.effective_user.username or "Unknown"

        # Create structured contact request
        req = ContactService.create_request(
            uid=uid,
            name=name,
            phone=phone,
            username=username,
            message=msg_text
        )
        cid = req["cid"]

        leaders = get_all_leader_ids()
        log.info(f"📢 Broadcasting Contact Request #{cid} to all {len(leaders)} leaders...")
        delivered_count = 0
        for lid in leaders:
            md_card, plain_card = ContactService.format_card(req, viewer_id=str(lid))
            markup = ContactService.build_markup(req, viewer_id=str(lid), is_admin_viewer=is_admin(str(lid)))
            sent_msg = None
            try:
                sent_msg = await context.bot.send_message(
                    chat_id=lid,
                    text=md_card,
                    parse_mode="Markdown",
                    reply_markup=markup
                )
                delivered_count += 1
                log.info(f"✅ Contact Request #{cid} delivered to leader {lid}")
            except Exception as e:
                log.warning(f"Markdown contact alert failed for leader {lid} ({e}), retrying plain text...")
                try:
                    sent_msg = await context.bot.send_message(
                        chat_id=lid,
                        text=plain_card,
                        reply_markup=markup
                    )
                    delivered_count += 1
                    log.info(f"✅ Contact Request #{cid} delivered in plain text to leader {lid}")
                except Exception as ex2:
                    log.error(f"❌ Failed to deliver contact alert to leader {lid}: {ex2}")

            if sent_msg:
                ContactService.register_broadcast_message(cid, lid, sent_msg.message_id)

        log.info(f"🏁 Contact Request #{cid} broadcast finished: {delivered_count}/{len(leaders)} leaders reached.")

        StateRepository.clear_state(uid)
        await update.message.reply_text(
            "✅ *Your request has been sent!* A fellowship leader will contact you soon. 🙏",
            reply_markup=kb_main_menu(admin_flag, qual_flag, language=user_lang),
            parse_mode="Markdown",
        )
        return

    # ── Comments & Suggestions ──────────────────────────────────
    if stage in ["USER_COMMENT", "COMMENT_NAMED_INPUT", "COMMENT_ANON_INPUT"]:
        is_anon = (stage == "COMMENT_ANON_INPUT")
        cid = _next_comment_id()
        name = "Anonymous Member" if is_anon else (update.effective_user.full_name or "Fellowship Member")
        username = "Anonymous" if is_anon else (update.effective_user.username or "N/A")
        uid_stored = "anonymous" if is_anon else uid

        col_comments().update_one(
            {"cid": cid},
            {"$set": {
                "cid": cid,
                "user": username,
                "name": name,
                "user_id": uid_stored,
                "text": text,
                "anonymous": is_anon,
                "time": now_str()
            }},
            upsert=True
        )

        clean_c_name = name.replace("*", "").replace("_", "")
        clean_c_uname = f"(@{username.replace('_', '\\_')})" if not is_anon and username != "N/A" else ""
        clean_c_text = text.replace("*", "").replace("_", "")

        admin_alert = (
            f"💬 *New {'Anonymous ' if is_anon else ''}Comment / Suggestion #{cid}*\n\n"
            f"👤 From: *{clean_c_name}* {clean_c_uname}\n"
            f"💬 Message:\n_{clean_c_text}_\n\n"
            f"🕒 Time: {now_str()}"
        )
        plain_alert = (
            f"💬 New {'Anonymous ' if is_anon else ''}Comment / Suggestion #{cid}\n\n"
            f"👤 From: {name} {('@' + username) if not is_anon and username != 'N/A' else ''}\n"
            f"💬 Message:\n{text}\n\n"
            f"🕒 Time: {now_str()}"
        )
        for lid in get_all_leader_ids():
            try:
                await context.bot.send_message(
                    chat_id=lid,
                    text=admin_alert,
                    parse_mode="Markdown",
                )
            except Exception:
                try:
                    await context.bot.send_message(
                        chat_id=lid,
                        text=plain_alert,
                    )
                except Exception:
                    pass
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            "✅ *Thank you for your valuable feedback!* Your suggestion has been delivered to fellowship leadership. May God bless you! 🙏",
            reply_markup=kb_main_menu(admin_flag, qual_flag, language=user_lang),
            parse_mode="Markdown",
        )
        return

    # ── Profile Edits ───────────────────────────────────────────
    if stage == "PROFILE_EDIT_NAME":
        UserRepository.save_user({"user_id": uid, "name": text.strip()})
        StateRepository.clear_state(uid)
        await update.message.reply_text(f"✅ Full name updated to *{text.strip()}*!", reply_markup=kb_main_menu(admin_flag, qual_flag), parse_mode="Markdown")
        return

    if stage == "PROFILE_EDIT_PHONE":
        UserRepository.save_user({"user_id": uid, "phone": text.strip()})
        StateRepository.clear_state(uid)
        await update.message.reply_text(f"✅ Phone number updated to *{text.strip()}*!", reply_markup=kb_main_menu(admin_flag, qual_flag), parse_mode="Markdown")
        return

    if stage == "PROFILE_INPUT_TIME":
        # Custom time entered
        parts = text.split(":")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            h, m = int(parts[0]), int(parts[1])
            if 0 <= h < 24 and 0 <= m < 60:
                formatted = f"{h:02d}:{m:02d}"
                UserRepository.save_settings(uid, {"delivery_time": formatted})
                StateRepository.clear_state(uid)
                await update.message.reply_text(
                    f"✅ Daily Word delivery time set to *{formatted}*!",
                    reply_markup=kb_main_menu(admin_flag, qual_flag),
                    parse_mode="Markdown",
                )
                return
        await update.message.reply_text("❌ Invalid format. Please enter time as `HH:MM` in 24-hour format (e.g. `06:30`):")
        return

    # ── Prayer Journal Entry ────────────────────────────────────
    if stage == "PJ_ADD_TEXT":
        PrayerRepository.add_journal_entry(uid, "Personal Prayer", text)
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            "✅ *Prayer recorded in your private journal!* Keep trusting in God's promises. 🙏",
            reply_markup=kb_main_menu(admin_flag, qual_flag),
            parse_mode="Markdown",
        )
        return

    # ── Worship Song Search Prompt ──────────────────────────────
    if stage == "WORSHIP_SEARCH_QUERY":
        StateRepository.clear_state(uid)
        results = WorshipRepository.search_songs(text)
        if not results:
            await update.message.reply_text(
                f"🔍 No worship songs matching *'{text}'* were found.",
                reply_markup=kb_main_menu(admin_flag, qual_flag),
                parse_mode="Markdown",
            )
        else:
            lines = [f"🔍 *Search results for '{text}':*\n"]
            for i, s in enumerate(results[:6]):
                lines.append(f"{i+1}. *{s.get('title', '')}* ({s.get('category', 'Worship')})\n🔗 {s.get('link', '')}\n")
            await update.message.reply_text("\n".join(lines), reply_markup=kb_main_menu(admin_flag, qual_flag), parse_mode="Markdown")
        return

    # ── Admin Multi-Step Text Stages ────────────────────────────
    if admin_flag and await _handle_admin_text_stages(update, context, uid, stage, text):
        return

    # ── Main Menu Buttons Routing ───────────────────────────────
    if text in ["📖 Bible Verse", "📖 የዕለቱ የመጽሐፍ ቅዱስ ቃል", "📖 Sagalee Guyyaa"]:
        await show_daily_verse(update, context)
        return

    if text in ["🌿 My Spiritual Growth", "🌿 መንፈሳዊ እድገት", "🌿 Guddina Hafuuraa"]:
        await show_spiritual_growth_menu(update, context)
        return

    if text in ["🤖 AI Assistant", "🤖 የሕብረት AI ረዳት", "🤖 Gargaaraa AI"]:
        await update.message.reply_text(
            "🤖 *SIT CSF AI Fellowship Assistant*\n\n"
            "Peace and grace be with you! I am your fellowship assistant, here to help you stay connected with SIT CSF campus ministry.\n\n"
            "🕊️ _Note: Revealing and spiritually explaining the Holy Scriptures is the sacred ministry of the Holy Spirit (John 14:26). I do not explain or interpret the Bible, but I can share verified Bible verses, give fellowship information, and pray with you!_\n\n"
            "💡 *Things you can ask me:*\n"
            "• _How do I join the Media, Worship, or Prayer Team?_\n"
            "• _What fellowship programs or conferences are coming up?_\n"
            "• _How can I submit a prayer request or contact leaders?_\n"
            "• _How can I support the fellowship with tithes or offerings?_\n"
            "• _I feel overwhelmed with exams and need prayer_\n\n"
            "Type your question directly below in the chat! 👇",
            parse_mode="Markdown",
        )
        return

    if text in ["🎵 Worship", "🎵 Worship Sanctuary", "🎵 የአምልኮ እና ምስጋና መዝሙራት", "🎵 Faarfannaa fi Waaqeffannaa"]:
        await show_worship_hub(update, context)
        return

    if text in ["🙏 Prayer Request", "🙏 Prayer Center", "🙏 የጸሎት ጥያቄ", "🙏 Kadhata"]:
        await start_prayer_request(update, context)
        return

    if text in ["👥 Join a Team", "👥 Fellowship Teams", "👥 የሕብረት ቡድኖች", "👥 Gareewwan Waldaa"]:
        await show_teams_menu(update, context)
        return

    if text in ["📢 Announcements", "📢 ማስታወቂያዎች", "📢 Beeksisa"]:
        await show_announcements(update, context)
        return

    if text in ["📸 View Programs", "📸 የሕብረት መርሐ-ግብራት", "📸 Sagantaalee Waldaa"]:
        await show_programs_menu(update, context)
        return

    if text in ["📞 Contact Leaders", "📞 መሪዎችን ያግኙ", "📞 Hoggantoota Qunnamaa"]:
        StateRepository.set_stage(uid, "CONTACT_CONFIRM")
        await update.message.reply_text(
            "📞 *Contact Fellowship Leaders*\n\nWould you like a fellowship leader to contact you?",
            reply_markup=ReplyKeyboardMarkup([["✅ Yes", "❌ No"], ["🔙 Back"]], resize_keyboard=True),
            parse_mode="Markdown",
        )
        return

    if text in ["✨ Surprise Me", "✨ Surprise Encouragement", "✨ ድንቅ ቃል"]:
        await show_surprise_me(update, context)
        return

    if text in ["💬 Comments & Suggestions", "💬 አስተያየቶች እና ጥቆማዎች", "💬 Yaada fi Qeeqa"]:
        await update.message.reply_text(
            "💬 *Fellowship Feedback & Suggestions*\n\n"
            "We cherish your thoughts, insights, and suggestions to help SIT CSF grow and serve our community better!\n\n"
            "Would you like to submit your feedback identified (with your profile) or completely anonymously?",
            reply_markup=kb_comment_mode(),
            parse_mode="Markdown",
        )
        return

    if text in ["💝 Support Fellowship", "💝 ሕብረቱን ይደግፉ", "💝 Waldaa Deggeraa"]:
        await update.message.reply_text(
            "🌿 *Support SIT CSF Fellowship*\n\n"
            "Your generous support enables us to:\n"
            "📖 Share the Gospel across campus\n"
            "🙏 Assist students in spiritual and practical needs\n"
            "📢 Host life-transforming conferences & gatherings\n\n"
            f"🏦 *Bank Transfer:*\n"
            f"Bank: {GIVING_INFO['bank_name']}\n"
            f"Account Name: {GIVING_INFO['account_name']}\n"
            f"Account Number: `{GIVING_INFO['account_number']}`\n\n"
            f"📱 *Telebirr:*\n"
            f"Phone: `{GIVING_INFO['telebirr_phone']}`\n"
            f"Name: {GIVING_INFO['telebirr_name']}\n\n"
            "_\"Each one must give as he has decided in his heart, not reluctantly or under compulsion, for God loves a cheerful giver.\" — 2 Corinthians 9:7_",
            reply_markup=kb_support_options(),
            parse_mode="Markdown",
        )
        return

    if text in ["🏦 Bank Transfer", "🏦 የባንክ ሂሳብ"]:
        await update.message.reply_text(
            "🏦 *Commercial Bank of Ethiopia (CBE) Transfer*\n\n"
            f"• *Bank:* {GIVING_INFO['bank_name']}\n"
            f"• *Account Name:* {GIVING_INFO['account_name']}\n"
            f"• *Account Number:* `{GIVING_INFO['account_number']}`\n\n"
            "💡 *Instructions:*\n"
            "1. Open CBE Mobile Banking (CBE Birr or CBE Mobile App) or visit any CBE branch.\n"
            "2. Transfer your desired tithe, offering, or gift to the account above.\n"
            "3. You may use 'Fellowship Support' or your name as the transfer reason.\n"
            "4. Tap *'🙏 I Have Supported'* below once finished so we can thank you and pray for you!\n\n"
            "_\"God is able to bless you abundantly, so that in all things at all times, having all that you need, you will abound in every good work.\" — 2 Corinthians 9:8_",
            reply_markup=ReplyKeyboardMarkup([["🙏 I Have Supported"], ["🔙 Back"]], resize_keyboard=True),
            parse_mode="Markdown",
        )
        return

    if text in ["📱 Telebirr", "📱 ቴሌብር"]:
        await update.message.reply_text(
            "📱 *Telebirr Mobile Payment*\n\n"
            f"• *Phone Number:* `{GIVING_INFO['telebirr_phone']}`\n"
            f"• *Registered Name:* {GIVING_INFO['telebirr_name']}\n\n"
            "💡 *Instructions:*\n"
            "1. Open the Telebirr app or dial `*127#`.\n"
            "2. Select *Send Money*.\n"
            f"3. Enter `{GIVING_INFO['telebirr_phone']}` and confirm the name (*{GIVING_INFO['telebirr_name']}*).\n"
            "4. Confirm your transfer.\n"
            "5. Tap *'🙏 I Have Supported'* below after sending!\n\n"
            "_\"Give, and it will be given to you: good measure, pressed down, shaken together, and running over.\" — Luke 6:38_",
            reply_markup=ReplyKeyboardMarkup([["🙏 I Have Supported"], ["🔙 Back"]], resize_keyboard=True),
            parse_mode="Markdown",
        )
        return

    if text in ["💳 Donate Online", "💳 በመስመር ላይ ይደግፉ"]:
        await update.message.reply_text(
            "💳 *Online & International Giving*\n\n"
            "You can easily support SIT CSF through direct mobile payment or bank transfer:\n\n"
            f"📱 *Telebirr:* `{GIVING_INFO['telebirr_phone']}` ({GIVING_INFO['telebirr_name']})\n"
            f"🏦 *CBE Bank Account:* `{GIVING_INFO['account_number']}`\n\n"
            "For international card donations or custom wire methods, tap *'📞 Contact Leaders'* and our finance leadership will gladly assist you.\n\n"
            "May the Lord richly bless your generous heart! 🙏",
            reply_markup=ReplyKeyboardMarkup([["🏦 Bank Transfer", "📱 Telebirr"], ["🙏 I Have Supported"], ["🔙 Back"]], resize_keyboard=True),
            parse_mode="Markdown",
        )
        return

    if text == "🙏 I Have Supported":
        await update.message.reply_text(
            "🙏 *Thank You Deeply for Supporting God's Work!*\n\n"
            "We pray that the Lord blesses your seed and multiplies your harvest. "
            "Your generosity touches many lives for the Kingdom of God. ❤️",
            reply_markup=kb_main_menu(admin_flag, qual_flag),
            parse_mode="Markdown",
        )
        return

    if text in ["⚙️ My Profile", "⚙️ የግል መገለጫ", "⚙️ Piroofaayilii Kiyya"]:
        await show_profile_dashboard(update, context)
        return

    if text in ["🛠️ Admin Panel", "🛠️ Admin Dashboard", "🛠️ የአስተዳዳሪ ክፍል", "🛠️ Boordii Bulchiinsaa"] and admin_flag:
        await show_admin_dashboard(update, context)
        return

    # ── NATURAL LANGUAGE ROUTING TO AI ASSISTANT ────────────────
    # If the user typed an arbitrary message, send it to the AI Assistant!
    typing_msg = await update.message.reply_text("🤖 _Thinking…_", parse_mode="Markdown")
    try:
        response_text, nav_tag = await AIService.chat(uid, text)
        inline_rows = []
        if nav_tag == "nav:prayer":
            inline_rows.append([InlineKeyboardButton("🙏 Submit Prayer Request", callback_data="prayer_start")])
        elif nav_tag == "nav:worship":
            inline_rows.append([InlineKeyboardButton("🎵 Explore Worship Sanctuary", callback_data="menu_worship_hub")])
        elif nav_tag == "nav:teams":
            inline_rows.append([InlineKeyboardButton("👥 View Fellowship Teams", callback_data="menu_teams_list")])
        elif nav_tag == "nav:spiritual_growth":
            inline_rows.append([InlineKeyboardButton("🌿 Bible Reading Plans", callback_data="sp_reading_plans")])
        elif nav_tag == "nav:announcements":
            inline_rows.append([InlineKeyboardButton("📢 View Announcements", callback_data="menu_announcements_view")])
        elif nav_tag == "nav:programs":
            inline_rows.append([InlineKeyboardButton("📸 View Programs", callback_data="menu_programs_list")])

        markup = InlineKeyboardMarkup(inline_rows) if inline_rows else None
        try:
            await typing_msg.edit_text(response_text, reply_markup=markup, parse_mode="Markdown")
        except Exception as parse_err:
            log.warning(f"Markdown edit failed ({parse_err}), falling back to plain text")
            await typing_msg.edit_text(response_text, reply_markup=markup, parse_mode=None)
    except Exception as e:
        log.error(f"Error in natural language AI routing: {e}")
        await typing_msg.edit_text(
            "May the peace of God guard your heart and mind in Christ Jesus. "
            "Please select an option from the menu below:",
            reply_markup=kb_main_menu(admin_flag, qual_flag),
        )


async def _handle_admin_text_stages(update: Update, context: ContextTypes.DEFAULT_TYPE, uid: str, stage: str, text: str) -> bool:
    """Handle text input stages for administrative operations."""
    state = StateRepository.get_state(uid)

    if stage == "ADMIN_ADD_BIBLE_TEXT":
        if "|" not in text:
            await update.message.reply_text("❌ Wrong format!\nUse: `John 3:16 | Verse text here`", parse_mode="Markdown")
            return True
        ref, v_text = [x.strip() for x in text.split("|", 1)]
        mood = state.get("mood", "Peace")
        BibleRepository.add_verse_to_mood(mood, ref, v_text)
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ Verse added to mood *{mood}*:\n📖 {ref}\n_{v_text}_",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Done", callback_data="adm_bible_hub")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "ADMIN_ADD_NEW_MOOD":
        mood = text.strip()
        BibleRepository.create_mood(mood)
        StateRepository.clear_state(uid)
        await update.message.reply_text(f"✅ Mood *{mood}* created!", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Done", callback_data="adm_bible_hub")]]), parse_mode="Markdown")
        return True

    if stage == "ADMIN_ADD_WORSHIP_TEXT":
        parts = [x.strip() for x in text.split("|")]
        if len(parts) < 2:
            await update.message.reply_text("❌ Wrong format!\nUse: `Title | Link | Optional description`", parse_mode="Markdown")
            return True
        title, link = parts[0], parts[1]
        desc = parts[2] if len(parts) > 2 else ""
        mood = state.get("mood", "Worship")
        WorshipRepository.add_song(mood, title, link, desc)
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ Worship song added to *{mood}*:\n🎶 *{title}*\n🔗 {link}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Done", callback_data="adm_worship_hub")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "ADMIN_GENERAL_ANNOUNCEMENT":
        sent_at = now_str(fmt="%Y-%m-%d %H:%M:%S")
        AnnouncementRepository.create_announcement({
            "text": text.strip(),
            "start": now_str(),
            "last_sent": sent_at,
            "priority": "Normal",
            "category": "General",
            "active": True,
        })
        StateRepository.clear_state(uid)
        # Broadcast immediately to subscribed users
        users = UserRepository.get_announcement_subscribers()
        sent = 0
        for u in users:
            try:
                await context.bot.send_message(int(u["user_id"]), f"📢 *Fellowship Announcement:*\n\n{text}", parse_mode="Markdown")
                sent += 1
            except Exception as exc:
                log.warning("Failed to send immediate announcement to user %s: %s", u.get("user_id"), exc)
        await update.message.reply_text(f"✅ Announcement broadcasted to {sent} members!", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Dashboard", callback_data="back_to_admin")]]))
        return True

    if stage == "ADD_QUALIFIED_MANUAL":
        target_uid = text.strip()
        UserRepository.qualify_user(target_uid)
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ User `{target_uid}` granted qualified gallery access.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Users", callback_data="adm_user_hub")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "GALLERY_ADD_PROGRAM":
        raw = text.strip()
        key = raw.lower().replace(" ", "_")
        ProgramRepository.save_program(key, [])
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ Program *{raw.title()}* created successfully!",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Media Hub", callback_data="adm_media_hub")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "GALLERY_UPLOAD_TITLE":
        prog = state.get("program")
        title = text.strip() or datetime.now().strftime("%A %d %b %Y")
        StateRepository.set_stage(uid, "GALLERY_UPLOAD_MEDIA", {"program": prog, "event_title": title})
        await update.message.reply_text(
            f"📤 *Ready to Receive Media*\n\n"
            f"Program: *{prog.replace('_', ' ').title()}*\n"
            f"Event: *{title}*\n\n"
            f"Please send your photos or videos one by one in the chat.\n"
            f"Tap 🔙 Back when you are finished.",
            parse_mode="Markdown",
            reply_markup=ReplyKeyboardMarkup([["🔙 Back"]], resize_keyboard=True),
        )
        return True

    if stage == "ADMIN_RESP_PRAYER_TEXT":
        pid = state.get("pid")
        p = PrayerRepository.get_prayer(pid)
        resp_text = text.strip()
        PrayerRepository.update_prayer(pid, {"response": resp_text, "status": "Praying"})
        if p and p.get("user_id") and p.get("user_id") != "anonymous":
            try:
                await context.bot.send_message(
                    chat_id=int(p["user_id"]),
                    text=(
                        f"🙏 *Pastoral Response to Your Prayer Request #{pid}*\n\n"
                        f"_{resp_text}_\n\n"
                        "Our fellowship leadership is standing in faith and prayer with you. "
                        "May the God of hope fill you with all peace! ❤️"
                    ),
                    parse_mode="Markdown",
                )
            except Exception:
                pass
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ Response sent to member for Prayer Request #{pid}!",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Prayers", callback_data="adm_view_prayers|0")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "ADMIN_ADD_ANNOUNCEMENT_TEXT":
        StateRepository.set_stage(uid, "ADMIN_ADD_ANNOUNCEMENT_TIME", {"ann_text": text.strip()})
        await update.message.reply_text(
            "⏰ *Schedule Announcement: Time Setup*\n\n"
            "Please enter the start date & time for this announcement.\n"
            "Format: `YYYY-MM-DD HH:MM` (e.g. `2026-11-20 18:30`)\n"
            f"Time zone: `{DEFAULT_TIMEZONE}`.\n"
            "Or type `now` to activate it immediately:",
            parse_mode="Markdown",
        )
        return True

    if stage == "ADMIN_ADD_ANNOUNCEMENT_TIME":
        ann_text = state.get("ann_text", "")
        start_time = now_str() if text.strip().lower() == "now" else text.strip()
        if text.strip().lower() != "now":
            try:
                datetime.strptime(start_time, "%Y-%m-%d %H:%M")
            except ValueError:
                await update.message.reply_text(
                    "❌ Invalid date or time. Enter it as `YYYY-MM-DD HH:MM` (for example `2026-11-20 18:30`) or type `now`.",
                    parse_mode="Markdown",
                )
                return True

        StateRepository.set_stage(uid, "ADMIN_ADD_ANNOUNCEMENT_REPEAT", {
            "ann_text": ann_text,
            "ann_start": start_time,
        })
        await update.message.reply_text(
            "🔁 *Repeat schedule*\n\n"
            "Choose how often to send this announcement:\n"
            "• `once` — send only at the scheduled time\n"
            "• `daily`\n"
            "• `weekly`\n"
            "• `every 2 weeks` or `every 14 days` — use your preferred interval\n\n"
            "Type your choice. After that, you’ll set the repeat time:",
            parse_mode="Markdown",
        )
        return True

    if stage == "ADMIN_ADD_ANNOUNCEMENT_REPEAT":
        repeat_text = text.strip().lower()
        repeat = "none"
        repeat_days = None
        if repeat_text == "daily":
            repeat = "daily"
        elif repeat_text == "weekly":
            repeat = "weekly"
        elif repeat_text not in ("once", "none"):
            parts = repeat_text.split()
            if len(parts) != 3 or parts[0] != "every" or parts[2] not in ("day", "days", "week", "weeks"):
                await update.message.reply_text(
                    "❌ Enter `once`, `daily`, `weekly`, `every N days`, or `every N weeks`.",
                    parse_mode="Markdown",
                )
                return True
            try:
                interval = int(parts[1])
            except ValueError:
                interval = 0
            repeat_days = interval * 7 if parts[2] in ("week", "weeks") else interval
            if not 2 <= repeat_days <= 3650:
                await update.message.reply_text(
                    "❌ The custom interval must be between 2 and 3650 days (or 1 to 521 weeks).",
                    parse_mode="Markdown",
                )
                return True
            repeat = "custom"

        StateRepository.set_stage(uid, "ADMIN_ADD_ANNOUNCEMENT_REPEAT_TIME", {
            "ann_text": state.get("ann_text", ""),
            "ann_start": state.get("ann_start"),
            "ann_repeat": repeat,
            "ann_repeat_days": repeat_days,
        })
        await update.message.reply_text(
            "🕒 *Repeat time*\n\n"
            f"Enter the time for recurring sends in `{DEFAULT_TIMEZONE}` using `HH:MM` (24-hour time), "
            "or type `same` to use the start time.\n"
            "For a one-time announcement, type `same`.",
            parse_mode="Markdown",
        )
        return True

    if stage == "ADMIN_ADD_ANNOUNCEMENT_REPEAT_TIME":
        ann_text = state.get("ann_text", "")
        start_time = state.get("ann_start")
        repeat = state.get("ann_repeat", "none")
        repeat_days = state.get("ann_repeat_days")
        if not isinstance(start_time, str) or not start_time:
            log.error("Announcement repeat stage is missing its scheduled start time for admin %s", uid)
            StateRepository.clear_state(uid)
            await update.message.reply_text("❌ Could not find the scheduled time. Please start scheduling the announcement again.")
            return True

        repeat_time = None
        repeat_time_input = text.strip().lower()
        if repeat == "none":
            if repeat_time_input != "same":
                await update.message.reply_text(
                    "For a one-time announcement, type `same` to use the start date and time.",
                    parse_mode="Markdown",
                )
                return True
        else:
            if repeat_time_input == "same":
                repeat_time = start_time.split(" ", 1)[1] if " " in start_time else None
            else:
                parsed_repeat_time = parse_time_str(repeat_time_input)
                if parsed_repeat_time is None:
                    await update.message.reply_text(
                        "❌ Enter the repeat time as `HH:MM` (24-hour time), or type `same`.",
                        parse_mode="Markdown",
                    )
                    return True
                repeat_time = f"{parsed_repeat_time[0]:02d}:{parsed_repeat_time[1]:02d}"
            if not repeat_time:
                await update.message.reply_text(
                    "❌ Could not determine the repeat time. Please enter it as `HH:MM`.",
                    parse_mode="Markdown",
                )
                return True

        aid = AnnouncementRepository.create_announcement({
            "text": ann_text,
            "start": start_time,
            "repeat": repeat,
            "repeat_days": repeat_days,
            "repeat_time": repeat_time,
            "priority": "Normal",
            "category": "Scheduled",
            "active": True,
        })
        StateRepository.clear_state(uid)
        repeat_label = f"every {repeat_days} days at {repeat_time}" if repeat == "custom" else repeat
        if repeat == "none":
            repeat_label = "once"
        if repeat in ("daily", "weekly"):
            repeat_label = f"{repeat} at {repeat_time}"
        await update.message.reply_text(
            f"✅ Announcement #{aid} scheduled for *{start_time}* ({repeat_label}).",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Announcements", callback_data="adm_ann_hub")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "ADD_SURPRISE_TEXT":
        parts = [x.strip() for x in text.split("|")]
        q_text = parts[0]
        q_ref = parts[1] if len(parts) > 1 else "Scripture Promise"
        q_refl = parts[2] if len(parts) > 2 else "Meditate on God's truth today."
        SurpriseService.add_surprise(q_text, q_ref, q_refl)
        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"✅ *Surprise Added Successfully!*\n\n📖 \"{q_text}\"\n— _{q_ref}_\n💡 _{q_refl}_",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Surprise Menu", callback_data="admin_surprise_menu")]]),
            parse_mode="Markdown",
        )
        return True

    if stage == "SEARCH_QUALIFIED":
        query_val = text.strip().lower()
        all_users, _ = UserRepository.list_users(page=0, page_size=100)
        matched = []
        for u in all_users:
            u_id = str(u.get("user_id", ""))
            name = (u.get("name") or "").lower()
            uname = (u.get("username") or "").lower()
            if query_val in u_id or query_val in name or query_val in uname:
                matched.append(u)
        StateRepository.clear_state(uid)
        if not matched:
            await update.message.reply_text(
                f"🔍 No users found matching *'{text}'*.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Users", callback_data="adm_user_hub")]]),
                parse_mode="Markdown",
            )
            return True
        lines = [f"🔍 *Users matching '{text}':*\n"]
        rows = []
        for u in matched[:8]:
            u_id = u.get("user_id", "")
            is_q = UserRepository.is_qualified(u_id)
            icon = "✅" if is_q else "⭕"
            rows.append([InlineKeyboardButton(f"{icon} {u.get('name')} | {u_id}", callback_data=f"toggle_qualified|{u_id}|0")])
        rows.append([InlineKeyboardButton("🔙 Back to Users", callback_data="adm_user_hub")])
        await update.message.reply_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    return False

