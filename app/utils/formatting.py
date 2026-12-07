"""
Formatting utilities for SIT CSF Fellowship Bot.
Provides elegant, consistent typography and message card structures.
"""

from typing import Any, Dict, List
from app.constants import FELLOWSHIP_NAME, FELLOWSHIP_FULL_NAME


def format_daily_verse_card(
    reference: str,
    verse_text: str,
    translation: str = "WEB",
    theme: str = "Spiritual Encouragement",
    title: str = "Today's Word",
    reflection: str = "",
    question: str = "",
    prayer: str = "",
) -> str:
    """
    Format a premium Christian daily devotional message card
    according to specification.
    """
    lines = [
        "🌅 *GOOD MORNING, FELLOWSHIP FAMILY!*",
        f"_{FELLOWSHIP_FULL_NAME}_",
        "",
        f"✨ *{title.upper()}*",
        f"🏷️ *Theme:* _{theme}_",
        "",
        f"📖 *{reference}* `({translation})`",
        f'"{verse_text.strip()}"',
    ]

    if reflection:
        lines.extend([
            "",
            "🌿 *TODAY'S REFLECTION*",
            reflection.strip(),
        ])

    if question:
        lines.extend([
            "",
            "💭 *THINK ABOUT IT*",
            question.strip(),
        ])

    if prayer:
        lines.extend([
            "",
            "🙏 *SHORT PRAYER*",
            f"_{prayer.strip()}_",
        ])

    lines.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        "May God's Word guide your day. ❤️",
    ])

    return "\n".join(lines)


def format_welcome_message(name: str) -> str:
    """Format an engaging, personal onboarding welcome message."""
    return (
        f"🌿 *Welcome to {FELLOWSHIP_NAME}, {name}!*\n"
        f"_{FELLOWSHIP_FULL_NAME}_\n\n"
        "Grace, mercy, and peace from God our Father and Christ Jesus our Lord. 🙏\n\n"
        "We are thrilled to welcome you to our digital fellowship home. "
        "Here you can grow spiritually, connect with fellowship brethren, "
        "and receive daily nourishment from God's Word.\n\n"
        "✨ *Highlights for You:*\n"
        "• 🌅 *Daily Bible Verse* — Verified scripture delivered every morning\n"
        "• 🤖 *AI Fellowship Assistant* — Fellowship information, community guidance & prayer\n"
        "• 🌿 *Spiritual Growth* — Structured Bible reading plans & prayer journal\n"
        "• 🙏 *Prayer Center* — Submit requests to our faithful intercessors\n"
        "• 🎵 *Worship Sanctuary* — Inspiring songs, lyrics, and playlists\n"
        "• 👥 *Fellowship Teams* — Join Worship, Media, Prayer, Ushering, & Evangelism\n"
        "• 📸 *Programs & Events* — Relive memorable fellowship moments\n\n"
        "💡 *Tip:* You can type anything directly in the chat to speak with our AI Assistant!\n\n"
        "👇 *Choose an option below to begin:*"
    )


def format_prayer_card(prayer: Dict[str, Any], show_user_info: bool = False) -> str:
    """Format a prayer request message card."""
    pid = prayer.get("pid", "?")
    category = prayer.get("category", "General")
    time_str = prayer.get("time", "")[:16]
    status = prayer.get("status", "Received")
    is_private = prayer.get("is_private", False)

    status_emoji = {
        "Received": "📥",
        "Praying": "🙏",
        "Completed": "✅",
        "Answered": "🙌",
    }.get(status, "📌")

    lines = [
        f"🙏 *Prayer Request #{pid}*",
        f"🏷️ *Category:* {category}",
        f"{status_emoji} *Status:* {status}",
        f"🔒 *Privacy:* {'Confidential (Prayer Team Only)' if is_private else 'Open'}",
        f"🕒 *Submitted:* {time_str}",
    ]

    if show_user_info:
        name = prayer.get("name", "Anonymous")
        phone = prayer.get("phone", "N/A")
        uname = prayer.get("username", "")
        uname_str = f" (@{uname})" if uname and uname != "Unknown" else ""
        lines.append(f"👤 *Member:* {name}{uname_str}")
        if phone and phone != "N/A":
            lines.append(f"📞 *Phone:* {phone}")

    lines.extend([
        "",
        "📜 *Request:*",
        f"_{prayer.get('text', '')}_",
    ])

    if prayer.get("response"):
        lines.extend([
            "",
            "💬 *Prayer Team Response:*",
            prayer["response"],
        ])

    return "\n".join(lines)


def format_worship_card(song: Dict[str, Any]) -> str:
    """Format a worship song message card."""
    title = song.get("title", "Untitled Song")
    link = song.get("link", "")
    description = song.get("text") or song.get("description", "")
    category = song.get("category") or song.get("mood", "Worship")

    lines = [
        f"🎶 *{title}*",
        f"🏷️ *Category:* {category}",
    ]
    if link:
        lines.append(f"🔗 *Listen / Watch:* {link}")
    if description:
        lines.extend(["", f"_{description}_"])

    return "\n".join(lines)


def format_announcement_card(ann: Dict[str, Any]) -> str:
    """Format an announcement card."""
    aid = ann.get("aid", "?")
    category = ann.get("category", "General")
    priority = ann.get("priority", "Normal")
    priority_emoji = "🚨" if priority == "Urgent" else "📢"
    start_time = ann.get("start", "")

    lines = [
        f"{priority_emoji} *FELLOWSHIP ANNOUNCEMENT*",
        f"🏷️ *Category:* {category}",
        f"🕒 *Date:* {start_time}",
    ]
    repeat = ann.get("repeat", "none")
    if repeat == "daily":
        repeat_label = "daily"
    elif repeat == "weekly":
        repeat_label = "weekly"
    elif repeat == "custom":
        repeat_label = f"every {ann.get('repeat_days')} days"
    else:
        repeat_label = None
    if repeat_label:
        if ann.get("repeat_time"):
            repeat_label += f" at {ann['repeat_time']}"
        lines.append(f"🔁 *Repeats:* {repeat_label}")
    lines.extend(["", ann.get("text", "").strip()])
    return "\n".join(lines)

