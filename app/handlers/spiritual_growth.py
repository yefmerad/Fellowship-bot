"""
Spiritual Growth handler for SIT CSF Fellowship Bot.
Includes structured Bible reading plans, personal prayer journal, and past verses archive.
"""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.services.reading_plan_service import ReadingPlanService
from app.services.daily_verse_service import DailyVerseService
from app.repositories.daily_verse_repository import DailyVerseRepository
from app.repositories.prayer_repository import PrayerRepository
from app.repositories.state_repository import StateRepository
from app.keyboards.user_keyboards import kb_spiritual_growth, kb_back_btn


async def show_spiritual_growth_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Display the Spiritual Growth hub."""
    text = (
        "🌿 *My Spiritual Growth*\n\n"
        "Welcome to your personal spiritual journey in Christ. "
        "Here you can deepen your roots in God's Word, track your daily Bible reading, "
        "and keep a private journal of your prayers and testimonies.\n\n"
        "👇 *Select an area to explore:*"
    )
    markup = kb_spiritual_growth()
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")


# ── Reading Plans ─────────────────────────────────────────────

async def show_reading_plans(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List available Bible reading plans."""
    uid = str(update.effective_user.id)
    plans = ReadingPlanService.list_available_plans()
    rows = []

    for p in plans:
        prog = ReadingPlanService.get_user_progress_overview(uid, p["id"])
        pct = prog.get("percentage", 0) if prog else 0
        status_label = f" ({pct}%)" if pct > 0 else ""
        rows.append([
            InlineKeyboardButton(f"{p['title']}{status_label}", callback_data=f"rp_view|{p['id']}")
        ])

    rows.append([InlineKeyboardButton("🔙 Back to Spiritual Growth", callback_data="menu_spiritual_hub")])
    text = (
        "📚 *Structured Bible Reading Plans*\n\n"
        "Consistent time in the scriptures transforms our thinking and strengthens our faith. "
        "Choose a plan below to read, track your progress, and grow day by day:"
    )
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")


async def view_reading_plan_detail(update: Update, context: ContextTypes.DEFAULT_TYPE, plan_id: str):
    """Show details and progress of a reading plan."""
    uid = str(update.effective_user.id)
    overview = ReadingPlanService.get_user_progress_overview(uid, plan_id)
    if not overview:
        await update.callback_query.message.edit_text("Plan not found.", reply_markup=kb_back_btn("sp_reading_plans"))
        return

    plan = overview["plan"]
    completed_days = overview["completed_days"]
    next_day = overview["next_day"]
    pct = overview["percentage"]
    next_reading = overview.get("next_reading")

    msg = [
        f"📖 *{plan['title']}*",
        f"_{plan['description']}_",
        "",
        f"📊 *Your Progress:* {pct}% ({len(completed_days)}/{plan['duration_days']} days completed)",
        f"📈 [{'█' * (pct // 10)}{'░' * (10 - pct // 10)}]",
    ]

    buttons = []
    if overview["is_completed"]:
        msg.extend(["", "🎉 *Congratulations! You have completed this reading plan!*"])
        buttons.append([InlineKeyboardButton("🔄 Restart Plan", callback_data=f"rp_restart|{plan_id}")])
    else:
        if next_reading:
            msg.extend([
                "",
                f"✨ *Today's Reading (Day {next_day}):*",
                f"📜 Passage: *{next_reading['passage']}*",
                f"🎯 Focus: _{next_reading['focus']}_",
            ])
            buttons.append([
                InlineKeyboardButton(f"✅ Mark Day {next_day} Complete", callback_data=f"rp_done|{plan_id}|{next_day}")
            ])

    buttons.append([InlineKeyboardButton("🔙 Back to Plans", callback_data="sp_reading_plans")])
    await update.callback_query.message.edit_text("\n".join(msg), reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")


# ── Prayer Journal ────────────────────────────────────────────

async def show_prayer_journal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View personal prayer journal entries."""
    uid = str(update.effective_user.id)
    entries = PrayerRepository.get_user_journal(uid)

    lines = ["📝 *My Private Prayer Journal*\n"]
    if not entries:
        lines.append("You have not recorded any private prayers yet. Writing your prayers helps you remember God's faithfulness!")
    else:
        for i, e in enumerate(entries[:5]):
            status = "🙌 Answered!" if e.get("is_answered") else "⏳ In Prayer"
            lines.append(f"*{i+1}. {e.get('title', 'Prayer')}* [{status}]\n_{e.get('text', '')}_\n🕒 {e.get('created_at', '')[:10]}\n")

    buttons = [
        [InlineKeyboardButton("➕ Add New Prayer Entry", callback_data="pj_add_prompt")],
        [InlineKeyboardButton("🔙 Back to Spiritual Growth", callback_data="menu_spiritual_hub")],
    ]
    await update.callback_query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")


# ── Past Daily Words Archive ──────────────────────────────────

async def show_past_words_archive(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 0):
    """Browse archive of past daily verses."""
    per_page = 5
    verses = DailyVerseRepository.list_past_verses(limit=30)
    total = len(verses)
    start = page * per_page
    end = min(start + per_page, total)

    if not verses:
        await update.callback_query.message.edit_text(
            "📜 *Past Daily Words Archive*\n\nNo past verses recorded yet.",
            reply_markup=kb_back_btn("menu_spiritual_hub"),
            parse_mode="Markdown",
        )
        return

    lines = [f"📜 *Past Daily Words Archive* (Page {page+1})\n"]
    for v in verses[start:end]:
        lines.append(f"📅 *{v.get('date', '')}* — 📖 *{v.get('reference', '')}*")
        lines.append(f'"{v.get("verse_text", "")[:90]}…"\n')

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"sp_past_words|{page-1}"))
    if end < total:
        nav.append(InlineKeyboardButton("➡️ Next", callback_data=f"sp_past_words|{page+1}"))

    rows = []
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("🔙 Back", callback_data="menu_spiritual_hub")])

    await update.callback_query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")

