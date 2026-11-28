"""
Smart Admin Dashboard handler for SIT CSF Fellowship Bot.
Implements the redesigned, comprehensive administrative management suite with RBAC and audit logging.
"""

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.config import config
from app.repositories.user_repository import UserRepository
from app.repositories.prayer_repository import PrayerRepository
from app.repositories.team_repository import TeamRepository
from app.repositories.announcement_repository import AnnouncementRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.bible_repository import BibleRepository
from app.repositories.worship_repository import WorshipRepository
from app.repositories.daily_verse_repository import DailyVerseRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.state_repository import StateRepository
from app.services.daily_verse_service import DailyVerseService
from app.utils.permissions import is_admin, is_super_admin
from app.utils.timezone import today_date_str, now_str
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

log = logging.getLogger(__name__)


async def show_admin_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Render main organized Admin Dashboard."""
    uid = str(update.effective_user.id)
    if not is_admin(uid):
        msg = "❌ Unauthorized. You do not possess administrator credentials."
        if update.callback_query:
            await update.callback_query.answer(msg, show_alert=True)
        else:
            await update.message.reply_text(msg)
        return

    text = (
        "🛠️ *SIT CSF Smart Admin Dashboard*\n\n"
        "Welcome to the fellowship management center. "
        "Select a module below to monitor statistics, manage devotional content, "
        "review ministry applications, or configure fellowship communication:"
    )
    markup = kb_admin_dashboard(is_super=is_super_admin(uid))

    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")


# ── Overview & Statistics ─────────────────────────────────────

async def show_admin_overview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Display live metrics and fellowship statistics."""
    total_users = UserRepository.count_users()
    qual_users = UserRepository.count_qualified()
    subs_users = len(UserRepository.get_subscribed_users())
    prayers_count = PrayerRepository.count_prayers()
    pending_teams = TeamRepository.count_pending()
    active_anns = AnnouncementRepository.count_active()
    programs_count = len(ProgramRepository.list_programs())

    today = today_date_str()
    stats = DailyVerseRepository.get_delivery_stats(today)

    lines = [
        "📊 *SIT CSF Fellowship Analytics & Overview*",
        f"🕒 _Generated: {now_str()}_",
        "",
        "👥 *Community Growth:*",
        f"• Total Registered Members: *{total_users}*",
        f"• Qualified Gallery Members: *{qual_users}*",
        f"• Daily Word Subscribers: *{subs_users}*",
        "",
        "🌅 *Today's Daily Word Delivery:*",
        f"• Successfully Delivered Today: *{stats['success']}*",
        f"• Failed / Blocked Deliveries: *{stats['failed'] + stats['blocked']}*",
        "",
        "🙏 *Ministry Operations:*",
        f"• Total Prayer Requests: *{prayers_count}*",
        f"• Pending Team Join Applications: *{pending_teams}*",
        f"• Active Announcements: *{active_anns}*",
        f"• Total Fellowship Programs: *{programs_count}*",
    ]

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Dashboard", callback_data="back_to_admin")]])
    await update.callback_query.message.edit_text("\n".join(lines), reply_markup=markup, parse_mode="Markdown")


# ── Bible & AI Submenu ────────────────────────────────────────

