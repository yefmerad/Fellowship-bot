"""
Fellowship Teams handler for SIT CSF Fellowship Bot.
Allows members to explore fellowship ministry teams and submit applications.
"""

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

from app.services.team_service import TeamService
from app.repositories.user_repository import UserRepository
from app.repositories.state_repository import StateRepository
from app.keyboards.user_keyboards import kb_teams_list, kb_team_details, kb_main_menu
from app.utils.permissions import is_admin

log = logging.getLogger(__name__)


async def show_teams_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List fellowship ministry teams."""
    teams = TeamService.list_teams()
    markup = kb_teams_list(teams)
    text = (
        "👥 *SIT CSF Fellowship Ministry Teams*\n\n"
        "_'As each has received a gift, use it to serve one another, as good stewards of God's varied grace.' — 1 Peter 4:10_\n\n"
        "Serving in a fellowship team is a wonderful way to grow spiritually, use your God-given talents, "
        "and build lasting bonds with brothers and sisters in Christ.\n\n"
        "👇 *Tap a team to learn more and apply:*"
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=markup, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="Markdown")


async def view_team_info(update: Update, context: ContextTypes.DEFAULT_TYPE, team_name: str):
    """View details of a specific team."""
    info = TeamService.get_team_info(team_name)
    if not info:
        await update.callback_query.message.edit_text("Team not found.", reply_markup=kb_teams_list(TeamService.list_teams()))
        return

    lines = [
        f"{info.get('title', team_name)}",
        "",
        f"📖 *About this Team:*",
        f"_{info.get('description', '')}_",
        "",
        f"🤝 *Key Responsibilities:*",
    ]
    for resp in info.get("responsibilities", []):
        lines.append(f"• {resp}")

    lines.extend([
        "",
        "Ready to serve? Tap the button below to submit your application to the team leader!",
    ])

    await update.callback_query.message.edit_text(
        "\n".join(lines),
        reply_markup=kb_team_details(team_name),
        parse_mode="Markdown",
    )


async def start_team_application(update: Update, context: ContextTypes.DEFAULT_TYPE, team_name: str):
    """Begin application conversational flow."""
    uid = str(update.effective_user.id)
    user = UserRepository.get_user(uid) or {}
    existing_name = user.get("name")

    StateRepository.set_stage(uid, "TEAM_APP_INPUT_NAME", {"team": team_name})
    prompt = f"📝 *Apply to {team_name} Team*\n\nPlease enter your full name:"

    if existing_name and existing_name != "Fellowship Member":
        reply_kb = ReplyKeyboardMarkup([[existing_name], ["🔙 Back"]], resize_keyboard=True)
        await context.bot.send_message(chat_id=int(uid), text=prompt, reply_markup=reply_kb, parse_mode="Markdown")
    else:
        await context.bot.send_message(chat_id=int(uid), text=prompt, parse_mode="Markdown")


async def process_team_app_text(update: Update, context: ContextTypes.DEFAULT_TYPE, stage: str, text: str) -> bool:
    """Process multi-step input for team join request."""
    uid = str(update.effective_user.id)
    state = StateRepository.get_state(uid)
    admin_flag = is_admin(uid)
    qual_flag = UserRepository.is_qualified(uid)

    if stage == "TEAM_APP_INPUT_NAME":
        name = text.strip()
        user = UserRepository.get_user(uid) or {}
        existing_phone = user.get("phone")

        StateRepository.set_stage(uid, "TEAM_APP_INPUT_PHONE", {"name": name})
        prompt = f"📞 Thank you, *{name}*. Please enter your phone number:"
        if existing_phone:
            reply_kb = ReplyKeyboardMarkup([[existing_phone], ["🔙 Back"]], resize_keyboard=True)
            await update.message.reply_text(prompt, reply_markup=reply_kb, parse_mode="Markdown")
        else:
            await update.message.reply_text(prompt, parse_mode="Markdown")
        return True

    if stage == "TEAM_APP_INPUT_PHONE":
        phone = text.strip()
        UserRepository.save_user({"user_id": uid, "phone": phone})
        team_name = state.get("team", "Ministry")

        StateRepository.set_stage(uid, "TEAM_APP_INPUT_REASON", {"phone": phone})
        await update.message.reply_text(
            f"✏️ *Why would you like to join the {team_name} Team?*\n"
            f"_Briefly share your passion, experience, or desire to serve:_ ",
            parse_mode="Markdown",
        )
        return True

    if stage == "TEAM_APP_INPUT_REASON":
        reason = text.strip()
        team_name = state.get("team", "Ministry")
        name = state.get("name", update.effective_user.full_name or "Friend")
        phone = state.get("phone", "N/A")
        username = update.effective_user.username or "Unknown"

        rid = TeamService.submit_join_request(
            user_id=uid,
            team_name=team_name,
            name=name,
            phone=phone,
            username=username,
            reason=reason,
        )

        # Notify designated Team Leader and Fellowship Administration
        leader_id = TeamService.get_team_leader_id(team_name)
        recipients = set()
        if leader_id:
            recipients.add(int(leader_id))
        from app.constants import DEFAULT_SUPER_ADMIN_ID
        if DEFAULT_SUPER_ADMIN_ID:
            recipients.add(int(DEFAULT_SUPER_ADMIN_ID))

        clean_uname = f"@{username.replace('_', '\\_')}" if username and username != "Unknown" else "No username"
        clean_name = name.replace("*", "").replace("_", "")
        clean_team = team_name.replace("*", "").replace("_", "")
        clean_phone = phone.replace("*", "").replace("_", "")
        clean_reason = reason.replace("*", "").replace("_", "")

        alert_text = (
            f"👥 *New Join Request — {clean_team} Team* (App #{rid})\n\n"
            f"👤 *Applicant:* {clean_name} ({clean_uname})\n"
            f"📞 *Phone:* `{clean_phone}`\n"
            f"💬 *Reason / Calling:*\n_{clean_reason}_\n\n"
            f"Tap an action below to review this applicant:"
        )

        rows = [
            [InlineKeyboardButton("✅ Approve", callback_data=f"adm_act_team|{rid}|approved"),
             InlineKeyboardButton("❌ Reject", callback_data=f"adm_act_team|{rid}|rejected")],
            [InlineKeyboardButton("📂 View in Dashboard", callback_data="admin_view_team_requests")],
        ]
        markup = InlineKeyboardMarkup(rows)

        for target_id in recipients:
            try:
                await context.bot.send_message(
                    chat_id=target_id,
                    text=alert_text,
                    reply_markup=markup,
                    parse_mode="Markdown",
                )
                log.info(f"✅ Team application #{rid} notification sent to leader/admin {target_id}")
            except Exception as e:
                log.warning(f"Failed to send markdown notification to {target_id}: {e}. Retrying plain text.")
                try:
                    plain_text = (
                        f"👥 New Join Request — {clean_team} Team (App #{rid})\n\n"
                        f"Applicant: {clean_name} ({username})\n"
                        f"Phone: {clean_phone}\n"
                        f"Reason: {clean_reason}\n"
                    )
                    await context.bot.send_message(chat_id=target_id, text=plain_text, reply_markup=markup)
                except Exception as ex2:
                    log.error(f"❌ Could not deliver team join notification to {target_id}: {ex2}")

        StateRepository.clear_state(uid)
        await update.message.reply_text(
            f"🎉 *Application Submitted Successfully!*\n\n"
            f"Your request to join the *{team_name} Team* has been forwarded to the team leadership. "
            f"A leader will reach out to you shortly. May God use you mightily! ✨",
            reply_markup=kb_main_menu(is_admin=admin_flag, is_qual=qual_flag),
            parse_mode="Markdown",
        )
        return True

    return False

