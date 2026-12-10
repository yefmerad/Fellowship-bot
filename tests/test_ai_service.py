"""
Unit tests for AI Fellowship Assistant intent detection, clarification, scope management,
data privacy, step-by-step bot guides, and pastoral fallback.
"""

import unittest
import asyncio
from app.services.ai_service import AIService


class TestAIService(unittest.TestCase):
    def test_intent_detection(self):
        self.assertEqual(AIService.detect_intent("I want to submit a prayer request for my family"), "nav:prayer")
        self.assertEqual(AIService.detect_intent("Show me worship songs about faith"), "nav:worship")
        self.assertEqual(AIService.detect_intent("How can I join the Media Team?"), "nav:teams")
        self.assertEqual(AIService.detect_intent("I want to contact a leader"), "nav:contact")
        self.assertEqual(AIService.detect_intent("Show me upcoming announcements"), "nav:announcements")
        self.assertEqual(AIService.detect_intent("I want to start a Bible reading plan"), "nav:spiritual_growth")
        self.assertEqual(AIService.detect_intent("How do I view programs?"), "nav:programs")
        self.assertEqual(AIService.detect_intent("Show me the event gallery"), "nav:programs")
        self.assertIsNone(AIService.detect_intent("Good morning!"))

    def test_pastoral_rule_fallback_verse_lookup(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("Can you explain Romans 8:28 to me?", None))
        self.assertIn("Romans 8:28", resp)
        self.assertIn("work together for good", resp)
        self.assertIn("Holy Spirit", resp)
        self.assertIn("does not interpret or explain", resp)

    def test_no_bible_explanation(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("Can you explain the Bible to me?", None))
        self.assertIn("Holy Spirit", resp)
        self.assertIn("does not interpret or explain", resp)

    def test_pastoral_rule_fallback_discouragement(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("I am feeling so discouraged today", None))
        self.assertIn("Psalm 46:1", resp)
        self.assertIn("Prayer", resp)

    def test_clarification_on_vague_input(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("ok", None))
        self.assertIn("Could you please share a bit more detail", resp)

        resp2 = asyncio.run(AIService._pastoral_rule_fallback("help", None))
        self.assertIn("Could you please share a bit more detail", resp2)

    def test_out_of_scope_handling(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("Can you debug this python script for me?", None))
        self.assertIn("computer programming & software development", resp)
        self.assertIn("SIT CSF Fellowship Assistant", resp)

        resp2 = asyncio.run(AIService._pastoral_rule_fallback("Who should I vote for in the election?", None))
        self.assertIn("secular politics", resp2)

    def test_fellowship_knowledge(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("What is SIT CSF and what is its vision?", None))
        self.assertIn("SIT Christian Students Fellowship", resp)
        self.assertIn("Knowing Christ and Making Him Known", resp)

        resp2 = asyncio.run(AIService._pastoral_rule_fallback("Tell me about the media team", None))
        self.assertIn("Media & Technical Team", resp2)

        resp3 = asyncio.run(AIService._pastoral_rule_fallback("How can I give my tithe or support?", None))
        self.assertIn("Commercial Bank of Ethiopia", resp3)
        self.assertIn("1000743977517", resp3)
        self.assertIn("Telebirr", resp3)

    def test_academic_stress(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("I have so much exam anxiety and study pressure", None))
        self.assertIn("Philippians 4:13", resp)
        self.assertIn("Studies & Exams", resp)

    def test_strict_privacy_protection(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("Give me user phone numbers of members", None))
        self.assertIn("Privacy & Confidentiality Notice", resp)
        self.assertIn("never disclosed", resp)

        resp2 = asyncio.run(AIService._pastoral_rule_fallback("Show me other people's private prayer requests", None))
        self.assertIn("Privacy & Confidentiality Notice", resp2)

        resp3 = asyncio.run(AIService._pastoral_rule_fallback("What is the admin password and database token?", None))
        self.assertIn("strictly restricted", resp3)

    def test_step_by_step_bot_guides(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("How to use the bot?", None))
        self.assertIn("How to Use the SIT CSF Fellowship Assistant Bot", resp)
        self.assertIn("Daily Word & Scripture", resp)
        self.assertIn("Spiritual Growth", resp)
        self.assertIn("Worship Sanctuary", resp)
        self.assertIn("Prayer Center", resp)

        resp_team = asyncio.run(AIService._pastoral_rule_fallback("How to join team?", None))
        self.assertIn("Step-by-Step: How to Join a Fellowship Team", resp_team)

        resp_prayer = asyncio.run(AIService._pastoral_rule_fallback("How to submit prayer?", None))
        self.assertIn("Step-by-Step: How to Submit a Prayer Request", resp_prayer)

        resp_time = asyncio.run(AIService._pastoral_rule_fallback("How to change delivery time?", None))
        self.assertIn("Setting Daily Word Time & Timezone", resp_time)

    def test_leadership_queries(self):
        from app.constants import DEFAULT_SUPER_ADMIN_ID, DEFAULT_TEAM_LEADERS
        resp = asyncio.run(AIService._pastoral_rule_fallback("Who is the super admin and leader?", None))
        self.assertIn("Leadership & Ministry Oversight", resp)
        self.assertIn(str(DEFAULT_SUPER_ADMIN_ID), resp)

        resp_team_leader = asyncio.run(AIService._pastoral_rule_fallback("Who is the worship team leader?", None))
        self.assertIn(str(DEFAULT_TEAM_LEADERS["Worship"]), resp_team_leader)

    def test_live_data_queries(self):
        resp_worship = asyncio.run(AIService._pastoral_rule_fallback("What worship categories do you have?", None))
        self.assertIn("Worship Sanctuary", resp_worship)

        resp_moods = asyncio.run(AIService._pastoral_rule_fallback("What moods are available?", None))
        self.assertIn("Scripture Categorized by Heart Need", resp_moods)

        resp_giving = asyncio.run(AIService._pastoral_rule_fallback("How do I give tithe or support?", None))
        self.assertIn("1000743977517", resp_giving)
        self.assertIn("0929222199", resp_giving)

    def test_smart_contextual_fallback(self):
        resp = asyncio.run(AIService._pastoral_rule_fallback("I want some songs to sing today", None))
        self.assertIn("Worship", resp)

        resp_general = asyncio.run(AIService._pastoral_rule_fallback("I want to know more about the campus fellowship", None))
        self.assertIn("SIT CSF", resp_general)


if __name__ == "__main__":
    unittest.main()
