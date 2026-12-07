"""
Central Callback Query Dispatcher for SIT CSF Fellowship Bot.
Routes inline button clicks for user navigation and admin control panels.
"""

import asyncio
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.config import config
from app.repositories.user_repository import UserRepository
from app.repositories.state_repository import StateRepository
from app.repositories.bible_repository import BibleRepository
from app.repositories.worship_repository import WorshipRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.announcement_repository import AnnouncementRepository
from app.repositories.team_repository import TeamRepository
from app.repositories.prayer_repository import PrayerRepository
from app.repositories.daily_verse_repository import DailyVerseRepository
from app.repositories.audit_repository import AuditRepository
from app.database import col_comments, col_contact_requests, col_surprises
from app.services.reading_plan_service import ReadingPlanService
from app.services.daily_verse_service import DailyVerseService
from app.services.surprise_service import SurpriseService
from app.services.contact_service import ContactService, _clean_markdown, _escape_username
from app.constants import PRAYER_CATEGORIES
from app.utils.permissions import is_admin, is_super_admin, is_leader, get_all_leader_ids
from app.utils.timezone import now_str
from app.keyboards.user_keyboards import (
    kb_main_menu,
    kb_spiritual_growth,
    kb_worship_menu,
    kb_language_selection,
    kb_timezone_selection,
    kb_comment_mode,
    kb_support_options,
    kb_back_btn,
)
from app.keyboards.admin_keyboards import (
    kb_admin_dashboard,
    kb_admin_bible_ai,
    kb_admin_prayer,
    kb_admin_worship,
    kb_admin_community,
    kb_admin_announcements,
    kb_admin_media,
    kb_admin_users,
    kb_admin_system,
    kb_confirm_action,
)
from app.handlers.daily_verse import show_daily_verse, show_mood_selection, handle_mood_choice
from app.handlers.spiritual_growth import (
    show_spiritual_growth_menu,
    show_reading_plans,
    view_reading_plan_detail,
    show_prayer_journal,
    show_past_words_archive,
)
from app.handlers.prayer import start_prayer_request, handle_prayer_category_selected, handle_prayer_privacy_selected
from app.handlers.worship import (
    show_worship_hub,
    show_worship_categories_view,
    show_songs_in_category_view,
    handle_song_recommendation,
    show_user_favorites,
)
from app.handlers.teams import show_teams_menu, view_team_info, start_team_application
from app.handlers.announcements import show_announcements
from app.handlers.programs import show_programs_menu, view_program_events, send_event_media_page
from app.handlers.profile import (
    show_profile_dashboard,
    handle_toggle_notifications,
    prompt_set_delivery_time,
    handle_quick_time_selected,
    handle_set_language,
    handle_clear_ai_history,
)
from app.handlers.admin import (
    show_admin_dashboard,
    show_admin_overview,
    show_admin_bible_hub,
    preview_daily_verse,
    generate_fresh_daily_verse,
    show_admin_prayers_list,
    view_single_prayer_detail,
    show_system_health,
)

log = logging.getLogger(__name__)


