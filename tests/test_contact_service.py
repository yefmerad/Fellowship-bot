"""
Unit tests for ContactService (Claiming, Single User Notification, Progress Tracking).
"""

import unittest
from app.services.contact_service import ContactService
from app.database import col_contact_requests


class TestContactService(unittest.TestCase):
    def setUp(self):
        col_contact_requests().delete_many({"user_id": "test_user_999"})

    def tearDown(self):
        col_contact_requests().delete_many({"user_id": "test_user_999"})

    def test_create_and_claim_single_leader(self):
        # 1. User creates request
        req = ContactService.create_request(
            uid="test_user_999",
            name="Brother Abel",
            phone="0911223344",
            username="abel_test",
            message="Need counseling regarding exams and prayer"
        )
        cid = req["cid"]
        self.assertEqual(req["status"], "pending")
        self.assertIn("Pending", req["progress_stage"])

        # 2. Leader 1 (e.g. 1000000001 - Super Admin) claims request
        success, msg, updated = ContactService.claim_request(
            cid=cid,
            leader_id="1000000001",
            leader_name="Leader Dawit",
            leader_username="dawit_lead"
        )
        self.assertTrue(success)
        self.assertEqual(updated["status"], "accepted")
        self.assertEqual(updated["claimed_by_id"], "1000000001")
        self.assertEqual(updated["claimed_by_name"], "Leader Dawit")
        self.assertIn("Claimed", updated["progress_stage"])

        # 3. Leader 2 (e.g. 1000000002 - Worship Leader) attempts to claim SAME request
        success2, msg2, current = ContactService.claim_request(
            cid=cid,
            leader_id="1000000002",
            leader_name="Leader Sarah",
            leader_username="sarah_worship"
        )
        # MUST BE REJECTED - already claimed by Leader Dawit!
        self.assertFalse(success2)
        self.assertIn("Already claimed by Leader Dawit", msg2)
        self.assertEqual(current["claimed_by_id"], "1000000001")

        # 4. Same Leader 1 taps again (idempotent)
        success_same, msg_same, current_same = ContactService.claim_request(
            cid=cid,
            leader_id="1000000001",
            leader_name="Leader Dawit",
            leader_username="dawit_lead"
        )
        self.assertTrue(success_same)

        # 5. Leader 1 updates progress to 'contacted'
        succ_prog, msg_prog, prog_doc = ContactService.update_progress(
            cid=cid,
            leader_id="1000000001",
            leader_name="Leader Dawit",
            stage_key="contacted",
            custom_note="Called via phone, discussed prayer needs"
        )
        self.assertTrue(succ_prog)
        self.assertIn("Contacted", prog_doc["progress_stage"])
        self.assertGreaterEqual(len(prog_doc["progress_log"]), 3)

        # 6. Leader 1 completes the request
        succ_comp, msg_comp, comp_doc = ContactService.update_progress(
            cid=cid,
            leader_id="1000000001",
            leader_name="Leader Dawit",
            stage_key="completed",
            custom_note="Follow-up complete, student encouraged and prayed with"
        )
        self.assertTrue(succ_comp)
        self.assertEqual(comp_doc["status"], "completed")

        # 7. Card formatting reflects leader and progress
        md_card_accepted, _ = ContactService.format_card(updated, viewer_id="1000000002")
        self.assertIn("Accepted by Leader Dawit", md_card_accepted)

        other_leader_markup = ContactService.build_markup(updated, viewer_id="1000000002")
        button_texts = [b.text for row in other_leader_markup.inline_keyboard for b in row]
        self.assertTrue(any("Accepted by Leader Dawit" in bt for bt in button_texts))

        md_card, plain_card = ContactService.format_card(comp_doc, viewer_id="1000000001")
        self.assertIn("Leader Dawit", md_card)
        self.assertIn("Completed", md_card)
        self.assertIn("Brother Abel", md_card)

    def test_contact_accept_callback_flow(self):
        import asyncio
        from unittest.mock import AsyncMock, MagicMock
        from app.handlers.callbacks import _handle_admin_callbacks
        from app.utils.permissions import get_all_leader_ids

        async def _run_test():
            # Create request
            req = ContactService.create_request(
                uid="999888777",
                name="Sister Hanna",
                phone="0922334455",
                username="hanna_csf",
                message="Need spiritual advice"
            )
            cid = req["cid"]

            # Setup mock update and context
            update = MagicMock()
            query = MagicMock()
            query.from_user.full_name = "Brother Dawit"
            query.from_user.username = "dawit_csf"
            query.answer = AsyncMock()
            query.message.edit_text = AsyncMock()
            query.message.message_id = 12345
            update.callback_query = query

            context = MagicMock()
            context.bot.send_message = AsyncMock()

            # Run _handle_admin_callbacks for leader 1000000001 (Super Admin)
            leader_id = "1000000001"
            handled = await _handle_admin_callbacks(update, context, leader_id, f"contact_accept|{cid}")
            self.assertTrue(handled)

            calls = context.bot.send_message.call_args_list
            sent_chats = [c.kwargs.get("chat_id") for c in calls]

            # 1. Student received exact notice
            self.assertIn(999888777, sent_chats)
            student_msg = next(c.kwargs.get("text") for c in calls if c.kwargs.get("chat_id") == 999888777)
            self.assertIn("Peace be with you! A fellowship leader has received your contact request and will connect with you shortly. 🙏", student_msg)

            # 2. Accepting leader received direct notification with applicant details
            self.assertIn(int(leader_id), sent_chats)
            leader_msg = next(c.kwargs.get("text") for c in calls if c.kwargs.get("chat_id") == int(leader_id))
            self.assertIn("Accepted by You", leader_msg)
            self.assertIn("Sister Hanna", leader_msg)
            self.assertIn("0922334455", leader_msg)

            # 3. Other leaders received update notification
            all_leaders = get_all_leader_ids()
            for other_lid in all_leaders:
                if other_lid != int(leader_id):
                    self.assertIn(other_lid, sent_chats)
                    other_msg = next(c.kwargs.get("text") for c in calls if c.kwargs.get("chat_id") == other_lid)
                    self.assertIn("Accepted by:", other_msg)
                    self.assertIn("Brother Dawit", other_msg)

        asyncio.run(_run_test())


if __name__ == "__main__":
    unittest.main()
