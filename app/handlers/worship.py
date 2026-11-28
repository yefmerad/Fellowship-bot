"""
Worship Sanctuary handler for SIT CSF Fellowship Bot.
"""

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from app.services.worship_service import WorshipService
from app.repositories.state_repository import StateRepository
from app.keyboards.user_keyboards import kb_worship_menu, kb_worship_categories, kb_back_btn
from app.utils.formatting import format_worship_card


async def show_worship_hub(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show the main worship sanctuary menu."""
    text = (
        "🎵 *SIT CSF Worship Sanctuary*\n\n"
        "_'Sing to the LORD a new song, for he has done marvelous things!' — Psalm 98:1_\n\n"
        "Enter into an atmosphere of praise, thanksgiving, and heartfelt worship. "
        "Explore fellowship songs, discover curated playlists, or search for your favorites:"
    )
    markup = kb_worship_menu()
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")


async def show_worship_categories_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show categories to browse."""
    cats = WorshipService.get_categories()
    markup = kb_worship_categories(cats)
    text = "📂 *Select a Worship Category:*"
    await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")


async def show_songs_in_category_view(update: Update, context: ContextTypes.DEFAULT_TYPE, category: str):
    """List songs within the chosen category."""
    uid = str(update.effective_user.id)
    songs = WorshipService.get_songs_in_category(category)

    if not songs:
        await update.callback_query.message.edit_text(
            f"🎶 *Category: {category}*\n\nNo songs currently added to this category.",
            reply_markup=kb_back_btn("worship_browse_cats"),
            parse_mode="Markdown",
        )
        return

    lines = [f"🎶 *Worship Songs in {category}:*\n"]
    rows = []
    for i, s in enumerate(songs[:8]):
        lines.append(f"{i+1}. *{s.get('title', 'Untitled')}*\n🔗 {s.get('link', '')}\n")
        # Quick favorite button
        rows.append([
            InlineKeyboardButton(f"⭐ Save #{i+1} to Favorites", callback_data=f"worship_fav|{category}|{i}")
        ])

    rows.append([InlineKeyboardButton("🔙 Back to Categories", callback_data="worship_browse_cats")])
    await update.callback_query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")


async def handle_song_recommendation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Provide a song recommendation."""
    rec = WorshipService.get_recommendation()
    if not rec:
        await update.callback_query.message.edit_text(
            "🎵 No songs in the library to recommend yet.",
            reply_markup=kb_back_btn("menu_worship_hub")
        )
        return

    card = format_worship_card(rec)
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Another Recommendation", callback_data="worship_recommend")],
        [InlineKeyboardButton("⭐ Save to Favorites", callback_data=f"worship_fav_rec|{rec.get('title', '')}")],
        [InlineKeyboardButton("🔙 Back to Worship Hub", callback_data="menu_worship_hub")],
    ])
    await update.callback_query.message.edit_text(
        f"✨ *Recommended for Your Worship Today:*\n\n{card}",
        reply_markup=markup,
        parse_mode="Markdown",
    )


async def show_user_favorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user's saved favorite songs."""
    uid = str(update.effective_user.id)
    favs = WorshipService.get_favorites(uid)

    if not favs:
        await update.callback_query.message.edit_text(
            "⭐ *My Saved Favorites*\n\nYou haven't bookmarked any favorite songs yet.",
            reply_markup=kb_back_btn("menu_worship_hub"),
            parse_mode="Markdown",
        )
        return

    lines = ["⭐ *My Saved Favorites:*\n"]
    rows = []
    for i, f in enumerate(favs[:8]):
        lines.append(f"{i+1}. *{f.get('title', '')}*\n🔗 {f.get('link', '')}\n")
        rows.append([
            InlineKeyboardButton(f"❌ Remove #{i+1}", callback_data=f"worship_unfav|{f.get('title', '')}")
        ])

    rows.append([InlineKeyboardButton("🔙 Back to Worship Hub", callback_data="menu_worship_hub")])
    await update.callback_query.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(rows), parse_mode="Markdown")