async def show_admin_bible_hub(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bible & AI management panel."""
    today = today_date_str()
    v = DailyVerseRepository.get_verse_for_date(today)
    status_str = f"✅ Scheduled ({v['reference']})" if v else "⏳ Not Yet Generated"

    text = (
        "📖 *Bible & AI Daily Word Management*\n\n"
        f"📅 Today's Date: `{today}`\n"
        f"Status: *{status_str}*\n"
        f"Manual Approval Mode: *{'Enabled 🔒' if config.AI_DAILY_APPROVAL_REQUIRED else 'Automated ⚡'}*\n\n"
        "Manage daily devotional scripture, preview reflections, or add mood passages:"
    )
    await update.callback_query.message.edit_text(text, reply_markup=kb_admin_bible_ai(), parse_mode="Markdown")


async def preview_daily_verse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Preview today's verse card as members will see it."""
    today = today_date_str()
    v = DailyVerseService.get_or_create_daily_verse(today)
    card = DailyVerseService.format_daily_message(v)

    buttons = [
        [InlineKeyboardButton("🎲 Re-generate Another Selection", callback_data="adm_generate_daily")],
        [InlineKeyboardButton("🔙 Back to Bible Hub", callback_data="adm_bible_hub")],
    ]
    await update.callback_query.message.edit_text(
        f"👀 *Preview of Today's Daily Word Card:*\n\n{card}",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def generate_fresh_daily_verse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate fresh daily verse selection."""
    today = today_date_str()
    v = DailyVerseService.generate_daily_verse(today)
    AuditRepository.log_action(str(update.effective_user.id), "GENERATE_DAILY_VERSE", today, v.get("reference", ""))
    await update.callback_query.answer("Fresh verse generated!", show_alert=True)
    await preview_daily_verse(update, context)


# ── Prayer Requests Review ────────────────────────────────────

async def show_admin_prayers_list(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 0):
    """List incoming prayer requests for administrators and prayer leaders."""
    prayers, total = PrayerRepository.list_prayers(page=page, page_size=6)
    if not prayers:
        await update.callback_query.message.edit_text(
            "📥 *Incoming Prayer Requests*\n\n📭 No prayer requests submitted yet.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="adm_prayer_hub")]]),
            parse_mode="Markdown",
        )
        return

    lines = [f"📥 *Incoming Prayer Requests* (Total: {total})\n"]
    rows = []
    for p in prayers:
        pid = p.get("pid", "?")
        name = p.get("name", "Member")
        cat = p.get("category", "General")
        status = p.get("status", "Received")
        rows.append([
            InlineKeyboardButton(f"#{pid} [{status}] {name} ({cat})", callback_data=f"adm_view_prayer|{pid}")
        ])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⏮ Prev", callback_data=f"adm_view_prayers|{page-1}"))
    if (page + 1) * 6 < total:
        nav.append(InlineKeyboardButton("⏭ Next", callback_data=f"adm_view_prayers|{page+1}"))
    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton("🔙 Back to Prayer Hub", callback_data="adm_prayer_hub")])
    await update.callback_query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")


async def view_single_prayer_detail(update: Update, context: ContextTypes.DEFAULT_TYPE, pid: str):
    """View details of a single prayer request."""
    p = PrayerRepository.get_prayer(pid)
    if not p:
        await update.callback_query.message.edit_text("Prayer request not found.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="adm_view_prayers|0")]]))
        return

    text = (
        f"🙏 *Prayer Request #{pid}*\n\n"
        f"👤 Name: {p.get('name', 'Anonymous')}\n"
        f"📞 Phone: {p.get('phone', 'N/A')}\n"
        f"📩 Telegram: @{p.get('username', 'Unknown')}\n"
        f"🏷️ Category: {p.get('category', 'Personal')}\n"
        f"📌 Status: *{p.get('status', 'Received')}*\n"
        f"🕒 Submitted: {p.get('time', '')}\n\n"
        f"📜 *Request:*\n_{p.get('text', '')}_\n\n"
        f"💬 Response: {p.get('response') or 'None yet'}\n"
        f"📝 Internal Notes: {p.get('notes') or 'None'}"
    )

    buttons = [
        [InlineKeyboardButton("🙏 Mark: Praying", callback_data=f"adm_set_prayer_st|{pid}|Praying"),
         InlineKeyboardButton("✅ Mark: Answered", callback_data=f"adm_set_prayer_st|{pid}|Answered")],
        [InlineKeyboardButton("💬 Send Response to Member", callback_data=f"adm_resp_prayer|{pid}")],
        [InlineKeyboardButton("🗑 Delete Request", callback_data=f"adm_del_prayer|{pid}")],
        [InlineKeyboardButton("🔙 Back to List", callback_data="adm_view_prayers|0")],
    ]
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")


# ── System Diagnostics ────────────────────────────────────────

async def show_system_health(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Display system diagnostics and health report."""
    db_ok = True
    try:
        UserRepository.count_users()
    except Exception:
        db_ok = False

    ai_configured = bool(config.AI_API_KEY and config.AI_API_KEY != "your_ai_api_key_here")
    cloudinary_configured = bool(config.CLOUD_NAME and config.CLOUD_API_KEY and config.CLOUD_API_SECRET)

    text = (
        "🩺 *SIT CSF Bot Health & System Diagnostics*\n\n"
        f"• Bot Core: ✅ Operational (Webhook Mode)\n"
        f"• MongoDB Connection: {'✅ Healthy' if db_ok else '❌ Error'}\n"
        f"• AI Provider: `{config.AI_PROVIDER}` ({'✅ API Key Loaded' if ai_configured else '⚠️ Rule Fallback Active'})\n"
        f"• Cloudinary Media: {'✅ Configured' if cloudinary_configured else '⚠️ Missing Credentials'}\n"
        f"• Default Timezone: `{config.DEFAULT_TZ}`\n"
        f"• Super Admin ID: `{config.SUPER_ADMIN_ID}`\n"
        f"• Active Admin Count: *{len(config.ADMIN_IDS)}*\n"
    )
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to System Hub", callback_data="adm_system_hub")]])
    await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")