async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Central callback query router."""
    query = update.callback_query
    if not query or not query.data:
        return

    data = query.data
    uid = str(query.from_user.id)
    admin_flag = is_admin(uid)
    qual_flag = UserRepository.is_qualified(uid)

    try:
        await query.answer()
    except Exception:
        pass

    # ── Universal Navigation ────────────────────────────────────
    if data == "back_to_main":
        StateRepository.clear_state(uid)
        await query.message.edit_text("🏠 *Main Menu*", reply_markup=kb_back_btn("back_to_main"), parse_mode="Markdown")
        await context.bot.send_message(
            chat_id=int(uid),
            text="🌿 How may we serve your walk with Christ today?",
            reply_markup=kb_main_menu(is_admin=admin_flag, is_qual=qual_flag),
        )
        return

    if data == "back_to_admin" and admin_flag:
        await show_admin_dashboard(update, context)
        return

    # ── User Navigation Hubs ────────────────────────────────────
    if data == "sp_today_word":
        await show_daily_verse(update, context)
        return

    if data == "menu_spiritual_hub":
        await show_spiritual_growth_menu(update, context)
        return

    if data == "user_browse_moods":
        await show_mood_selection(update, context)
        return

    if data.startswith("user_pick_mood|"):
        mood = data.split("|")[1]
        await handle_mood_choice(update, context, mood)
        return

    if data == "sp_reading_plans":
        await show_reading_plans(update, context)
        return

    if data.startswith("rp_view|"):
        plan_id = data.split("|")[1]
        await view_reading_plan_detail(update, context, plan_id)
        return

    if data.startswith("rp_done|"):
        parts = data.split("|")
        plan_id, day = parts[1], int(parts[2])
        ReadingPlanService.complete_day(uid, plan_id, day)
        await query.answer(f"Day {day} marked complete! 🎉", show_alert=True)
        await view_reading_plan_detail(update, context, plan_id)
        return

    if data.startswith("rp_restart|"):
        plan_id = data.split("|")[1]
        ReadingPlanService.leave_plan(uid, plan_id)
        ReadingPlanService.enroll_user(uid, plan_id)
        await view_reading_plan_detail(update, context, plan_id)
        return

    if data == "sp_prayer_journal":
        await show_prayer_journal(update, context)
        return

    if data == "pj_add_prompt":
        StateRepository.set_stage(uid, "PJ_ADD_TEXT")
        await query.message.edit_text(
            "📝 *New Prayer Journal Entry*\n\nPlease type your prayer in the chat:",
            reply_markup=kb_back_btn("sp_prayer_journal"),
            parse_mode="Markdown",
        )
        return

    if data.startswith("sp_past_words|"):
        page = int(data.split("|")[1])
        await show_past_words_archive(update, context, page)
        return

    # ── Prayer Flow Callbacks ───────────────────────────────────
    if data == "prayer_start":
        await start_prayer_request(update, context)
        return

    if data.startswith("prayer_cat|"):
        cat = data.split("|")[1]
        await handle_prayer_category_selected(update, context, cat)
        return

    if data.startswith("prayer_priv|"):
        priv = data.split("|")[1]
        await handle_prayer_privacy_selected(update, context, priv)
        return

    # ── Worship Hub Callbacks ───────────────────────────────────
    if data == "menu_worship_hub":
        await show_worship_hub(update, context)
        return

    if data == "worship_browse_cats":
        await show_worship_categories_view(update, context)
        return

    if data.startswith("worship_cat|"):
        cat = data.split("|")[1]
        await show_songs_in_category_view(update, context, cat)
        return

    if data == "worship_recommend":
        await handle_song_recommendation(update, context)
        return

    if data == "worship_my_favorites":
        await show_user_favorites(update, context)
        return

    if data == "worship_search_prompt":
        StateRepository.set_stage(uid, "WORSHIP_SEARCH_QUERY")
        await query.message.edit_text(
            "🔍 *Search Worship Songs*\n\nPlease type a song title, artist, or lyric phrase in the chat:",
            reply_markup=kb_back_btn("menu_worship_hub"),
            parse_mode="Markdown",
        )
        return

    if data.startswith("worship_fav|"):
        parts = data.split("|")
        cat, idx = parts[1], int(parts[2])
        songs = WorshipRepository.get_songs_for_category(cat)
        if 0 <= idx < len(songs):
            s = songs[idx]
            WorshipRepository.add_favorite(uid, s.get("title", ""), s.get("link", ""), cat)
            await query.answer("Added to your Saved Favorites! ⭐", show_alert=True)
        return

    if data.startswith("worship_unfav|"):
        title = data.split("|")[1]
        WorshipRepository.remove_favorite(uid, title)
        await query.answer("Removed from favorites.", show_alert=True)
        await show_user_favorites(update, context)
        return

    # ── Teams Callbacks ─────────────────────────────────────────
    if data == "menu_teams_list":
        await show_teams_menu(update, context)
        return

    if data.startswith("view_team|"):
        team_name = data.split("|")[1]
        await view_team_info(update, context, team_name)
        return

    if data.startswith("apply_team|"):
        team_name = data.split("|")[1]
        await start_team_application(update, context, team_name)
        return

    # ── Announcements & Programs Callbacks ──────────────────────
    if data == "menu_announcements_view":
        await show_announcements(update, context)
        return

    if data == "menu_programs_list":
        await show_programs_menu(update, context)
        return

    if data.startswith("open_prog|"):
        prog_key = data.split("|")[1]
        await view_program_events(update, context, prog_key)
        return

    if data.startswith("view_ev|"):
        parts = data.split("|")
        prog_key, ev_idx = parts[1], int(parts[2])
        await send_event_media_page(query, prog_key, ev_idx, 0, context.bot)
        return

    if data.startswith("gal_page|"):
        parts = data.split("|")
        prog_key, ev_idx, p_idx = parts[1], int(parts[2]), int(parts[3])
        await send_event_media_page(query, prog_key, ev_idx, p_idx, context.bot)
        return

    # ── Profile & Settings Callbacks ────────────────────────────
    if data == "menu_profile_hub":
        await show_profile_dashboard(update, context)
        return

    if data == "prof_toggle_notifs":
        await handle_toggle_notifications(update, context)
        return

    if data == "prof_set_time":
        await prompt_set_delivery_time(update, context)
        return

    if data.startswith("set_quick_time|"):
        t_str = data.split("|")[1]
        await handle_quick_time_selected(update, context, t_str)
        return

    if data == "prof_set_lang":
        await query.message.edit_text("🌐 *Choose Interface Language:*", reply_markup=kb_language_selection(), parse_mode="Markdown")
        return

    if data.startswith("set_lang|"):
        lang = data.split("|")[1]
        await handle_set_language(update, context, lang)
        return

    if data == "prof_clear_ai":
        await handle_clear_ai_history(update, context)
        return

    if data == "prof_edit_name":
        StateRepository.set_stage(uid, "PROFILE_EDIT_NAME")
        await query.message.edit_text("✏️ Enter your full name in the chat:", reply_markup=kb_back_btn("menu_profile_hub"))
        return

    if data == "prof_edit_phone":
        StateRepository.set_stage(uid, "PROFILE_EDIT_PHONE")
        await query.message.edit_text("📞 Enter your phone number in the chat:", reply_markup=kb_back_btn("menu_profile_hub"))
        return

    if data == "prof_set_tz":
        await query.message.edit_text(
            "🌍 *Select Your Timezone:*\n\n"
            "Choose your local timezone so that your morning Daily Word arrives at your preferred time:",
            reply_markup=kb_timezone_selection(),
            parse_mode="Markdown",
        )
        return

    if data.startswith("set_tz|"):
        tz = data.split("|")[1]
        UserRepository.save_settings(uid, {"timezone": tz})
        await query.answer(f"Timezone updated to {tz}! 🌍", show_alert=True)
        await show_profile_dashboard(update, context)
        return

    if data == "prof_my_prayers":
        prayers = PrayerRepository.get_user_prayers(uid)
        if not prayers:
            await query.message.edit_text(
                "📜 *My Prayer Requests History*\n\n"
                "You have not submitted any prayer requests yet.\n"
                "Tap *'🙏 Prayer Request'* on the main menu whenever you need prayer support! 🙏",
                reply_markup=kb_back_btn("menu_profile_hub"),
                parse_mode="Markdown",
            )
            return
        lines = [f"📜 *My Prayer Requests* ({len(prayers)} total):\n"]
        for p in prayers[:6]:
            pid = p.get("pid", "?")
            st = p.get("status", "Received")
            cat = p.get("category", "Personal")
            tm = p.get("time", "")
            tx = p.get("text", "")
            resp = p.get("response")
            status_icon = "✅" if st.lower() == "answered" else ("🙏" if st.lower() == "praying" else "📥")
            lines.append(f"{status_icon} *#{pid}* [{st}] ({cat}) — _{tm}_")
            lines.append(f"\"{tx[:80]}…\"")
            if resp:
                lines.append(f"💬 *Leader Response:* _{resp}_")
            lines.append("")
        await query.message.edit_text("\n".join(lines), reply_markup=kb_back_btn("menu_profile_hub"), parse_mode="Markdown")
        return

    if data == "prof_my_apps":
        user = UserRepository.get_user(uid)
        uname = (user.get("username") if user else None) or (query.from_user.username if query.from_user else "Unknown")
        apps = TeamRepository.get_user_requests(uname, uid)
        if not apps:
            await query.message.edit_text(
                "👥 *My Ministry Applications*\n\n"
                "You have not submitted any fellowship team applications yet.\n"
                "Tap *'👥 Join a Team'* on the main menu to get involved in fellowship ministry! 🌿",
                reply_markup=kb_back_btn("menu_profile_hub"),
                parse_mode="Markdown",
            )
            return
        lines = [f"👥 *My Ministry Applications* ({len(apps)} total):\n"]
        for a in apps[:6]:
            tm = a.get("team", "Unknown")
            st = a.get("status", "pending")
            t_str = a.get("time", "")
            st_icon = "✅" if st.lower() == "approved" else ("⏳" if st.lower() == "pending" else "ℹ️")
            lines.append(f"{st_icon} *{tm} Team* — Status: *{st.upper()}*")
            lines.append(f"🕒 Applied: {t_str}\n")
        await query.message.edit_text("\n".join(lines), reply_markup=kb_back_btn("menu_profile_hub"), parse_mode="Markdown")
        return

    if data == "user_surprise_me":
        s = SurpriseService.get_random_surprise()
        card = SurpriseService.format_surprise_card(s)
        buttons = [
            [InlineKeyboardButton("✨ Another Surprise", callback_data="user_surprise_me")],
            [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")],
        ]
        await query.message.edit_text(card, reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")
        return

    if data == "comment_mode|named":
        StateRepository.set_stage(uid, "COMMENT_NAMED_INPUT")
        await query.message.edit_text(
            "👤 *Identified Feedback & Suggestion*\n\n"
            "Please type your comment or suggestion below. Your name and username will be shared with fellowship leaders so they can follow up with you:\n\n"
            "_Type your message directly into the chat below:_",
            reply_markup=kb_back_btn("back_to_main"),
            parse_mode="Markdown",
        )
        return

    if data == "comment_mode|anon":
        StateRepository.set_stage(uid, "COMMENT_ANON_INPUT")
        await query.message.edit_text(
            "🕵️ *Anonymous Feedback & Suggestion*\n\n"
            "Please type your comment or suggestion below. Your identity is completely hidden and protected:\n\n"
            "_Type your message directly into the chat below:_",
            reply_markup=kb_back_btn("back_to_main"),
            parse_mode="Markdown",
        )
        return

    if data.startswith("worship_fav_rec|"):
        title = data.split("|")[1]
        all_songs = WorshipRepository.list_all_songs()
        matched_link = ""
        matched_cat = "Worship"
        for s in all_songs:
            if s.get("title") == title:
                matched_link = s.get("link", "")
                matched_cat = s.get("category", "Worship")
                break
        WorshipRepository.add_favorite(uid, title, matched_link, matched_cat)
        await query.answer("Added to your Saved Favorites! ⭐", show_alert=True)
        return

    # ── LEADER ACTIONS (Contact Requests, etc.) ─────────────────
    if (is_leader(uid) or admin_flag) and (
        data.startswith("contact_accept|") or
        data.startswith("contact_reject|") or
        data.startswith("contact_prog|") or
        data.startswith("contact_log|") or
        data.startswith("contact_info|") or
        data.startswith("view_contact|") or
        data == "admin_contact_menu"
    ):
        if await _handle_admin_callbacks(update, context, uid, data):
            return

    # ── ADMIN DASHBOARD DISPATCHER ──────────────────────────────
    if admin_flag:
        if await _handle_admin_callbacks(update, context, uid, data):
            return

    log.warning(f"Unhandled callback: {data} from user {uid}")
    await query.answer("Action acknowledged")


async def _handle_admin_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE, uid: str, data: str) -> bool:
    """Handle administrative control callbacks."""
    query = update.callback_query
    admin_flag = is_admin(uid)

    if data == "adm_overview":
        await show_admin_overview(update, context)
        return True

    if data == "adm_bible_hub":
        await show_admin_bible_hub(update, context)
        return True

    if data == "adm_preview_daily":
        await preview_daily_verse(update, context)
        return True

    if data == "adm_generate_daily":
        await generate_fresh_daily_verse(update, context)
        return True

    if data == "adm_toggle_approval":
        config.AI_DAILY_APPROVAL_REQUIRED = not config.AI_DAILY_APPROVAL_REQUIRED
        st = "Enabled 🔒" if config.AI_DAILY_APPROVAL_REQUIRED else "Automated ⚡"
        await query.answer(f"Approval mode: {st}", show_alert=True)
        await show_admin_bible_hub(update, context)
        return True

    if data == "admin_add_bible":
        moods = BibleRepository.list_all_moods()
        rows = [[InlineKeyboardButton(f"📖 {m}", callback_data=f"add_verse_mood|{m}")] for m in moods]
        rows.append([InlineKeyboardButton("🔙 Back to Bible Hub", callback_data="adm_bible_hub")])
        await query.message.edit_text("📖 *Select Mood to Add Scripture Verse To:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("add_verse_mood|"):
        mood = data.split("|")[1]
        StateRepository.set_stage(uid, "ADMIN_ADD_BIBLE_TEXT", {"mood": mood})
        await query.message.edit_text(
            f"📖 *Add Verse for Mood: {mood}*\n\n"
            "Enter the reference and verse text separated by `|`:\n"
            "Example:\n`John 3:16 | For God so loved the world that He gave His only begotten Son...`",
            reply_markup=kb_back_btn("admin_add_bible"),
            parse_mode="Markdown",
        )
        return True

    if data == "admin_view_moods":
        moods = BibleRepository.list_all_moods()
        rows = [[InlineKeyboardButton(f"📂 {m}", callback_data=f"view_mood_verses|{m}")] for m in moods]
        rows.append([InlineKeyboardButton("🔙 Back to Bible Hub", callback_data="adm_bible_hub")])
        await query.message.edit_text("📂 *Browse Mood Scripture Verses:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("view_mood_verses|"):
        mood = data.split("|")[1]
        verses = BibleRepository.get_verses_for_mood(mood)
        if not verses:
            await query.message.edit_text(f"📭 No verses found for *{mood}*.", reply_markup=kb_back_btn("admin_view_moods"), parse_mode="Markdown")
            return True
        lines = [f"📂 *Verses in Mood: {mood}*\n"]
        rows = []
        for i, v in enumerate(verses[:6]):
            ref = v.get("verse", "Ref")
            lines.append(f"{i+1}. *{ref}*: {v.get('text', '')[:70]}…\n")
            rows.append([InlineKeyboardButton(f"🗑 Delete #{i+1} ({ref})", callback_data=f"delete_verse|{mood}|{i}")])
        rows.append([InlineKeyboardButton("🔙 Back to Moods", callback_data="admin_view_moods")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("delete_verse|"):
        parts = data.split("|")
        mood, idx = parts[1], int(parts[2])
        BibleRepository.delete_verse_from_mood(mood, idx)
        await query.answer("Verse deleted.", show_alert=True)
        await _handle_admin_callbacks(update, context, uid, f"view_mood_verses|{mood}")
        return True

    if data.startswith("adm_past_daily|"):
        page = int(data.split("|")[1]) if "|" in data else 0
        verses = DailyVerseRepository.list_past_verses(limit=40)
        per_page = 5
        total = len(verses)
        start = page * per_page
        end = min(start + per_page, total)
        if not verses:
            await query.message.edit_text("📜 No past daily verses recorded yet.", reply_markup=kb_back_btn("adm_bible_hub"))
            return True
        lines = [f"📜 *Past Daily Words Archive* (Total: {total}, Page {page+1}):\n"]
        for v in verses[start:end]:
            lines.append(f"📅 *{v.get('date')}* — 📖 *{v.get('reference')}*")
            lines.append(f"_{v.get('verse_text','')[:80]}…_\n")
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⏮ Prev", callback_data=f"adm_past_daily|{page-1}"))
        if end < total:
            nav.append(InlineKeyboardButton("⏭ Next", callback_data=f"adm_past_daily|{page+1}"))
        rows = [nav] if nav else []
        rows.append([InlineKeyboardButton("🔙 Back to Bible Hub", callback_data="adm_bible_hub")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data == "adm_prayer_hub":
        await query.message.edit_text("🙏 *Prayer Management*", reply_markup=kb_admin_prayer(), parse_mode="Markdown")
        return True

    if data.startswith("adm_view_prayers|"):
        page = int(data.split("|")[1])
        await show_admin_prayers_list(update, context, page)
        return True

    if data.startswith("adm_view_prayer|"):
        pid = data.split("|")[1]
        await view_single_prayer_detail(update, context, pid)
        return True

    if data.startswith("adm_set_prayer_st|"):
        parts = data.split("|")
        pid, st = parts[1], parts[2]
        PrayerRepository.update_prayer(pid, {"status": st})
        await query.answer(f"Status updated to {st}!", show_alert=True)
        await view_single_prayer_detail(update, context, pid)
        return True

    if data.startswith("adm_del_prayer|"):
        pid = data.split("|")[1]
        PrayerRepository.delete_prayer(pid)
        await query.answer("Prayer request deleted.", show_alert=True)
        await show_admin_prayers_list(update, context, 0)
        return True

    if data == "adm_filter_prayer_cat":
        rows = [[InlineKeyboardButton(f"🏷️ {c}", callback_data=f"adm_filter_p_cat|{c}")] for c in PRAYER_CATEGORIES]
        rows.append([InlineKeyboardButton("🔙 Back to Prayer Hub", callback_data="adm_prayer_hub")])
        await query.message.edit_text("🏷️ *Filter Prayer Requests by Category:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_filter_p_cat|"):
        cat = data.split("|")[1]
        prayers, total = PrayerRepository.list_prayers(category=cat, page=0, page_size=6)
        if not prayers:
            await query.message.edit_text(f"📭 No prayers found in category *{cat}*.", reply_markup=kb_back_btn("adm_filter_prayer_cat"), parse_mode="Markdown")
            return True
        lines = [f"🏷️ *Prayers in {cat}* (Total: {total}):\n"]
        rows = []
        for p in prayers:
            pid = p.get("pid", "?")
            rows.append([InlineKeyboardButton(f"#{pid} [{p.get('status','Received')}] {p.get('name')}", callback_data=f"adm_view_prayer|{pid}")])
        rows.append([InlineKeyboardButton("🔙 Back to Filter", callback_data="adm_filter_prayer_cat")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_resp_prayer|"):
        pid = data.split("|")[1]
        StateRepository.set_stage(uid, "ADMIN_RESP_PRAYER_TEXT", {"pid": pid})
        await query.message.edit_text(
            f"💬 *Respond to Prayer Request #{pid}*\n\n"
            "Please type your pastoral encouragement or response message below. It will be delivered directly to the member:\n\n"
            "_Type your message directly into the chat below:_",
            reply_markup=kb_back_btn(f"adm_view_prayer|{pid}"),
            parse_mode="Markdown",
        )
        return True

    if data == "adm_worship_hub":
        await query.message.edit_text("🎵 *Worship Management*", reply_markup=kb_admin_worship(), parse_mode="Markdown")
        return True

    if data == "admin_add_worship":
        cats = WorshipRepository.list_all_categories()
        rows = [[InlineKeyboardButton(c, callback_data=f"adm_add_w_cat|{c}")] for c in cats]
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="adm_worship_hub")])
        await query.message.edit_text("🎵 Select Category for New Song:", reply_markup=InlineKeyboardMarkup(rows))
        return True

    if data.startswith("adm_add_w_cat|"):
        cat = data.split("|")[1]
        StateRepository.set_stage(uid, "ADMIN_ADD_WORSHIP_TEXT", {"mood": cat})
        await query.message.edit_text(
            f"Send worship song for *{cat}*:\nFormat: `Title | Link | Optional description`",
            reply_markup=kb_back_btn("adm_worship_hub"),
            parse_mode="Markdown",
        )
        return True

    if data == "admin_view_worship":
        cats = WorshipRepository.list_all_categories()
        rows = [[InlineKeyboardButton(f"🎵 {c}", callback_data=f"adm_vw_cat|{c}")] for c in cats]
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="adm_worship_hub")])
        await query.message.edit_text("🎵 Browse Songs by Category to Edit/Delete:", reply_markup=InlineKeyboardMarkup(rows))
        return True

    if data.startswith("adm_vw_cat|"):
        cat = data.split("|")[1]
        songs = WorshipRepository.get_songs_for_category(cat)
        if not songs:
            await query.message.edit_text(f"No songs in {cat}.", reply_markup=kb_back_btn("admin_view_worship"))
            return True
        lines = [f"🎵 *Songs in {cat}:*\n"]
        rows = []
        for i, s in enumerate(songs):
            lines.append(f"{i+1}. *{s.get('title')}*\n{s.get('link')}\n")
            rows.append([InlineKeyboardButton(f"🗑 Delete #{i+1}", callback_data=f"adm_del_song|{cat}|{i}")])
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="admin_view_worship")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_del_song|"):
        parts = data.split("|")
        cat, idx = parts[1], int(parts[2])
        WorshipRepository.delete_song(cat, idx)
        await query.answer("Song deleted.", show_alert=True)
        await query.message.edit_text("✅ Song deleted successfully.", reply_markup=kb_back_btn("admin_view_worship"))
        return True

    if data == "adm_team_hub":
        await query.message.edit_text("👥 *Community & Teams Management*", reply_markup=kb_admin_community(), parse_mode="Markdown")
        return True

    if data == "admin_view_team_requests":
        reqs = TeamRepository.list_requests()
        if not reqs:
            await query.message.edit_text("📭 No team join applications.", reply_markup=kb_back_btn("adm_team_hub"))
            return True
        rows = []
        for r in reqs[:8]:
            rid = r.get("rid", "?")
            rows.append([InlineKeyboardButton(f"#{rid} {r.get('name')} ({r.get('team')})", callback_data=f"adm_v_team_r|{rid}")])
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="adm_team_hub")])
        await query.message.edit_text("📂 *Team Join Requests:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_v_team_r|"):
        rid = data.split("|")[1]
        r = TeamRepository.get_request(rid)
        if not r:
            await query.message.edit_text("Request not found.", reply_markup=kb_back_btn("admin_view_team_requests"))
            return True
        text = (
            f"👤 *Application #{rid}*\n\n"
            f"Team: *{r.get('team')}*\n"
            f"Name: {r.get('name')}\n"
            f"Phone: {r.get('phone')}\n"
            f"Telegram: @{r.get('username')}\n"
            f"Status: *{r.get('status', 'pending')}*\n"
            f"Reason: {r.get('text')}\n🕒 Sent: {r.get('time')}"
        )
        rows = [
            [InlineKeyboardButton("✅ Approve", callback_data=f"adm_act_team|{rid}|approved"),
             InlineKeyboardButton("❌ Reject", callback_data=f"adm_act_team|{rid}|rejected")],
            [InlineKeyboardButton("🗑 Delete", callback_data=f"adm_del_team|{rid}")],
            [InlineKeyboardButton("🔙 Back", callback_data="admin_view_team_requests")],
        ]
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_act_team|"):
        parts = data.split("|")
        rid, action = parts[1], parts[2]
        TeamRepository.update_request_status(rid, action, uid)
        await query.answer(f"Application marked as {action}!", show_alert=True)
        r = TeamRepository.get_request(rid)
        # Notify applicant if user_id exists
        if r and r.get("user_id"):
            try:
                verdict = "approved 🎉" if action == "approved" else "reviewed"
                await context.bot.send_message(
                    chat_id=int(r["user_id"]),
                    text=f"👥 Your application to join the *{r.get('team')} Team* has been *{verdict}* by leadership.",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
        await query.message.edit_text(f"✅ Application #{rid} marked as {action}.", reply_markup=kb_back_btn("admin_view_team_requests"))
        return True

    if data == "admin_contact_menu":
        contacts = list(col_contact_requests().find({}, {"_id": 0}).sort("time", -1).limit(15))
        if not contacts:
            await query.message.edit_text("📭 No contact requests found.", reply_markup=kb_back_btn("adm_team_hub"))
            return True
        lines = ["📞 *Member Contact Requests:*\n"]
        rows = []
        for c in contacts:
            cid = c.get("cid", "?")
            st = c.get("status", "pending")
            st_icon = "✅" if st in ["accepted", "in_progress", "completed"] else ("❌" if st == "closed" else "⏳")
            claimed_by = f" — {c.get('claimed_by_name')}" if c.get('claimed_by_name') else ""
            rows.append([InlineKeyboardButton(f"{st_icon} #{cid} {c.get('name')}{claimed_by}", callback_data=f"view_contact|{cid}")])
        rows.append([InlineKeyboardButton("🔙 Back to Community", callback_data="adm_team_hub")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("view_contact|"):
        cid = data.split("|")[1]
        req = ContactService.get_request(cid)
        if not req:
            await query.message.edit_text("Contact request not found.", reply_markup=kb_back_btn("admin_contact_menu"))
            return True

        md_card, plain_card = ContactService.format_card(req, viewer_id=uid)
        markup = ContactService.build_markup(req, viewer_id=uid, is_admin_viewer=admin_flag)
        try:
            await query.message.edit_text(md_card, reply_markup=markup, parse_mode="Markdown")
        except Exception:
            await query.message.edit_text(plain_card, reply_markup=markup, parse_mode=None)
        return True

    if data.startswith("contact_accept|"):
        cid = data.split("|")[1]
        leader_name = query.from_user.full_name or "Fellowship Leader"
        leader_uname = query.from_user.username or ""

        success, alert_msg, req = ContactService.claim_request(cid, uid, leader_name, leader_uname)
        await query.answer(alert_msg, show_alert=True)

        if success and req and "already claimed" not in alert_msg.lower():
            # 1. Send notification to student user ONCE
            if req.get("user_id"):
                user_notif = (
                    "📞 *Fellowship Leadership Notice*\n\n"
                    "Peace be with you! A fellowship leader has received your contact request and will connect with you shortly. 🙏"
                )
                plain_user_notif = (
                    "📞 Fellowship Leadership Notice\n\n"
                    "Peace be with you! A fellowship leader has received your contact request and will connect with you shortly. 🙏"
                )
                try:
                    await context.bot.send_message(
                        chat_id=int(req["user_id"]),
                        text=user_notif,
                        parse_mode="Markdown"
                    )
                except Exception:
                    try:
                        await context.bot.send_message(
                            chat_id=int(req["user_id"]),
                            text=plain_user_notif
                        )
                    except Exception:
                        pass

            # 2. Send direct notification message to the ACCEPTING LEADER with applicant details
            clean_name = _clean_markdown(req.get("name", "Student"))
            clean_phone = _clean_markdown(req.get("phone", "N/A"))
            raw_uname = req.get("username", "")
            clean_uname = _escape_username(raw_uname)
            clean_msg = _clean_markdown(req.get("message") or "Direct contact requested")
            student_uid = req.get("user_id", "")
            sub_time = req.get("time", "")

            leader_action_buttons = []
            if raw_uname and raw_uname not in ["Unknown", "N/A", "None", ""]:
                clean_handle = raw_uname.lstrip("@")
                leader_action_buttons.append([InlineKeyboardButton("💬 Open Telegram Chat", url=f"https://t.me/{clean_handle}")])

            leader_action_buttons.append([
                InlineKeyboardButton("📞 Mark Contacted", callback_data=f"contact_prog|{cid}|contacted"),
                InlineKeyboardButton("🙏 Mark Prayed With", callback_data=f"contact_prog|{cid}|prayed"),
            ])
            leader_action_buttons.append([
                InlineKeyboardButton("✅ Mark Completed", callback_data=f"contact_prog|{cid}|completed"),
                InlineKeyboardButton("📋 Manage Request", callback_data=f"view_contact|{cid}"),
            ])

            leader_confirm_md = (
                f"✅ *Contact Request #{cid} Accepted by You!*\n\n"
                f"Peace and grace, {leader_name}! You have taken this member's contact request for pastoral care:\n\n"
                f"👤 *Applicant:* {clean_name}\n"
                f"📞 *Phone:* `{clean_phone}`\n"
                f"📩 *Telegram:* {clean_uname} (ID: `{student_uid}`)\n"
                f"💬 *Message / Need:*\n_{clean_msg}_\n\n"
                f"🕒 *Submitted:* {sub_time}\n\n"
                f"💡 *Action:* Please reach out to {clean_name} via call or Telegram to provide fellowship support and prayer! 🙏"
            )
            leader_confirm_plain = (
                f"✅ Contact Request #{cid} Accepted by You!\n\n"
                f"Peace and grace, {leader_name}! You have taken this member's contact request for pastoral care:\n\n"
                f"👤 Applicant: {clean_name}\n"
                f"📞 Phone: {clean_phone}\n"
                f"📩 Telegram: @{raw_uname} (ID: {student_uid})\n"
                f"💬 Message / Need:\n{clean_msg}\n\n"
                f"🕒 Submitted: {sub_time}\n\n"
                f"💡 Action: Please reach out to {clean_name} via call or Telegram to provide fellowship support and prayer! 🙏"
            )

            try:
                await context.bot.send_message(
                    chat_id=int(uid),
                    text=leader_confirm_md,
                    parse_mode="Markdown",
                    reply_markup=InlineKeyboardMarkup(leader_action_buttons)
                )
            except Exception as e:
                log.warning(f"Failed to send markdown confirmation to accepting leader {uid}: {e}")
                try:
                    await context.bot.send_message(
                        chat_id=int(uid),
                        text=leader_confirm_plain,
                        reply_markup=InlineKeyboardMarkup(leader_action_buttons)
                    )
                except Exception as ex2:
                    log.error(f"Failed to send confirmation to accepting leader {uid}: {ex2}")

            # 3. Send notification to ALL OTHER LEADERS so everyone knows who accepted it
            clean_lname = _clean_markdown(leader_name)
            role_label = _clean_markdown(req.get("claimed_by_role", "Fellowship Leader"))

            other_leaders_md = (
                f"📢 *Contact Request #{cid} Accepted*\n\n"
                f"👤 *Applicant:* {clean_name} (`{clean_phone}`)\n"
                f"✅ *Accepted by:* *{clean_lname}* ({role_label})\n"
                f"🕒 *Accepted at:* {now_str()}\n\n"
                f"Leader *{clean_lname}* is following up with this member. 🙏"
            )
            other_leaders_plain = (
                f"📢 Contact Request #{cid} Accepted\n\n"
                f"👤 Applicant: {clean_name} ({clean_phone})\n"
                f"✅ Accepted by: {clean_lname} ({role_label})\n"
                f"🕒 Accepted at: {now_str()}\n\n"
                f"Leader {clean_lname} is following up with this member. 🙏"
            )
            other_markup = InlineKeyboardMarkup([[
                InlineKeyboardButton("📋 View Request Details", callback_data=f"view_contact|{cid}")
            ]])

            for other_lid in get_all_leader_ids():
                if int(other_lid) == int(uid):
                    continue
                try:
                    await context.bot.send_message(
                        chat_id=other_lid,
                        text=other_leaders_md,
                        parse_mode="Markdown",
                        reply_markup=other_markup
                    )
                except Exception:
                    try:
                        await context.bot.send_message(
                            chat_id=other_lid,
                            text=other_leaders_plain,
                            reply_markup=other_markup
                        )
                    except Exception:
                        pass

        # Update claiming leader's card immediately
        if req:
            md_card, plain_card = ContactService.format_card(req, viewer_id=uid)
            markup = ContactService.build_markup(req, viewer_id=uid, is_admin_viewer=admin_flag)
            try:
                await query.message.edit_text(md_card, reply_markup=markup, parse_mode="Markdown")
            except Exception:
                await query.message.edit_text(plain_card, reply_markup=markup, parse_mode=None)

            # Synchronize all other leaders' notification cards
            msg_id = getattr(query.message, "message_id", None)
            asyncio.create_task(ContactService.sync_all_broadcast_cards(context.bot, cid, exclude_chat_id=int(uid), exclude_message_id=msg_id))
        return True

    if data.startswith("contact_prog|"):
        parts = data.split("|")
        cid = parts[1]
        stage_key = parts[2]
        leader_name = query.from_user.full_name or "Fellowship Leader"

        success, alert_msg, req = ContactService.update_progress(cid, uid, leader_name, stage_key)
        await query.answer(alert_msg, show_alert=True)

        if req:
            md_card, plain_card = ContactService.format_card(req, viewer_id=uid)
            markup = ContactService.build_markup(req, viewer_id=uid, is_admin_viewer=admin_flag)
            try:
                await query.message.edit_text(md_card, reply_markup=markup, parse_mode="Markdown")
            except Exception:
                await query.message.edit_text(plain_card, reply_markup=markup, parse_mode=None)

            msg_id = getattr(query.message, "message_id", None)
            asyncio.create_task(ContactService.sync_all_broadcast_cards(context.bot, cid, exclude_chat_id=int(uid), exclude_message_id=msg_id))
        return True

    if data.startswith("contact_log|"):
        cid = data.split("|")[1]
        req = ContactService.get_request(cid)
        if not req:
            await query.answer("Request not found", show_alert=True)
            return True

        logs = req.get("progress_log", [])
        lines = [f"📜 *Full Progress Log for Contact Request #{cid}:*\n"]
        for entry in logs:
            lines.append(f"• `{entry.get('time', '')}` — *{entry.get('stage', '')}*\n  _{entry.get('note', '')}_ ({entry.get('by', '')})\n")

        back_markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Back to Request Card", callback_data=f"view_contact|{cid}")
        ]])
        try:
            await query.message.edit_text("\n".join(lines), reply_markup=back_markup, parse_mode="Markdown")
        except Exception:
            await query.message.edit_text("\n".join(lines).replace("*", "").replace("_", ""), reply_markup=back_markup, parse_mode=None)
        return True

    if data.startswith("contact_info|"):
        cid = data.split("|")[1]
        req = ContactService.get_request(cid)
        if req:
            assigned = req.get("claimed_by_name") or "A fellowship leader"
            role = req.get("claimed_by_role") or "Leader"
            prog = req.get("progress_stage", "In Progress")
            await query.answer(f"👤 Assigned to: {assigned} ({role})\n📈 Status: {prog}", show_alert=True)
        return True

    if data.startswith("contact_reject|"):
        cid = data.split("|")[1]
        leader_name = query.from_user.full_name or "Fellowship Leader"
        success, alert_msg, req = ContactService.update_progress(cid, uid, leader_name, "closed", "Request closed by leadership")
        await query.answer("Contact request closed.", show_alert=True)
        if req:
            md_card, plain_card = ContactService.format_card(req, viewer_id=uid)
            markup = ContactService.build_markup(req, viewer_id=uid, is_admin_viewer=admin_flag)
            try:
                await query.message.edit_text(md_card, reply_markup=markup, parse_mode="Markdown")
            except Exception:
                await query.message.edit_text(plain_card, reply_markup=markup, parse_mode=None)

            msg_id = getattr(query.message, "message_id", None)
            asyncio.create_task(ContactService.sync_all_broadcast_cards(context.bot, cid, exclude_chat_id=int(uid), exclude_message_id=msg_id))
        return True

    if data.startswith("adm_view_comments"):
        page = int(data.split("|")[1]) if "|" in data else 0
        comments = list(col_comments().find({}, {"_id": 0}).sort("time", -1))
        per_page = 5
        total = len(comments)
        start = page * per_page
        end = min(start + per_page, total)
        if not comments:
            await query.message.edit_text("📭 No member comments or suggestions found.", reply_markup=kb_back_btn("adm_team_hub"))
            return True
        lines = [f"💬 *Member Comments & Feedback* (Total: {total}, Page {page+1}):\n"]
        rows = []
        for c in comments[start:end]:
            cid = c.get("cid", "?")
            is_a = c.get("anonymous", False)
            user_label = "🕵️ Anonymous" if is_a else f"👤 {c.get('name', c.get('user', 'User'))}"
            lines.append(f"• #{cid} *{user_label}* ({c.get('time', '')})\n_{c.get('text', '')}_\n")
            rows.append([InlineKeyboardButton(f"🗑 Delete Comment #{cid}", callback_data=f"adm_del_comment|{cid}")])
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⏮ Prev", callback_data=f"adm_view_comments|{page-1}"))
        if end < total:
            nav.append(InlineKeyboardButton("⏭ Next", callback_data=f"adm_view_comments|{page+1}"))
        if nav:
            rows.append(nav)
        rows.append([InlineKeyboardButton("🔙 Back to Community", callback_data="adm_team_hub")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_del_comment|"):
        cid = data.split("|")[1]
        col_comments().delete_one({"cid": cid})
        await query.answer("Comment deleted.", show_alert=True)
        await _handle_admin_callbacks(update, context, uid, "adm_view_comments|0")
        return True

    if data == "admin_surprise_menu":
        await query.message.edit_text(
            "🎁 *Surprise Management Center*\n\n"
            "Manage spiritual encouragement surprises sent to members when they tap '✨ Surprise Me':\n\n"
            "• View active surprises\n"
            "• Add new custom verses or quotes\n"
            "• Remove existing surprises",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📜 View All Surprises", callback_data="view_surprises")],
                [InlineKeyboardButton("➕ Add New Surprise", callback_data="add_surprise")],
                [InlineKeyboardButton("🗑 Delete a Surprise", callback_data="delete_surprise")],
                [InlineKeyboardButton("🔙 Back to Community", callback_data="adm_team_hub")],
            ]),
            parse_mode="Markdown",
        )
        return True

    if data == "view_surprises":
        surprises = SurpriseService.list_surprises()
        if not surprises:
            await query.message.edit_text(
                "📜 *Surprises in Database:*\n\n"
                "No custom surprises added yet. The bot is actively using the built-in curated spiritual library (10+ uplifting promises).\n\n"
                "Tap *'Add New Surprise'* to add custom fellowship promises!",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ Add New Surprise", callback_data="add_surprise")],
                    [InlineKeyboardButton("🔙 Back to Surprise Menu", callback_data="admin_surprise_menu")],
                ]),
                parse_mode="Markdown",
            )
            return True
        lines = [f"📜 *Custom Surprises in Database* ({len(surprises)} total):\n"]
        for i, s in enumerate(surprises[:6]):
            lines.append(f"{i+1}. *\"{s.get('text', '')[:60]}…\"*\n— _{s.get('reference', '')}_\n")
        rows = [
            [InlineKeyboardButton("➕ Add Another", callback_data="add_surprise"),
             InlineKeyboardButton("🗑 Delete Surprise", callback_data="delete_surprise")],
            [InlineKeyboardButton("🔙 Back", callback_data="admin_surprise_menu")],
        ]
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data == "add_surprise":
        StateRepository.set_stage(uid, "ADD_SURPRISE_TEXT")
        await query.message.edit_text(
            "✍️ *Add New Spiritual Surprise*\n\n"
            "Please enter the promise or quote in format:\n"
            "`Quote or Verse Text | Reference or Author | Short Reflection`\n\n"
            "Example:\n"
            "`The Lord is my light and my salvation | Psalm 27:1 | Never fear the darkness; Christ is your light!`",
            reply_markup=kb_back_btn("admin_surprise_menu"),
            parse_mode="Markdown",
        )
        return True

    if data == "delete_surprise":
        surprises = SurpriseService.list_surprises()
        if not surprises:
            await query.message.edit_text("📭 No custom surprises to delete.", reply_markup=kb_back_btn("admin_surprise_menu"))
            return True
        rows = []
        for i, s in enumerate(surprises[:8]):
            t_short = s.get("text", "")[:30]
            rows.append([InlineKeyboardButton(f"🗑 {i+1}. {t_short}…", callback_data=f"del_surprise|{i}")])
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="admin_surprise_menu")])
        await query.message.edit_text("🗑 *Select Surprise to Delete:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("del_surprise|"):
        idx = int(data.split("|")[1])
        surprises = SurpriseService.list_surprises()
        if 0 <= idx < len(surprises):
            target = surprises[idx]
            SurpriseService.delete_surprise(target.get("text", ""))
            await query.answer("Surprise deleted.", show_alert=True)
        await _handle_admin_callbacks(update, context, uid, "delete_surprise")
        return True

    if data == "adm_ann_hub":
        await query.message.edit_text("📢 *Fellowship Announcements*", reply_markup=kb_admin_announcements(), parse_mode="Markdown")
        return True

    if data == "ann_type_general":
        StateRepository.set_stage(uid, "ADMIN_GENERAL_ANNOUNCEMENT")
        await query.message.edit_text("✏️ Enter announcement text to broadcast to all members now:")
        return True

    if data == "ann_type_scheduled":
        StateRepository.set_stage(uid, "ADMIN_ADD_ANNOUNCEMENT_TEXT")
        await query.message.edit_text(
            "⏰ *Schedule Announcement*\n\n"
            "1️⃣ Please type the announcement text to broadcast:\n\n"
            "_You will be prompted for the delivery time in the next step._",
            reply_markup=kb_back_btn("adm_ann_hub"),
            parse_mode="Markdown",
        )
        return True

    if data == "admin_view_announcements":
        anns = AnnouncementRepository.list_all_announcements()
        if not anns:
            await query.message.edit_text("No announcements recorded.", reply_markup=kb_back_btn("adm_ann_hub"))
            return True
        lines = ["📢 *Fellowship Announcements:*\n"]
        rows = []
        for a in anns[:6]:
            aid = a.get("aid", "?")
            repeat = a.get("repeat", "none")
            if repeat == "custom":
                repeat_label = f"every {a.get('repeat_days')} days"
            else:
                repeat_label = "once" if repeat in ("none", None) else repeat
            if a.get("repeat_time"):
                repeat_label += f" at {a['repeat_time']}"
            lines.append(
                f"• #{aid}: {a.get('text', '')[:50]}…\n"
                f"Start: {a.get('start')}\n"
                f"Repeat: {repeat_label}\n"
                f"Status: {'Active' if a.get('active', True) else 'Archived'}\n"
                f"Last sent: {a.get('last_sent', 'Not sent yet')}\n"
            )
            rows.append([InlineKeyboardButton(f"❌ Delete #{aid}", callback_data=f"adm_del_ann|{aid}")])
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="adm_ann_hub")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("adm_del_ann|"):
        aid = data.split("|")[1]
        AnnouncementRepository.delete_announcement(aid)
        await query.answer("Announcement deleted.", show_alert=True)
        await query.message.edit_text(f"✅ Announcement #{aid} deleted.", reply_markup=kb_back_btn("adm_ann_hub"))
        return True

    if data == "adm_media_hub":
        await query.message.edit_text("📸 *Programs & Media Gallery Management*", reply_markup=kb_admin_media(), parse_mode="Markdown")
        return True

    if data == "gallery_add_new_program":
        StateRepository.set_stage(uid, "GALLERY_ADD_PROGRAM")
        await query.message.edit_text("✍️ Enter the title of the new Fellowship Program (e.g. 'Annual Conference'):")
        return True

    if data == "gallery_upload":
        progs = ProgramRepository.list_programs()
        if not progs:
            await query.message.edit_text("📭 No programs created yet. Create one first.", reply_markup=kb_back_btn("adm_media_hub"))
            return True
        rows = [[InlineKeyboardButton(k.replace("_", " ").title(), callback_data=f"gallery_select_prog|{k}")] for k in progs]
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="adm_media_hub")])
        await query.message.edit_text("📸 Select Program to Upload Media To:", reply_markup=InlineKeyboardMarkup(rows))
        return True

    if data.startswith("gallery_select_prog|"):
        prog_key = data.split("|")[1]
        StateRepository.set_stage(uid, "GALLERY_UPLOAD_TITLE", {"program": prog_key})
        await query.message.edit_text(
            f"✍️ Enter event title for *{prog_key.replace('_', ' ').title()}* (e.g. 'Sunday Morning Worship'):",
            parse_mode="Markdown",
        )
        return True

    if data == "gallery_delete_media":
        progs = ProgramRepository.list_programs()
        if not progs:
            await query.message.edit_text("📭 No programs found.", reply_markup=kb_back_btn("adm_media_hub"))
            return True
        rows = [[InlineKeyboardButton(f"📂 {k.replace('_', ' ').title()}", callback_data=f"del_media_prog|{k}")] for k in progs]
        rows.append([InlineKeyboardButton("🔙 Back to Media Hub", callback_data="adm_media_hub")])
        await query.message.edit_text("🗑 *Select Program to Delete Media/Event From:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("del_media_prog|"):
        prog_key = data.split("|")[1]
        events = ProgramRepository.get_program(prog_key) or []
        if not events:
            await query.message.edit_text(f"📭 No events under *{prog_key.replace('_',' ').title()}*.", reply_markup=kb_back_btn("gallery_delete_media"), parse_mode="Markdown")
            return True
        rows = []
        for i, ev in enumerate(events):
            rows.append([InlineKeyboardButton(f"🗑 #{i+1} {ev.get('title')}", callback_data=f"confirm_del_event|{prog_key}|{i}")])
        rows.append([InlineKeyboardButton("🔙 Back", callback_data="gallery_delete_media")])
        await query.message.edit_text(f"🗑 *Select Event to Delete from {prog_key.replace('_',' ').title()}:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("confirm_del_event|"):
        parts = data.split("|")
        prog_key, idx = parts[1], int(parts[2])
        events = ProgramRepository.get_program(prog_key) or []
        ev_title = events[idx].get("title", f"Event #{idx+1}") if 0 <= idx < len(events) else f"Event #{idx+1}"
        rows = [
            [InlineKeyboardButton("⚠️ Yes, Delete Event", callback_data=f"delete_event|{prog_key}|{idx}")],
            [InlineKeyboardButton("❌ Cancel", callback_data=f"del_media_prog|{prog_key}")],
        ]
        await query.message.edit_text(
            f"⚠️ *Are you sure you want to delete event '{ev_title}' and its media?*",
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode="Markdown",
        )
        return True

    if data.startswith("delete_event|"):
        parts = data.split("|")
        prog_key, idx = parts[1], int(parts[2])
        ProgramRepository.delete_event(prog_key, idx)
        await query.answer("Event deleted.", show_alert=True)
        await _handle_admin_callbacks(update, context, uid, f"del_media_prog|{prog_key}")
        return True

    if data == "gallery_delete_program":
        progs = ProgramRepository.list_programs()
        if not progs:
            await query.message.edit_text("📭 No programs found to delete.", reply_markup=kb_back_btn("adm_media_hub"))
            return True
        rows = [[InlineKeyboardButton(f"❌ Delete '{k.replace('_', ' ').title()}'", callback_data=f"confirm_del_prog|{k}")] for k in progs]
        rows.append([InlineKeyboardButton("🔙 Back to Media Hub", callback_data="adm_media_hub")])
        await query.message.edit_text("❌ *Select Program to Delete Entirely:*", reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("confirm_del_prog|"):
        prog_key = data.split("|")[1]
        rows = [
            [InlineKeyboardButton("⚠️ Yes, Permanently Delete", callback_data=f"del_prog|{prog_key}")],
            [InlineKeyboardButton("❌ Cancel", callback_data="gallery_delete_program")],
        ]
        await query.message.edit_text(
            f"⚠️ *Delete Program '{prog_key.replace('_', ' ').title()}'?*\nThis will remove all associated events and gallery media records.",
            reply_markup=InlineKeyboardMarkup(rows),
            parse_mode="Markdown",
        )
        return True

    if data.startswith("del_prog|"):
        prog_key = data.split("|")[1]
        ProgramRepository.delete_program(prog_key)
        await query.answer("Program deleted.", show_alert=True)
        await _handle_admin_callbacks(update, context, uid, "gallery_delete_program")
        return True

    if data == "adm_user_hub":
        await query.message.edit_text("👤 *User & Access Management*", reply_markup=kb_admin_users(), parse_mode="Markdown")
        return True

    if data == "search_qualified_user":
        StateRepository.set_stage(uid, "SEARCH_QUALIFIED")
        await query.message.edit_text(
            "🔍 *Search Fellowship User*\n\nEnter the Telegram ID, full name, or @username of the member you want to find:\n\n_Type your search term below:_",
            reply_markup=kb_back_btn("adm_user_hub"),
            parse_mode="Markdown",
        )
        return True

    if data.startswith("view_all_users") or data.startswith("qual_page|"):
        page = int(data.split("|")[1]) if "|" in data else 0
        users, total = UserRepository.list_users(page=page, page_size=8)
        lines = [f"👥 *Registered Users* (Total: {total}, Page {page+1})\nTap to toggle gallery access:"]
        rows = []
        for u in users:
            u_id = u.get("user_id", "")
            is_q = UserRepository.is_qualified(u_id)
            status_icon = "✅" if is_q else "⭕"
            rows.append([
                InlineKeyboardButton(f"{status_icon} {u.get('name', 'User')} | {u_id}", callback_data=f"toggle_qualified|{u_id}|{page}")
            ])
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⏮ Prev", callback_data=f"qual_page|{page-1}"))
        if (page + 1) * 8 < total:
            nav.append(InlineKeyboardButton("⏭ Next", callback_data=f"qual_page|{page+1}"))
        if nav:
            rows.append(nav)
        rows.append([InlineKeyboardButton("🔙 Back to Users", callback_data="adm_user_hub")])
        await query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
        return True

    if data.startswith("toggle_qualified|"):
        parts = data.split("|")
        t_uid, page = parts[1], int(parts[2])
        if UserRepository.is_qualified(t_uid):
            UserRepository.unqualify_user(t_uid)
            await query.answer("Permission revoked.", show_alert=True)
        else:
            UserRepository.qualify_user(t_uid)
            await query.answer("Permission granted! 🎉", show_alert=True)
            # Notify user
            try:
                await context.bot.send_message(
                    chat_id=int(t_uid),
                    text="🎉 *Congratulations! You have been granted access to our Fellowship Programs & Media Gallery!* 📸\n\nType /start to view the new '📸 View Programs' button.",
                    parse_mode="Markdown",
                )
            except Exception:
                pass
        # Refresh page
        await _handle_admin_callbacks(update, context, uid, f"qual_page|{page}")
        return True

    if data == "add_qualified_manual":
        StateRepository.set_stage(uid, "ADD_QUALIFIED_MANUAL")
        await query.message.edit_text("➕ Enter user Telegram ID to grant gallery access:")
        return True

    if data == "adm_system_hub":
        await query.message.edit_text("⚙️ *System Settings & Diagnostics*", reply_markup=kb_admin_system(), parse_mode="Markdown")
        return True

    if data == "adm_sys_health":
        await show_system_health(update, context)
        return True

    if data == "adm_view_audit":
        logs = AuditRepository.list_recent_logs(10)
        if not logs:
            await query.message.edit_text("📜 *Audit Log Archive*\n\nNo administrative actions logged yet.", reply_markup=kb_back_btn("adm_system_hub"), parse_mode="Markdown")
            return True
        lines = ["📜 *Recent Administrative Audit Logs:*\n"]
        for l in logs:
            lines.append(f"• `{l.get('timestamp')}` | Admin `{l.get('admin_id')}`\n  *{l.get('action')}* -> {l.get('target', 'N/A')} ({l.get('details', '')})\n")
        await query.message.edit_text("\n".join(lines), reply_markup=kb_back_btn("adm_system_hub"), parse_mode="Markdown")
        return True

    return False

