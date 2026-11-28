"""
User keyboards and navigation menus for SIT CSF Fellowship Bot.
Provides elegant, modern layout with clear hierarchy and consistent navigation.
"""

from typing import List, Optional
from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton
from app.services.i18n_service import I18nService


def kb_main_menu(
    is_admin: bool = False,
    is_qual: bool = False,
    language: str = "English"
) -> ReplyKeyboardMarkup:
    """Main menu keyboard with all fellowship features."""
    t = lambda k: I18nService.get_text(k, language)

    buttons = [
        [t("menu_bible"),         "✨ Surprise Me"],
        [t("menu_worship"),       t("menu_prayer")],
        [t("menu_spiritual"),     t("menu_ai_chat")],
        [t("menu_teams"),         "💬 Comments & Suggestions"],
        [t("menu_announcements"), t("menu_contact")],
        [t("menu_support"),       t("menu_profile")],
    ]

    if is_qual or is_admin:
        buttons.append([t("menu_programs")])

    if is_admin:
        buttons.append([t("menu_admin")])

    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)


def kb_spiritual_growth() -> InlineKeyboardMarkup:
    """Spiritual growth options."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Today's Daily Word", callback_data="sp_today_word")],
        [InlineKeyboardButton("📚 Bible Reading Plans", callback_data="sp_reading_plans")],
        [InlineKeyboardButton("📝 My Prayer Journal", callback_data="sp_prayer_journal")],
        [InlineKeyboardButton("✨ Surprise Encouragement", callback_data="user_surprise_me")],
        [InlineKeyboardButton("📜 Previous Daily Words Archive", callback_data="sp_past_words|0")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")],
    ])


def kb_comment_mode() -> InlineKeyboardMarkup:
    """Choose submission mode for comments and suggestions."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👤 Submit with My Profile", callback_data="comment_mode|named")],
        [InlineKeyboardButton("🕵️ Submit Anonymously", callback_data="comment_mode|anon")],
        [InlineKeyboardButton("❌ Cancel", callback_data="back_to_main")],
    ])


def kb_prayer_categories() -> InlineKeyboardMarkup:
    """Category selector for prayer requests."""
    cats = [
        "Personal", "Family", "Health", "Education & Exams",
        "Spiritual Growth", "Thanksgiving", "Fellowship", "Other"
    ]
    rows = []
    for i in range(0, len(cats), 2):
        pair = cats[i:i+2]
        rows.append([
            InlineKeyboardButton(c, callback_data=f"prayer_cat|{c}") for c in pair
        ])
    rows.append([InlineKeyboardButton("❌ Cancel", callback_data="back_to_main")])
    return InlineKeyboardMarkup(rows)


def kb_prayer_privacy() -> InlineKeyboardMarkup:
    """Select open or confidential prayer."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🤝 Share with Prayer Team", callback_data="prayer_priv|open")],
        [InlineKeyboardButton("🔒 Confidential (Leaders Only)", callback_data="prayer_priv|private")],
        [InlineKeyboardButton("❌ Cancel", callback_data="back_to_main")],
    ])


def kb_worship_menu() -> InlineKeyboardMarkup:
    """Worship hub menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📂 Browse by Category", callback_data="worship_browse_cats")],
        [InlineKeyboardButton("🔍 Search Songs", callback_data="worship_search_prompt")],
        [InlineKeyboardButton("✨ Song Recommendation", callback_data="worship_recommend")],
        [InlineKeyboardButton("⭐ My Saved Favorites", callback_data="worship_my_favorites")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")],
    ])


def kb_worship_categories(categories: List[str]) -> InlineKeyboardMarkup:
    """Worship category buttons."""
    rows = []
    for i in range(0, len(categories), 2):
        pair = categories[i:i+2]
        rows.append([
            InlineKeyboardButton(f"🎶 {c}", callback_data=f"worship_cat|{c}") for c in pair
        ])
    rows.append([InlineKeyboardButton("🔙 Back", callback_data="menu_worship_hub")])
    return InlineKeyboardMarkup(rows)


def kb_teams_list(teams: dict) -> InlineKeyboardMarkup:
    """List available fellowship teams."""
    rows = []
    for team_name, info in teams.items():
        title = info.get("title", team_name)
        rows.append([InlineKeyboardButton(title, callback_data=f"view_team|{team_name}")])
    rows.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")])
    return InlineKeyboardMarkup(rows)


def kb_team_details(team_name: str) -> InlineKeyboardMarkup:
    """Options when viewing a specific team."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"✍️ Apply to Join {team_name} Team", callback_data=f"apply_team|{team_name}")],
        [InlineKeyboardButton("🔙 Back to Teams", callback_data="menu_teams_list")],
    ])


def kb_profile_settings() -> InlineKeyboardMarkup:
    """User profile and settings menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Edit Name", callback_data="prof_edit_name"),
         InlineKeyboardButton("📞 Update Phone", callback_data="prof_edit_phone")],
        [InlineKeyboardButton("⏰ Delivery Time", callback_data="prof_set_time"),
         InlineKeyboardButton("🌍 Set Timezone", callback_data="prof_set_tz")],
        [InlineKeyboardButton("🌐 Language / ቋንቋ", callback_data="prof_set_lang"),
         InlineKeyboardButton("🔔 Toggle Notifications", callback_data="prof_toggle_notifs")],
        [InlineKeyboardButton("📜 My Prayer History", callback_data="prof_my_prayers"),
         InlineKeyboardButton("👥 My Applications", callback_data="prof_my_apps")],
        [InlineKeyboardButton("🗑️ Clear AI Chat History", callback_data="prof_clear_ai")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main")],
    ])


def kb_timezone_selection() -> InlineKeyboardMarkup:
    """Timezone picker for user settings."""
    timezones = [
        ("🇪🇹 East Africa (Addis Ababa)", "Africa/Addis_Ababa"),
        ("🌍 UTC / GMT", "UTC"),
        ("🇺🇸 US Eastern (New York)", "America/New_York"),
        ("🇬🇧 Europe (London)", "Europe/London"),
        ("🇦🇪 Gulf Standard (Dubai)", "Asia/Dubai"),
    ]
    rows = [[InlineKeyboardButton(label, callback_data=f"set_tz|{tz}")] for label, tz in timezones]
    rows.append([InlineKeyboardButton("🔙 Back to Profile", callback_data="menu_profile_hub")])
    return InlineKeyboardMarkup(rows)


def kb_language_selection() -> InlineKeyboardMarkup:
    """Select bot interface language."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🇬🇧 English", callback_data="set_lang|English")],
        [InlineKeyboardButton("🇪🇹 አማርኛ (Amharic)", callback_data="set_lang|Amharic")],
        [InlineKeyboardButton("🌳 Afaan Oromoo", callback_data="set_lang|Afaan Oromoo")],
        [InlineKeyboardButton("🔙 Back", callback_data="menu_profile_hub")],
    ])


def kb_support_options() -> ReplyKeyboardMarkup:
    """Giving and support payment methods."""
    buttons = [
        ["💳 Donate Online", "🏦 Bank Transfer"],
        ["📱 Telebirr", "🙏 I Have Supported"],
        ["🔙 Back"],
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)


def kb_back_btn(callback_data: str = "back_to_main") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data=callback_data)]])
