"""
Contact Service for SIT CSF Fellowship Bot.
Manages contact leader requests, leader claiming, broadcast synchronization,
and multi-stage pastoral care progress tracking.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from telegram import InlineKeyboardMarkup, InlineKeyboardButton

from app.database import col_contact_requests
from app.utils.timezone import now_str
from app.utils.permissions import get_user_role_label, is_admin

log = logging.getLogger(__name__)


def _clean_markdown(text: Optional[str]) -> str:
    """Strip or escape markdown characters that could break parsing."""
    if not text:
        return ""
    return str(text).replace("*", "").replace("_", " ").replace("`", "")


def _escape_username(username: Optional[str]) -> str:
    """Escape username underscores for Telegram Markdown."""
    if not username or username in ["Unknown", "N/A", "None"]:
        return "No username"
    clean = username.lstrip("@").replace("_", "\\_")
    return f"@{clean}"


class ContactService:
    @staticmethod
    def next_contact_id() -> str:
        """Generate next formatted contact ID (e.g. CR-001)."""
        count = col_contact_requests().count_documents({})
        return f"CR-{count + 1:03d}"

    @staticmethod
    def create_request(
        uid: str,
        name: str,
        phone: str,
        username: str,
        message: str
    ) -> Dict[str, Any]:
        """Create and persist a new member contact request."""
        cid = ContactService.next_contact_id()
        doc = {
            "cid": cid,
            "user_id": str(uid),
            "name": name.strip(),
            "phone": phone.strip(),
            "username": username.strip() if username else "Unknown",
            "message": message.strip() if message else "",
            "time": now_str(),
            "status": "pending",  # pending | accepted | in_progress | completed | closed
            "claimed_by_id": None,
            "claimed_by_name": None,
            "claimed_by_username": None,
            "claimed_by_role": None,
            "claimed_at": None,
            "progress_stage": "⏳ Pending Leader Assignment",
            "progress_log": [
                {
                    "time": now_str(),
                    "by": "System",
                    "stage": "Submitted",
                    "note": "Contact request submitted by member"
                }
            ],
            "broadcast_messages": [],  # List of {"chat_id": int, "message_id": int}
        }
        col_contact_requests().update_one({"cid": cid}, {"$set": doc}, upsert=True)
        return doc

    @staticmethod
    def register_broadcast_message(cid: str, chat_id: int, message_id: int) -> None:
        """Store sent broadcast message coordinates for multi-leader synchronization."""
        col_contact_requests().update_one(
            {"cid": cid},
            {"$push": {"broadcast_messages": {"chat_id": int(chat_id), "message_id": int(message_id)}}}
        )

    @staticmethod
    def get_request(cid: str) -> Optional[Dict[str, Any]]:
        """Fetch contact request by CID."""
        return col_contact_requests().find_one({"cid": cid}, {"_id": 0})

    @staticmethod
    def claim_request(
        cid: str,
        leader_id: str,
        leader_name: str,
        leader_username: str
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Atomically claim a contact request.
        Returns: (success_bool, alert_message, updated_doc)
        Guarantees that ONLY ONE leader can claim the request and trigger the user alert.
        """
        existing = ContactService.get_request(cid)
        if not existing:
            return False, "❌ Contact request not found.", None

        # Check if already claimed by someone else
        current_status = existing.get("status", "pending")
        claimed_by_id = existing.get("claimed_by_id") or existing.get("handled_by")
        claimed_name = existing.get("claimed_by_name") or f"Leader {claimed_by_id}"

        if current_status in ["accepted", "in_progress", "completed"] and str(claimed_by_id) != str(leader_id):
            prog = existing.get("progress_stage", "In Progress")
            msg = f"⚠️ Already claimed by {claimed_name}!\nCurrent Progress: {prog}"
            return False, msg, existing

        # If already claimed by the same leader
        if str(claimed_by_id) == str(leader_id):
            return True, "✅ You have already claimed this request.", existing

        # Atomically claim from 'pending' status
        leader_role = get_user_role_label(leader_id)
        update_data = {
            "status": "accepted",
            "claimed_by_id": str(leader_id),
            "claimed_by_name": leader_name,
            "claimed_by_username": leader_username,
            "claimed_by_role": leader_role,
            "claimed_at": now_str(),
            "handled_by": str(leader_id),
            "handled_at": now_str(),
            "progress_stage": "📌 Claimed — Preparing to Contact",
        }
        log_entry = {
            "time": now_str(),
            "by": f"{leader_name} ({leader_role})",
            "stage": "Claimed",
            "note": f"Claimed by {leader_name} ({leader_role}) for pastoral care"
        }

        res = col_contact_requests().update_one(
            {"cid": cid, "status": "pending"},
            {
                "$set": update_data,
                "$push": {"progress_log": log_entry}
            }
        )

        if res.modified_count == 0:
            # Race condition: another leader claimed in the fraction of a second
            fresh = ContactService.get_request(cid)
            other_leader = fresh.get("claimed_by_name") or "Another Leader"
            return False, f"⚠️ Just claimed a moment ago by {other_leader}!", fresh

        fresh = ContactService.get_request(cid)
        return True, f"✅ You have taken Request #{cid}! Student will be notified.", fresh

    @staticmethod
    def update_progress(
        cid: str,
        leader_id: str,
        leader_name: str,
        stage_key: str,
        custom_note: str = ""
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Advance progress on an assigned contact request.
        Stages:
        - contacted: Called / messaged student
        - prayed: Ministered / prayed with student
        - completed: Resolved successfully
        - closed: Closed / dismissed
        """
        existing = ContactService.get_request(cid)
        if not existing:
            return False, "❌ Contact request not found.", None

        leader_role = get_user_role_label(leader_id)

        stage_labels = {
            "contacted": "📞 Contacted — In Discussion",
            "prayed": "🙏 Ministered & Prayed With",
            "completed": "✅ Completed / Resolved",
            "closed": "❌ Closed / Finished",
        }
        new_stage_label = stage_labels.get(stage_key, stage_key.title())
        new_status = "completed" if stage_key == "completed" else ("closed" if stage_key == "closed" else "in_progress")

        note_text = custom_note or f"Progress updated to '{new_stage_label}' by {leader_name}"
        log_entry = {
            "time": now_str(),
            "by": f"{leader_name} ({leader_role})",
            "stage": new_stage_label,
            "note": note_text
        }

        col_contact_requests().update_one(
            {"cid": cid},
            {
                "$set": {
                    "status": new_status,
                    "progress_stage": new_stage_label,
                    "last_updated_at": now_str(),
                    "last_updated_by": str(leader_id),
                },
                "$push": {"progress_log": log_entry}
            }
        )

        fresh = ContactService.get_request(cid)
        return True, f"Progress updated: {new_stage_label}", fresh

    @staticmethod
    def format_card(req: Dict[str, Any], viewer_id: Optional[str] = None) -> Tuple[str, str]:
        """
        Format markdown and plain text representation of the contact request.
        Shows who claimed it, when, and the progress made.
        """
        cid = req.get("cid", "?")
        name = _clean_markdown(req.get("name", "Friend"))
        phone = _clean_markdown(req.get("phone", "N/A"))
        raw_uname = req.get("username", "Unknown")
        clean_uname = _escape_username(raw_uname)
        uid = req.get("user_id", "")
        msg = _clean_markdown(req.get("message") or "Direct pastoral contact requested")

        status = req.get("status", "pending")
        claimed_by_id = req.get("claimed_by_id")
        claimed_by_name = _clean_markdown(req.get("claimed_by_name"))
        claimed_by_role = _clean_markdown(req.get("claimed_by_role") or "Leader")
        claimed_at = req.get("claimed_at")
        prog_stage = req.get("progress_stage", "⏳ Pending Leader Assignment")

        # Status badge / text
        if status == "pending":
            status_text = "⏳ Pending Leader"
        elif status == "completed":
            status_text = f"✅ Completed (Accepted by {claimed_by_name})" if claimed_by_name else "✅ Completed"
        elif status == "closed":
            status_text = f"❌ Closed (by {claimed_by_name})" if claimed_by_name else "❌ Closed"
        else:
            status_text = f"Accepted by {claimed_by_name}"

        # Leader assignment block
        if claimed_by_id:
            is_me = (str(viewer_id) == str(claimed_by_id)) if viewer_id else False
            assigned_label = f"You ({claimed_by_name})" if is_me else f"{claimed_by_name} ({claimed_by_role})"
            leader_block = (
                f"📌 *Status:* {status_text}\n"
                f"👤 *Accepted by:* {assigned_label}\n"
                f"🕒 *Accepted at:* {claimed_at or 'Recently'}\n"
                f"📈 *Progress:* *{prog_stage}*"
            )
            plain_leader_block = (
                f"📌 Status: {status_text}\n"
                f"👤 Accepted by: {assigned_label}\n"
                f"🕒 Accepted at: {claimed_at or 'Recently'}\n"
                f"📈 Progress: {prog_stage}"
            )
        else:
            leader_block = (
                f"📌 *Status:* {status_text}\n"
                f"👤 *Accepted by:* _None yet (Open for any leader)_\n"
                f"📈 *Progress:* *{prog_stage}*"
            )
            plain_leader_block = (
                f"📌 Status: {status_text}\n"
                f"👤 Accepted by: None yet (Open for any leader)\n"
                f"📈 Progress: {prog_stage}"
            )

        # Recent progress log snippet
        logs = req.get("progress_log", [])
        log_snippet = ""
        plain_log_snippet = ""
        if logs:
            recent_logs = logs[-3:]
            log_lines = []
            plain_lines = []
            for item in recent_logs:
                t = item.get("time", "").split(" ")[-1] if " " in item.get("time", "") else item.get("time", "")
                st = item.get("stage", "")
                who = item.get("by", "")
                log_lines.append(f"• `{t}` — *{st}* ({who})")
                plain_lines.append(f"• {t} — {st} ({who})")
            log_snippet = "\n\n📜 *Recent Progress:*\n" + "\n".join(log_lines)
            plain_log_snippet = "\n\nRecent Progress:\n" + "\n".join(plain_lines)

        md_text = (
            f"📞 *Contact Request #{cid}*\n\n"
            f"👤 *Applicant:* {name}\n"
            f"📞 *Phone:* `{phone}`\n"
            f"📩 *Telegram:* {clean_uname} (ID: `{uid}`)\n"
            f"💬 *Message:*\n_{msg}_\n\n"
            f"{leader_block}"
            f"{log_snippet}"
        )

        plain_text = (
            f"📞 Contact Request #{cid}\n\n"
            f"👤 Applicant: {name}\n"
            f"📞 Phone: {phone}\n"
            f"📩 Telegram: @{raw_uname} (ID: {uid})\n"
            f"💬 Message:\n{msg}\n\n"
            f"{plain_leader_block}"
            f"{plain_log_snippet}"
        )

        return md_text, plain_text

    @staticmethod
    def build_markup(
        req: Dict[str, Any],
        viewer_id: str,
        is_admin_viewer: bool = False
    ) -> InlineKeyboardMarkup:
        """Build context-aware inline buttons based on request state and viewer identity."""
        cid = req.get("cid", "")
        status = req.get("status", "pending")
        claimed_by_id = req.get("claimed_by_id") or req.get("handled_by")
        is_assigned_to_me = (str(viewer_id) == str(claimed_by_id)) if claimed_by_id else False

        rows = []

        if status == "pending":
            # Any leader can accept or close
            rows.append([
                InlineKeyboardButton("✅ Accept / Take Request", callback_data=f"contact_accept|{cid}"),
                InlineKeyboardButton("❌ Reject / Close", callback_data=f"contact_reject|{cid}")
            ])
        elif status in ["accepted", "in_progress"]:
            if is_assigned_to_me:
                # The assigned leader can advance progress
                prog = req.get("progress_stage", "")
                prog_buttons = []
                if "Contacted" not in prog and "Prayed" not in prog:
                    prog_buttons.append(InlineKeyboardButton("📞 Mark Contacted", callback_data=f"contact_prog|{cid}|contacted"))
                if "Prayed" not in prog:
                    prog_buttons.append(InlineKeyboardButton("🙏 Mark Prayed With", callback_data=f"contact_prog|{cid}|prayed"))
                if prog_buttons:
                    rows.append(prog_buttons)

                rows.append([
                    InlineKeyboardButton("✅ Mark Completed", callback_data=f"contact_prog|{cid}|completed"),
                    InlineKeyboardButton("❌ Close Request", callback_data=f"contact_reject|{cid}")
                ])
            else:
                # Other leaders see who claimed it and can view history
                assigned_name = req.get("claimed_by_name", "Assigned Leader")
                rows.append([
                    InlineKeyboardButton(f"👤 Accepted by {assigned_name}", callback_data=f"contact_info|{cid}")
                ])

            rows.append([
                InlineKeyboardButton("📜 View Full Progress Log", callback_data=f"contact_log|{cid}")
            ])
        elif status in ["completed", "closed"]:
            rows.append([
                InlineKeyboardButton("📜 View Full Progress Log", callback_data=f"contact_log|{cid}")
            ])
            if is_assigned_to_me or is_admin_viewer:
                rows.append([
                    InlineKeyboardButton("🔄 Re-Open Request", callback_data=f"contact_accept|{cid}")
                ])

        if is_admin_viewer:
            rows.append([
                InlineKeyboardButton("🔙 Back to Contact Requests", callback_data="admin_contact_menu")
            ])

        return InlineKeyboardMarkup(rows)

    @staticmethod
    async def sync_all_broadcast_cards(
        bot,
        cid: str,
        exclude_chat_id: Optional[int] = None,
        exclude_message_id: Optional[int] = None
    ) -> None:
        """
        Synchronize the cards on ALL leaders' screens so everyone immediately sees
        who accepted the request and the latest progress stage!
        """
        req = ContactService.get_request(cid)
        if not req:
            return

        broadcasts = req.get("broadcast_messages", [])
        for item in broadcasts:
            chat_id = item.get("chat_id")
            message_id = item.get("message_id")
            if not chat_id or not message_id:
                continue
            if exclude_message_id and int(message_id) == int(exclude_message_id):
                continue
            if exclude_chat_id and not exclude_message_id and int(chat_id) == int(exclude_chat_id):
                continue

            try:
                md_text, plain_text = ContactService.format_card(req, viewer_id=str(chat_id))
                markup = ContactService.build_markup(req, viewer_id=str(chat_id), is_admin_viewer=is_admin(str(chat_id)))
                try:
                    await bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text=md_text,
                        reply_markup=markup,
                        parse_mode="Markdown"
                    )
                except Exception:
                    await bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text=plain_text,
                        reply_markup=markup,
                        parse_mode=None
                    )
            except Exception as e:
                log.debug(f"Could not sync broadcast card for chat {chat_id}: {e}")
