"""
Programs & Media Gallery handler for SIT CSF Fellowship Bot.
Accessible to qualified members and administrators.
"""

import asyncio
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.repositories.program_repository import ProgramRepository
from app.repositories.user_repository import UserRepository
from app.utils.permissions import is_admin
from app.keyboards.user_keyboards import kb_back_btn, kb_main_menu
from app.constants import GALLERY_PAGE_SIZE

log = logging.getLogger(__name__)


def _can_view_gallery(user_id: str) -> bool:
    return UserRepository.is_qualified(user_id) or is_admin(user_id)


async def show_programs_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List available programs for qualified users."""
    uid = str(update.effective_user.id)
    if not _can_view_gallery(uid):
        msg = (
            "🔒 *Restricted Access*\n\n"
            "Our Fellowship Media Gallery is reserved for approved fellowship members.\n"
            "Please contact an administrator or tap '📞 Contact Leaders' to request access."
        )
        if update.callback_query:
            await update.callback_query.message.edit_text(msg, reply_markup=kb_back_btn("back_to_main"), parse_mode="Markdown")
        else:
            await update.message.reply_text(msg, parse_mode="Markdown")
        return

    programs = ProgramRepository.list_programs()
    if not programs:
        msg = "📸 *Fellowship Media Gallery*\n\n📭 No programs have been uploaded yet."
        if update.callback_query:
            await update.callback_query.message.edit_text(msg, reply_markup=kb_back_btn("back_to_main"), parse_mode="Markdown")
        else:
            await update.message.reply_text(msg, parse_mode="Markdown")
        return

    rows = []
    for k in programs:
        label = k.replace("_", " ").title()
        rows.append([InlineKeyboardButton(f"📸 {label}", callback_data=f"open_prog|{k}")])
    rows.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")])

    text = "📸 *SIT CSF Fellowship Programs & Gallery* ✨\n\nChoose a program to view events and media:"
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")


async def view_program_events(update: Update, context: ContextTypes.DEFAULT_TYPE, prog_key: str):
    """View events within a selected program."""
    uid = str(update.callback_query.from_user.id)
    if not _can_view_gallery(uid):
        await update.callback_query.message.edit_text(
            "🔒 This gallery is available to approved fellowship members only.",
            reply_markup=kb_back_btn("back_to_main"),
        )
        return

    events = ProgramRepository.get_program(prog_key) or []
    prog_title = prog_key.replace("_", " ").title()

    if not events:
        await update.callback_query.message.edit_text(
            f"📅 {prog_title}\n\n📭 No events recorded under this program yet.",
            reply_markup=kb_back_btn("menu_programs_list"),
        )
        return

    rows = []
    for i, ev in enumerate(events):
        title = ev.get("title", f"Event #{i+1}")
        rows.append([InlineKeyboardButton(f"🗓️ {title}", callback_data=f"view_ev|{prog_key}|{i}")])
    rows.append([InlineKeyboardButton("🔙 Back to Programs", callback_data="menu_programs_list")])

    await update.callback_query.message.edit_text(
        f"📅 Events in {prog_title}:\nSelect an event to view photos and videos:",
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def send_event_media_page(
    query,
    prog_key: str,
    ev_idx: int,
    page_idx: int,
    bot
):
    """Send paginated photos/videos for a specific program event."""
    uid = str(query.from_user.id)
    if not _can_view_gallery(uid):
        await query.message.reply_text(
            "🔒 This gallery is available to approved fellowship members only.",
            reply_markup=kb_back_btn("back_to_main"),
        )
        return

    events = ProgramRepository.get_program(prog_key) or []
    if ev_idx < 0 or ev_idx >= len(events):
        await query.message.edit_text("Event not found.", reply_markup=kb_back_btn("menu_programs_list"))
        return

    event = events[ev_idx]
    media_list = event.get("media", [])
    if not media_list:
        await query.message.edit_text("📭 No media attached to this event yet.", reply_markup=kb_back_btn("menu_programs_list"))
        return

    total = len(media_list)
    start = page_idx * GALLERY_PAGE_SIZE
    end = min(start + GALLERY_PAGE_SIZE, total)

    nav = []
    if page_idx > 0:
        nav.append(InlineKeyboardButton("⏮ Prev", callback_data=f"gal_page|{prog_key}|{ev_idx}|{page_idx-1}"))
    if end < total:
        nav.append(InlineKeyboardButton("⏭ Next", callback_data=f"gal_page|{prog_key}|{ev_idx}|{page_idx+1}"))
    nav_rows = [nav] if nav else []
    nav_rows.append([InlineKeyboardButton("🔙 Back to Programs", callback_data="menu_programs_list")])
    nav_markup = InlineKeyboardMarkup(nav_rows)

    title = event.get("title", "Event")
    prog_title = prog_key.replace("_", " ").title()

    for i, m in enumerate(media_list[start:end]):
        caption = f"📸 {title}\nProgram: {prog_title}\n\n({start+i+1}/{total})"
        is_last = (i == end - start - 1)
        item_markup = nav_markup if is_last else None
        try:
            if m.get("type") == "photo":
                await query.message.reply_photo(photo=m["url"], caption=caption, reply_markup=item_markup)
            elif m.get("type") == "video":
                await query.message.reply_video(video=m["url"], caption=caption, reply_markup=item_markup)
        except Exception as e:
            log.error("Failed to send gallery media for program %s, event %s: %s", prog_key, ev_idx, e)
            await query.message.reply_text(
                "⚠️ This photo or video could not be loaded right now. Please try again later.",
                reply_markup=kb_back_btn("menu_programs_list"),
            )
        await asyncio.sleep(0.2)

