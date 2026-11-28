"""
Admin keyboards and control panels for SIT CSF Fellowship Bot.
Implements the organized Smart Admin Dashboard architecture with sub-sections and RBAC.
"""

from typing import List, Optional
from telegram import InlineKeyboardMarkup, InlineKeyboardButton


def kb_admin_dashboard(is_super: bool = False) -> InlineKeyboardMarkup:
    """Main organized Admin Dashboard hub."""
    buttons = [
        [InlineKeyboardButton("📊 Overview & Statistics", callback_data="adm_overview")],
        [InlineKeyboardButton("📖 Bible & AI Daily Word", callback_data="adm_bible_hub"),
         InlineKeyboardButton("🙏 Prayer Management",     callback_data="adm_prayer_hub")],
        [InlineKeyboardButton("🎵 Worship Management",     callback_data="adm_worship_hub"),
         InlineKeyboardButton("👥 Community & Teams",      callback_data="adm_team_hub")],
        [InlineKeyboardButton("📢 Announcements",          callback_data="adm_ann_hub"),
         InlineKeyboardButton("📸 Programs & Media",       callback_data="adm_media_hub")],
        [InlineKeyboardButton("👤 User Management",        callback_data="adm_user_hub"),
         InlineKeyboardButton("⚙️ System Settings",        callback_data="adm_system_hub")],
        [InlineKeyboardButton("🔙 Back to Main Menu",      callback_data="back_to_main")],
    ]
    return InlineKeyboardMarkup(buttons)


def kb_admin_bible_ai() -> InlineKeyboardMarkup:
    """Bible & AI Management sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌅 Preview Today's Daily Word",  callback_data="adm_preview_daily")],
        [InlineKeyboardButton("🎲 Generate Fresh Daily Word",  callback_data="adm_generate_daily")],
        [InlineKeyboardButton("⚙️ Toggle Manual Approval Mode", callback_data="adm_toggle_approval")],
        [InlineKeyboardButton("➕ Add Bible Verse (Mood)",       callback_data="admin_add_bible")],
        [InlineKeyboardButton("📂 View Mood Verses",           callback_data="admin_view_moods")],
        [InlineKeyboardButton("📜 Past Daily Words Archive",   callback_data="adm_past_daily|0")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard",    callback_data="back_to_admin")],
    ])


def kb_admin_prayer() -> InlineKeyboardMarkup:
    """Prayer Management sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📥 View Incoming Prayer Requests", callback_data="adm_view_prayers|0")],
        [InlineKeyboardButton("🏷️ Filter by Category",            callback_data="adm_filter_prayer_cat")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard",       callback_data="back_to_admin")],
    ])


def kb_admin_worship() -> InlineKeyboardMarkup:
    """Worship Management sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Add Worship Song",       callback_data="admin_add_worship")],
        [InlineKeyboardButton("📂 Browse All Songs",        callback_data="admin_view_worship")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard", callback_data="back_to_admin")],
    ])


def kb_admin_community() -> InlineKeyboardMarkup:
    """Community & Teams sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 View Team Join Requests", callback_data="admin_view_team_requests")],
        [InlineKeyboardButton("📞 View Contact Requests",   callback_data="admin_contact_menu")],
        [InlineKeyboardButton("💬 View Member Comments",    callback_data="adm_view_comments")],
        [InlineKeyboardButton("🎁 Surprise Management",     callback_data="admin_surprise_menu")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard", callback_data="back_to_admin")],
    ])


def kb_admin_announcements() -> InlineKeyboardMarkup:
    """Announcements sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Send Immediate Broadcast", callback_data="ann_type_general")],
        [InlineKeyboardButton("⏰ Schedule New Announcement", callback_data="ann_type_scheduled")],
        [InlineKeyboardButton("📋 View Active Announcements", callback_data="admin_view_announcements")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard",   callback_data="back_to_admin")],
    ])


def kb_admin_media() -> InlineKeyboardMarkup:
    """Programs & Media Gallery sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📤 Upload Media (Cloudinary)", callback_data="gallery_upload")],
        [InlineKeyboardButton("➕ Add New Program",           callback_data="gallery_add_new_program")],
        [InlineKeyboardButton("🗑 Delete Event / Media",      callback_data="gallery_delete_media")],
        [InlineKeyboardButton("❌ Delete Program",            callback_data="gallery_delete_program")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard",   callback_data="back_to_admin")],
    ])


def kb_admin_users() -> InlineKeyboardMarkup:
    """User Management sub-menu."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 View All Users & Permissions", callback_data="view_all_users")],
        [InlineKeyboardButton("🔍 Search User by Name/ID",       callback_data="search_qualified_user")],
        [InlineKeyboardButton("➕ Grant Permission Manually",     callback_data="add_qualified_manual")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard",      callback_data="back_to_admin")],
    ])


def kb_admin_system() -> InlineKeyboardMarkup:
    """System settings and health diagnostics."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🩺 Bot & DB Health Status", callback_data="adm_sys_health")],
        [InlineKeyboardButton("📜 View Audit Logs",        callback_data="adm_view_audit")],
        [InlineKeyboardButton("🔙 Back to Admin Dashboard",callback_data="back_to_admin")],
    ])


def kb_confirm_action(confirm_cb: str, cancel_cb: str = "back_to_admin") -> InlineKeyboardMarkup:
    """Generic confirmation keyboard."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Yes, Confirm", callback_data=confirm_cb),
            InlineKeyboardButton("❌ Cancel",       callback_data=cancel_cb),
        ]
    ])

