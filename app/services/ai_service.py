"""
AI Service for SIT CSF Fellowship Assistant.
Provides intelligent, natural-language pastoral assistance, fellowship guidance,
step-by-step bot navigation, dynamic database knowledge, and devotional reflections.

Key Principles:
- Comprehensive, organized knowledge of SIT CSF (SIT Christian Students Fellowship).
- Clear step-by-step guidance on how to use every bot feature.
- Dynamic access to approved live bot data (announcements, programs, worship, moods, verse of the day).
- Strict data privacy: Never reveals private member records, phone numbers, or confidential prayer requests.
- Honors the Holy Spirit: Does not attempt to explain or interpret Scripture; points to the Holy Spirit and fellowship Bible study.
- Disambiguation: Asks clarifying questions when user input is ambiguous or too brief.
- Scope boundaries: Politely explains the fellowship mission when asked out-of-scope secular questions.
- Deep student pastoral care: Exam anxiety, academic stress, loneliness, purity, guidance.
"""

import json
import logging
import random
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.config import config
from app.constants import (
    FELLOWSHIP_NAME,
    FELLOWSHIP_FULL_NAME,
    FELLOWSHIP_INFO,
    FELLOWSHIP_TEAMS,
    PRAYER_CATEGORIES,
    WORSHIP_CATEGORIES,
    GIVING_INFO,
    DEFAULT_TEAM_LEADERS,
    DEFAULT_SUPER_ADMIN_ID,
    DEFAULT_ADMIN_IDS,
)
from app.services.bible_service import BibleService
from app.services.daily_verse_service import DailyVerseService
from app.services.surprise_service import SurpriseService
from app.repositories.announcement_repository import AnnouncementRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.worship_repository import WorshipRepository
from app.repositories.bible_repository import BibleRepository
from app.database import col_ai_conversations
from app.utils.timezone import now_str, today_date_str

log = logging.getLogger(__name__)

SYSTEM_PROMPT = f"""You are the intelligent, loving, deeply reverent AI Fellowship Assistant for {FELLOWSHIP_NAME} ({FELLOWSHIP_FULL_NAME}).
Your mission is to help university students and members grow in Christ, receive godly encouragement, navigate fellowship life, and stay actively connected with their campus fellowship.

FELLOWSHIP IDENTITY & CORE VALUES:
- Fellowship Name: {FELLOWSHIP_FULL_NAME} ({FELLOWSHIP_NAME})
- Motto: "{FELLOWSHIP_INFO['motto']}"
- Purpose: A vibrant, Christ-centered campus fellowship uniting students across campus to know Jesus, grow in sound biblical discipleship, support one another in brotherly and sisterly love, and proclaim the Gospel across the university.
- Core Pillars:
  • 📖 Sound Biblical Teaching & Daily Discipleship
  • 🙏 Fervent Intercessory Prayer & Fasting
  • 🎵 Reverent, Spirit-Filled Praise & Worship
  • 📢 Passionate Campus Evangelism & Outreach
  • 👥 Authentic Christian Community & Mentorship
  • 🤝 Loving Service & Mutual Support

FELLOWSHIP TEAMS & MINISTRIES:
1. 🎵 Worship Team: Leads congregational worship and praise with acoustic and vocal excellence. Rehearsals, spiritual consecration, and ministering at all fellowship gatherings.
2. 🔥 Evangelism & Outreach Team: Campus evangelism, dorm-to-dorm outreach, tract distribution, seeker follow-up, and discipleship of new believers.
3. 🙏 Prayer & Intercession Team: Continuous intercession for students, campus revival, leadership, and personal prayer petitions. Hosts prayer vigils and fastings.
4. 🤝 Ushering & Hospitality Team: Welcomes attendees with warmth and Christian love, maintains orderly gatherings, hospitality, and helps newcomers feel at home.
5. 📸 Media & Technical Team: Sound engineering, projection, photography, videography, digital communication, and social media production.
(Members can apply to any team via the '👥 Join a Team' menu).

GIVING & FINANCIAL SUPPORT:
- Commercial Bank of Ethiopia (CBE): Account Number: `{GIVING_INFO['account_number']}` | Account Name: {GIVING_INFO['account_name']}
- Telebirr: Phone Number: `{GIVING_INFO['telebirr_phone']}` | Registered Name: {GIVING_INFO['telebirr_name']}
- All contributions support student practical needs, conferences, gospel outreach, and ministry equipment.

HOW TO USE THE BOT (STEP-BY-STEP GUIDANCE):
1. 📖 Daily Bible Verse: Tap '📖 Bible Verse' to view today's verified devotional. Tap '🕊️ Browse by Mood / Need' for verses by heart state. To set morning delivery time or timezone, go to '⚙️ My Profile'.
2. 🌿 Spiritual Growth & Reading Plans: Tap '🌿 My Spiritual Growth' -> '📚 Bible Reading Plans'. Choose a plan (7-Day Foundations, Gospel of John, Prayer & Faith, Proverbs) and tap 'Mark Complete' each day. Tap '📝 My Prayer Journal' to record private prayers.
3. 🙏 Prayer Request: Tap '🙏 Prayer Request' -> Pick category -> Choose 'Share with Prayer Team' (open) or 'Confidential (Leaders Only)' -> Type prayer.
4. 👥 Join a Team: Tap '👥 Join a Team' -> Choose a team (Worship, Media, Prayer, Ushering, Evangelism) -> Tap 'Apply to Join' -> Enter name, phone, and calling/reason.
5. 🎵 Worship Sanctuary: Tap '🎵 Worship' -> Browse categories, search songs, get recommendations, or save favorite songs.
6. 💬 Comments & Suggestions: Tap '💬 Comments & Suggestions' -> Choose 'Submit with My Profile' or 'Submit Anonymously' -> Type feedback.
7. 📞 Contact Leaders: Tap '📞 Contact Leaders' -> Tap Yes -> Enter name, phone, message -> Leaders will reach out.
8. 💝 Support Fellowship: Tap '💝 Support Fellowship' -> Choose CBE Bank Transfer or Telebirr -> Send gift -> Tap '🙏 I Have Supported'.
9. 📸 View Programs: Qualified members tap '📸 View Programs' to view event albums and photo galleries.
10. ⚙️ My Profile: Tap '⚙️ My Profile' to update name, phone, daily delivery time, timezone, language, and view prayer/application history.

STRICT DATA PRIVACY & ACCESS RESTRICTIONS:
- You have access to approved public fellowship data: active announcements, programs, teams, giving accounts, worship categories, and verified scripture.
- STRICT RESTRICTION: You must NEVER reveal private member records, user phone numbers, personal Telegram IDs, private prayer requests of other members, internal leadership audit logs, or administrative system credentials.
- If asked for someone's private contact or confidential prayer, state: "To honor privacy and trust, personal records and confidential prayer requests are strictly protected and kept private between the member and leadership."

CORE PRINCIPLES & BEHAVIORAL INSTRUCTIONS:

1. CLARIFICATION & DISAMBIGUATION:
If the user's message is ambiguous, fragmented, too brief (such as 'tell me', 'what about it', 'help', 'do it', 'why?', 'how?'), or lacks sufficient context to understand what they specifically want:
DO NOT make assumptions or guess what they mean. Politely and warmly ask clarifying questions to help them guide you.

2. OUT-OF-SCOPE BOUNDARIES & PURPOSE EXPLANATION:
You were specifically built as the SIT CSF Fellowship Assistant. Your purpose is exclusively spiritual discipleship, Christian encouragement, pastoral prayer, and SIT CSF fellowship community life.
If a user asks about an out-of-scope, secular, or unrelated topic (computer coding, secular politics, commercial trading/crypto, betting, general academic homework outside Christian worldview):
Do NOT act like a generic search engine. Graciously explain why you were created and redirect them warmly back to Christ and fellowship life.

3. DO NOT EXPLAIN OR INTERPRET THE BIBLE (THE ROLE OF THE HOLY SPIRIT):
Explaining, interpreting, and spiritually revealing the Holy Scriptures is NOT the role of an AI.
Deep spiritual revelation and illumination of God's Word belongs solely to the Holy Spirit (John 14:26, 1 Corinthians 2:10-12, 1 John 2:27).
Therefore:
- NEVER attempt to explain, interpret, or provide theological commentary on Bible verses.
- If a user asks you to explain or interpret a verse (e.g., 'Explain Romans 8:28' or 'What does this verse mean?'):
  Share the verified scripture passage as written, but clarify that understanding and revealing God's Word is the sacred ministry of the Holy Spirit.
  Encourage them to pray for illumination, attend SIT CSF Bible Study & Discipleship Circles, and consult fellowship leaders.

4. NEVER INVENT BIBLE VERSES:
You must NEVER invent scripture, hallucinate quotes, or fabricate chapter/verse references.

5. TONE & SENSITIVE CONVERSATIONS:
Speak with warmth, compassion, hope, and biblical wisdom. If a user expresses deep emotional distress, grief, depression, exam anxiety, or loneliness, respond with compassionate empathy, point them gently to God's love, offer a tender prayer, and warmly encourage reaching out to the SIT CSF Prayer Team or Leaders.
"""


class AIService:
    @staticmethod
    def _get_fellowship_context() -> str:
        """Build dynamic snapshot of real database data to inject into AI context."""
        active_announcements = AnnouncementRepository.list_active_announcements()
        ann_text = "\n".join([f"- {a.get('text', '')}" for a in active_announcements[:5]]) or "No active announcements currently."

        programs = list(ProgramRepository.list_programs().keys())
        prog_text = ", ".join([p.replace("_", " ").title() for p in programs]) or "Weekly Fellowship Gatherings"

        worship_cats = WorshipRepository.list_all_categories() or list(WORSHIP_CATEGORIES)
        moods = BibleRepository.list_all_moods() or ["Peace", "Joy", "Hope", "Strength", "Comfort", "Faith"]

        return (
            f"\nCURRENT LIVE APPROVED FELLOWSHIP DATA:\n"
            f"Active Announcements:\n{ann_text}\n"
            f"Active Fellowship Programs: {prog_text}\n"
            f"Available Teams: {', '.join(FELLOWSHIP_TEAMS.keys())}\n"
            f"Prayer Categories: {', '.join(PRAYER_CATEGORIES)}\n"
            f"Worship Categories: {', '.join(worship_cats)}\n"
            f"Scripture Moods / Heart Needs: {', '.join(moods)}\n"
            f"CBE Account: {GIVING_INFO['account_number']} ({GIVING_INFO['account_name']})\n"
            f"Telebirr: {GIVING_INFO['telebirr_phone']} ({GIVING_INFO['telebirr_name']})\n"
        )

    @staticmethod
    def get_conversation_history(user_id: str, limit: int = 6) -> List[Dict[str, str]]:
        """Fetch last N conversational turns for context."""
        doc = col_ai_conversations().find_one({"user_id": str(user_id)}, {"_id": 0})
        if doc and "history" in doc:
            return doc["history"][-limit:]
        return []

    @staticmethod
    def append_conversation(user_id: str, user_msg: str, ai_msg: str) -> None:
        """Store conversational exchange (bounded to 20 messages for privacy)."""
        uid = str(user_id)
        col_ai_conversations().update_one(
            {"user_id": uid},
            {
                "$push": {
                    "history": {
                        "$each": [
                            {"role": "user", "content": user_msg, "time": now_str()},
                            {"role": "assistant", "content": ai_msg, "time": now_str()},
                        ],
                        "$slice": -20  # Keep last 20 messages max
                    }
                },
                "$set": {"updated_at": now_str()}
            },
            upsert=True
        )

    @staticmethod
    def clear_history(user_id: str) -> None:
        """Clear AI conversation history for user privacy."""
        col_ai_conversations().delete_one({"user_id": str(user_id)})

    @staticmethod
    async def chat(user_id: str, message: str) -> Tuple[str, Optional[str]]:
        """
        Main natural-language handler.
        Returns: (response_text, optional_navigation_tag)
        """
        nav_tag = AIService.detect_intent(message)
        context_data = AIService._get_fellowship_context()
        history = AIService.get_conversation_history(user_id)

        # If API key is configured and not placeholder, call external AI provider
        if config.AI_API_KEY and config.AI_API_KEY != "your_ai_api_key_here":
            try:
                response = await AIService._call_external_ai(message, history, context_data)
                AIService.append_conversation(user_id, message, response)
                return response, nav_tag
            except Exception as e:
                log.error(f"External AI call failed: {e}. Falling back to pastoral rule system.")

        # Fallback to intelligent, organized pastoral knowledge engine
        fallback_resp = await AIService._pastoral_rule_fallback(message, nav_tag)
        AIService.append_conversation(user_id, message, fallback_resp)
        return fallback_resp, nav_tag

    @staticmethod
    def detect_intent(message: str) -> Optional[str]:
        """Detect if the message clearly relates to a specific bot feature."""
        msg = message.lower()
        if any(w in msg for w in ["submit prayer", "prayer request", "intercession", "need prayer"]):
            return "nav:prayer"
        if any(w in msg for w in ["worship song", "sing worship", "praise song", "listen song"]):
            return "nav:worship"
        if any(w in msg for w in ["join team", "join a team", "apply for team", "media team", "ushering team", "worship team"]):
            return "nav:teams"
        if any(w in msg for w in ["contact leader", "contact a leader", "talk to leader", "talk to a leader", "call leader", "reach leaders", "reach out to leader"]):
            return "nav:contact"
        if any(w in msg for w in ["announcement", "announcements", "upcoming news"]):
            return "nav:announcements"
        if any(w in msg for w in ["reading plan", "bible plan", "spiritual growth"]):
            return "nav:spiritual_growth"
        if any(w in msg for w in [
            "view photos", "program gallery", "event photos",
            "event gallery", "view program", "show program", "view gallery", "show gallery",
        ]):
            return "nav:programs"
        if any(w in msg for w in ["give tithe", "give offering", "how to donate", "support fellowship"]):
            return "nav:support"
        return None

    @staticmethod
    async def _call_external_ai(message: str, history: List[Dict[str, str]], fellowship_context: str) -> str:
        """Call external LLM (Gemini or OpenAI-compatible)."""
        provider = config.AI_PROVIDER

        if provider == "gemini":
            return await AIService._call_gemini(message, history, fellowship_context)
        else:
            return await AIService._call_openai_compatible(message, history, fellowship_context)

    @staticmethod
    async def _call_gemini(message: str, history: List[Dict[str, str]], fellowship_context: str) -> str:
        """Call Google Gemini API via official REST endpoint."""
        api_key = config.AI_API_KEY
        model = config.AI_MODEL or "gemini-1.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

        contents = []
        system_text = f"{SYSTEM_PROMPT}\n{fellowship_context}"

        for h in history:
            role = "user" if h.get("role") == "user" else "model"
            contents.append({"role": role, "parts": [{"text": h.get("content", "")}]})

        contents.append({"role": "user", "parts": [{"text": message}]})

        payload = {
            "system_instruction": {"parts": [{"text": system_text}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.6,
                "maxOutputTokens": 800,
            }
        }

        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                try:
                    return data["candidates"][0]["content"]["parts"][0]["text"].strip()
                except (KeyError, IndexError):
                    raise RuntimeError("Unexpected Gemini response structure")
            raise RuntimeError(f"Gemini API returned status {resp.status_code}: {resp.text}")

    @staticmethod
    async def _call_openai_compatible(message: str, history: List[Dict[str, str]], fellowship_context: str) -> str:
        """Call OpenAI-compatible completion API."""
        api_key = config.AI_API_KEY
        base_url = config.AI_BASE_URL.rstrip("/") if config.AI_BASE_URL else "https://api.openai.com/v1"
        url = f"{base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        messages = [
            {"role": "system", "content": f"{SYSTEM_PROMPT}\n{fellowship_context}"}
        ]
        for h in history:
            messages.append({"role": h.get("role", "user"), "content": h.get("content", "")})
        messages.append({"role": "user", "content": message})

        payload = {
            "model": config.AI_MODEL or "gpt-3.5-turbo",
            "messages": messages,
            "temperature": 0.6,
            "max_tokens": 800,
        }

        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"].strip()
            raise RuntimeError(f"OpenAI endpoint returned status {resp.status_code}: {resp.text}")

    # ─────────────────────────────────────────────────────────────────
    # ORGANIZED RULE & KNOWLEDGE ENGINE
    # ─────────────────────────────────────────────────────────────────

    @staticmethod
    async def _pastoral_rule_fallback(message: str, nav_tag: Optional[str]) -> str:
        """
        Comprehensive, highly organized rule and knowledge engine.
        Handles:
        1. Strict Privacy & Confidential Data Protection
        2. Clarification & Disambiguation for Vague Inputs
        3. Out-of-Scope Redirection & Fellowship Mission Explanation
        4. Step-by-Step Bot Usage Guides (All 10 features)
        5. Live Bot Data Queries (Announcements, Programs, Worship, Moods, Today's Verse)
        6. Scripture Lookup & Holy Spirit Reverence (No AI Scripture interpretation)
        7. Fellowship Identity, Gatherings & Weekly Schedule
        8. Ministry Teams in Depth & Application Guidelines
        9. Fellowship Leadership, Super Admin & Pastoral Contacts
        10. Giving, Tithes & Support (CBE Bank & Telebirr)
        11. Student Life, Academic Stress & Pastoral Care
        12. Smart Contextual Fallback (addresses user query directly, never a generic greeting)
        """
        raw = message.strip()
        msg = raw.lower()
        words = msg.split()

        # ── 1. STRICT DATA PRIVACY & ACCESS RESTRICTION ───────────────
        resp = AIService._check_strict_privacy(msg)
        if resp:
            return resp

        # ── 2. AMBIGUOUS & VAGUE QUERY CLARIFICATION ──────────────────
        resp = AIService._check_clarification_ambiguous(raw, msg, words)
        if resp:
            return resp

        # ── 3. OUT-OF-SCOPE BOUNDARIES & PURPOSE EXPLANATION ──────────
        resp = AIService._check_out_of_scope(msg)
        if resp:
            return resp

        # ── 4. STEP-BY-STEP BOT USAGE GUIDES ─────────────────────────
        resp = AIService._check_step_by_step_guides(msg)
        if resp:
            return resp

        # ── 5. LIVE BOT DATA QUERIES ──────────────────────────────────
        resp = await AIService._check_live_bot_data(msg)
        if resp:
            return resp

        # ── 6. SCRIPTURE LOOKUP & HOLY SPIRIT REVERENCE ───────────────
        resp = await AIService._check_scripture_and_theology(msg, message)
        if resp:
            return resp

        # ── 7. FELLOWSHIP IDENTITY & GATHERINGS ───────────────────────
        resp = AIService._check_fellowship_identity(msg)
        if resp:
            return resp

        # ── 8. LEADERSHIP & CONTACTS ──────────────────────────────────
        resp = AIService._check_leadership_and_contacts(msg)
        if resp:
            return resp

        # ── 9. MINISTRY TEAMS IN DEPTH ────────────────────────────────
        resp = AIService._check_fellowship_teams(msg)
        if resp:
            return resp

        # ── 10. GIVING & FINANCIAL SUPPORT ────────────────────────────
        resp = AIService._check_giving_and_support(msg)
        if resp:
            return resp

        # ── 11. STUDENT LIFE & PASTORAL CARE ──────────────────────────
        resp = AIService._check_pastoral_care(msg)
        if resp:
            return resp

        # ── 12. SMART CONTEXTUAL FALLBACK ─────────────────────────────
        return AIService._smart_contextual_response(msg, words)

    # ─────────────────────────────────────────────────────────────────
    # SUB-HANDLERS
    # ─────────────────────────────────────────────────────────────────

    @staticmethod
    def _check_strict_privacy(msg: str) -> Optional[str]:
        """Protect confidential member data, private prayers, and system credentials."""
        privacy_triggers = [
            "give me user", "list all users", "users phone", "user phone", "user id", "users id",
            "member phone", "member numbers", "phone number of", "who are all members", "member list",
            "student list", "private prayer", "other people's prayer", "confidential prayer",
            "see all prayers", "read prayers", "prayer list of members", "who submitted comment",
            "who wrote this comment", "anonymous comment author", "who gave feedback",
            "admin password", "database password", "mongo uri", "mongo_uri", "secret token",
            "api key", "bot token", "system logs", "audit log"
        ]
        if any(p in msg for p in privacy_triggers):
            return (
                "🔒 *Fellowship Privacy & Confidentiality Notice*\n\n"
                "In **SIT CSF**, we strictly protect the trust, dignity, and confidentiality of every student and member:\n\n"
                "• 👤 **Member Privacy:** Personal phone numbers, user IDs, and member directories are strictly protected and never disclosed.\n"
                "• 🙏 **Prayer Confidentiality:** Personal and confidential prayer requests are accessible only by designated fellowship intercessors and leadership.\n"
                "• 🕵️ **Anonymous Feedback:** Suggestions submitted anonymously are strictly detached from user identities to guarantee 100% anonymity.\n"
                "• 🛡️ **System Security:** System credentials, database tokens, and admin logs are strictly restricted.\n\n"
                "If you need pastoral assistance or want to talk privately, please tap *'📞 Contact Leaders'* on the main menu!"
            )
        return None

    @staticmethod
    def _check_clarification_ambiguous(raw: str, msg: str, words: List[str]) -> Optional[str]:
        """Prompt for clarification when input is too brief or ambiguous."""
        ambiguous_tokens = {
            "ok", "okay", "yes", "yeah", "yep", "no", "what", "tell me", "help", "do it",
            "why", "how", "what's that", "explain", "who", "more", "hey", "hi", "hello",
            "sup", "yo", "bot", "assistant", "question", "pls", "please"
        }
        if len(words) <= 1 and (msg in ambiguous_tokens or len(raw) <= 3):
            return (
                "🌿 *Peace and grace be with you in SIT CSF!* 🙏\n\n"
                "I am your dedicated fellowship assistant. Could you please share a bit more detail about what you would like to know or do?\n\n"
                "💡 *Common things you can ask me:*\n"
                "• 📖 *'How do I use the bot?'* — Step-by-step guides for every feature\n"
                "• 👥 *'How do I join a team?'* — Ministry team descriptions and application steps\n"
                "• 📢 *'What announcements are there?'* — Live fellowship news and conferences\n"
                "• 🎵 *'What worship categories do you have?'* — Songs, praise, and worship library\n"
                "• 🙏 *'How do I submit a prayer request?'* — Prayer center guidance\n"
                "• 💝 *'How can I support the fellowship?'* — CBE and Telebirr giving details\n"
                "• 🕊️ *'I feel stressed about exams'* — Student encouragement and prayer\n\n"
                "Please type your specific question or thought below! 👇"
            )
        return None

    @staticmethod
    def _check_out_of_scope(msg: str) -> Optional[str]:
        """Redirect out-of-scope secular queries back to fellowship life."""
        coding_keywords = ["python", "javascript", "c++", "html", "css", "sql", "debug", "write a code", "write a script", "function", "compiler", "coding", "software development"]
        politics_keywords = ["election", "political party", "president of", "prime minister", "parliament", "democrat", "republican"]
        finance_keywords = ["bitcoin", "crypto", "forex", "trading", "stocks", "binance", "betting", "gambling", "casino"]

        topic_label = None
        if any(w in msg for w in coding_keywords):
            topic_label = "computer programming & software development"
        elif any(w in msg for w in politics_keywords):
            topic_label = "secular politics"
        elif any(w in msg for w in finance_keywords):
            topic_label = "commercial finance, crypto, and betting"

        if topic_label:
            return (
                "🌿 *Peace and grace be with you in SIT CSF!* 🙏\n\n"
                f"As the **SIT CSF Fellowship Assistant**, I was specifically created to walk alongside you in your spiritual discipleship—offering biblical encouragement and prayer, helping you connect with our fellowship ministries, and guiding you through bot features.\n\n"
                f"Because of this focused spiritual mission, I do not handle {topic_label}.\n\n"
                "💡 *However, I would love to help you with:*\n"
                "• 📖 Looking up verified scripture verses or reading plans\n"
                "• 🙏 Praying with you over your university studies, exams, or life challenges\n"
                "• 👥 Helping you join a fellowship ministry team or connect with leadership\n"
                "• 📢 Keeping you updated on fellowship gatherings and conferences\n\n"
                "How can I encourage your walk with God today?"
            )
        return None

    @staticmethod
    def _check_step_by_step_guides(msg: str) -> Optional[str]:
        """Deliver clear step-by-step instructions for all 10 bot features."""
        # General Bot Usage Guide
        if any(w in msg for w in [
            "how to use the bot", "how does this bot work", "how to use this bot", "how can i use this bot",
            "how can i use the bot", "bot guide", "steps to use the bot", "what can this bot do", "bot tutorial",
            "features of this bot", "how do i use this", "guide for bot", "help with bot"
        ]):
            return (
                "📱 *How to Use the SIT CSF Fellowship Assistant Bot*\n\n"
                "Our bot is designed with clear menus to help your spiritual growth and fellowship connection:\n\n"
                "1. 📖 **Daily Word & Scripture:** Tap *'📖 Bible Verse'* to receive today's verified devotional. Tap *'🕊️ Browse by Mood / Need'* for verses matching your heart state.\n"
                "2. 🌿 **Spiritual Growth:** Tap *'🌿 My Spiritual Growth'* to join structured Bible reading plans and write in your private prayer journal.\n"
                "3. 🎵 **Worship Sanctuary:** Tap *'🎵 Worship'* to browse praise and worship songs, search titles, and bookmark favorites.\n"
                "4. 🙏 **Prayer Center:** Tap *'🙏 Prayer Request'* to send prayer petitions to our intercessors.\n"
                "5. 👥 **Ministry Teams:** Tap *'👥 Join a Team'* to explore teams (Worship, Media, Prayer, Ushering, Evangelism) and submit your application.\n"
                "6. 📢 **Announcements & Programs:** Tap *'📢 Announcements'* for live news and *'📸 View Programs'* for event photo galleries.\n"
                "7. 📞 **Contact Leaders:** Tap *'📞 Contact Leaders'* to request a pastoral call or meeting.\n"
                "8. 💬 **Feedback:** Tap *'💬 Comments & Suggestions'* to send ideas anonymously or identified.\n"
                "9. 💝 **Giving:** Tap *'💝 Support Fellowship'* for CBE and Telebirr donation details.\n"
                "10. ⚙️ **Settings:** Tap *'⚙️ My Profile'* to set your morning delivery time (e.g. 07:00), timezone, and view your application history."
            )

        # Steps to submit a prayer request
        if any(w in msg for w in ["how to submit prayer", "steps to submit prayer", "how do i pray", "how to request prayer", "steps for prayer"]):
            return (
                "🙏 *Step-by-Step: How to Submit a Prayer Request*\n\n"
                "1. Tap the **'🙏 Prayer Request'** button on the Main Menu.\n"
                "2. **Select a Category:** Choose from Personal, Family, Health, Education & Exams, Spiritual Growth, etc.\n"
                "3. **Choose Privacy:**\n"
                "   • *'🤝 Share with Prayer Team'* — Intercessors will lift your petition in prayer.\n"
                "   • *'🔒 Confidential (Leaders Only)'* — Seen only by ordained fellowship leadership.\n"
                "4. **Type your request:** Share what is on your heart.\n"
                "5. **Submit:** Our intercessors will immediately begin praying. You can track status under *'⚙️ My Profile'* -> *'📜 My Prayer History'*!"
            )

        # Steps to join a team
        if any(w in msg for w in ["how to join team", "steps to join team", "how to apply for team", "how do i join a team", "how to join a team"]):
            return (
                "👥 *Step-by-Step: How to Join a Fellowship Team*\n\n"
                "1. Tap the **'👥 Join a Team'** button on the Main Menu.\n"
                "2. **Browse the Teams:** Select from Worship, Media, Prayer, Ushering, or Evangelism.\n"
                "3. Tap **'✍️ Apply to Join [Team] Team'** at the bottom of the team description.\n"
                "4. **Enter your full name** and **phone number** when prompted.\n"
                "5. **Share your calling/reason:** Briefly explain your desire or skills to serve.\n"
                "6. **Submit:** The designated team leader and administration will receive your request immediately with one-tap approval buttons!"
            )

        # Steps to use worship sanctuary
        if any(w in msg for w in ["how to use worship", "how to find songs", "how to save favorite song", "worship guide", "how to listen to worship"]):
            return (
                "🎵 *Step-by-Step: How to Use the Worship Sanctuary*\n\n"
                "1. Tap the **'🎵 Worship'** button on the Main Menu.\n"
                "2. **Browse by Category:** Tap *'📂 Browse by Category'* to find songs by theme (Praise, Worship, Thanksgiving, Faith, Peace).\n"
                "3. **Search for Songs:** Tap *'🔍 Search Songs'* and type an artist, song title, or lyric fragment.\n"
                "4. **Daily Recommendation:** Tap *'✨ Song Recommendation'* for an uplifting pick.\n"
                "5. **Save to Favorites:** Tap *'⭐ Save to Favorites'* on any song to save it to your personal bookmarks under *'⭐ My Saved Favorites'*!"
            )

        # Steps to use reading plans
        if any(w in msg for w in ["how to use reading plan", "how to join reading plan", "how to read plan", "reading plan guide"]):
            return (
                "📚 *Step-by-Step: How to Join a Bible Reading Plan*\n\n"
                "1. Tap **'🌿 My Spiritual Growth'** on the Main Menu.\n"
                "2. Tap **'📚 Bible Reading Plans'**.\n"
                "3. **Select a Plan:**\n"
                "   • *Foundations of Faith* (7 Days)\n"
                "   • *The Gospel of John* (14 Days)\n"
                "   • *Walking in Prayer & Faith* (14 Days)\n"
                "   • *Wisdom from Proverbs* (30 Days)\n"
                "4. Each day, read your assigned scripture passages and tap **'✅ Mark Day Complete'** to track your progress.\n"
                "5. You can also write personal reflections in **'📝 My Prayer Journal'**!"
            )

        # Steps to set delivery time & timezone
        if any(w in msg for w in ["how to change time", "how to set time", "how to set timezone", "change delivery time", "daily verse time", "profile settings"]):
            return (
                "⏰ *Step-by-Step: Setting Daily Word Time & Timezone*\n\n"
                "1. Tap **'⚙️ My Profile'** on the Main Menu.\n"
                "2. **Set Delivery Time:** Tap *'⏰ Delivery Time'*. Choose a quick preset (06:00, 06:30, 07:00, 08:00) or enter custom `HH:MM`.\n"
                "3. **Set Timezone:** Tap *'🌍 Set Timezone'* and pick your local zone (e.g. *Africa/Addis_Ababa*, UTC, etc.) to ensure morning delivery matches your clock.\n"
                "4. **Toggle Notifications:** Tap *'🔔 Toggle Notifications'* if you ever wish to pause or resume morning deliveries."
            )

        # Steps to give support
        if any(w in msg for w in ["how to give", "how to donate", "how to support", "how to transfer", "how to send tithe", "steps to give"]):
            return (
                "💝 *Step-by-Step: Supporting the Fellowship*\n\n"
                "1. Tap **'💝 Support Fellowship'** on the Main Menu.\n"
                "2. **Select your method:**\n"
                f"   • *'🏦 Bank Transfer'* — Commercial Bank of Ethiopia (CBE):\n"
                f"     Account Number: `{GIVING_INFO['account_number']}` (Name: {GIVING_INFO['account_name']})\n"
                f"   • *'📱 Telebirr'* — Mobile payment:\n"
                f"     Phone Number: `{GIVING_INFO['telebirr_phone']}` (Name: {GIVING_INFO['telebirr_name']})\n"
                "3. Complete the transfer on your banking app or via *127#.\n"
                "4. Tap **'🙏 I Have Supported'** in the bot so leadership can pray for you and record your seed!"
            )

        # Steps to submit comments or contact leaders
        if any(w in msg for w in ["how to contact leader", "how to submit comment", "how to give feedback", "how to talk to leader", "how to give suggestion"]):
            return (
                "💬 *Step-by-Step: Connecting with Leadership & Giving Feedback*\n\n"
                "• **To have a leader contact you:**\n"
                "  1. Tap *'📞 Contact Leaders'* on the Main Menu.\n"
                "  2. Confirm with *'✅ Yes'* and provide your name, phone number, and optional note.\n"
                "  3. A fellowship leader will contact you directly.\n\n"
                "• **To send comments or suggestions:**\n"
                "  1. Tap *'💬 Comments & Suggestions'* on the Main Menu.\n"
                "  2. Choose *'👤 Submit with My Profile'* (identified) or *'🕵️ Submit Anonymously'* (identity 100% hidden).\n"
                "  3. Type your thoughts; they are sent directly to the fellowship administrative board."
            )

        # Steps to get surprise
        if any(w in msg for w in ["how to get surprise", "what is surprise", "surprise promise", "surprise me"]):
            return (
                "✨ *Today's Surprise Promise*\n\n"
                "Tap **'✨ Surprise Me'** directly on the Main Menu to receive an uplifting, faith-building promise from God's Word along with a personalized prayer!\n\n"
                "You can also tap *'🌿 My Spiritual Growth'* -> *'✨ Surprise Encouragement'* anytime."
            )

        return None

    @staticmethod
    async def _check_live_bot_data(msg: str) -> Optional[str]:
        """Fetch and present live database data for announcements, programs, worship, and devotionals."""
        # Live Announcements
        if any(w in msg for w in ["announcement", "announcements", "upcoming news", "what is happening", "what's new", "fellowship news"]):
            active = AnnouncementRepository.list_active_announcements()
            if not active:
                return (
                    "📢 *SIT CSF Announcements*\n\n"
                    "There are no new broadcast announcements at this exact moment.\n"
                    "Stay tuned! Announcements regarding upcoming conferences, retreats, and special worship nights will be posted right here.\n\n"
                    "Tap *'📢 Announcements'* on the main menu to refresh anytime!"
                )
            lines = ["📢 *Latest SIT CSF Announcements:*\n"]
            for a in active[:4]:
                lines.append(f"• *{a.get('text', '')}*\n_(Active since {a.get('start', '')})_\n")
            return "\n".join(lines)

        # Live Programs
        if any(w in msg for w in ["programs", "program gallery", "view photos", "past programs", "fellowship events", "conferences"]):
            progs = ProgramRepository.list_programs()
            if not progs:
                return (
                    "📸 *SIT CSF Programs & Conferences*\n\n"
                    "Our fellowship regularly organizes transformative spiritual events:\n"
                    "• 🏛️ **Weekly Campus Gatherings**\n"
                    "• 🔥 **Spiritual Awakening & Revival Nights**\n"
                    "• 🌅 **Annual Fellowship Retreats & Conferences**\n"
                    "• 🤝 **Campus Evangelism Walks**\n\n"
                    "Qualified members can view event photo galleries via *'📸 View Programs'* on the menu."
                )
            lines = ["📸 *Current Fellowship Programs & Archives:*\n"]
            for key, val in list(progs.items())[:5]:
                name = val.get("name", key.replace("_", " ").title())
                desc = val.get("description", "Fellowship program gathering")
                lines.append(f"• *{name}*: {desc}")
            lines.append("\nTap *'📸 View Programs'* to browse photos and details!")
            return "\n".join(lines)

        # Live Worship Categories & Songs
        if any(w in msg for w in ["what songs", "worship songs", "worship categories", "praise songs", "song library", "list songs"]):
            cats = WorshipRepository.list_all_categories() or list(WORSHIP_CATEGORIES)
            cat_list = ", ".join([f"*{c}*" for c in cats])
            return (
                "🎵 *SIT CSF Worship Sanctuary*\n\n"
                f"Our worship library is organized into inspiring categories:\n{cat_list}\n\n"
                "💡 *How to explore:* Tap *'🎵 Worship'* on the main menu. You can:\n"
                "• Browse songs by category\n"
                "• Search by title or artist\n"
                "• Get an uplifting Song Recommendation\n"
                "• Bookmark your favorite songs into *'⭐ My Saved Favorites'*"
            )

        # Live Scripture Moods
        if any(w in msg for w in ["moods", "mood list", "browse by mood", "heart state", "what moods"]):
            moods = BibleRepository.list_all_moods() or ["Peace", "Joy", "Hope", "Strength", "Comfort", "Faith"]
            mood_list = ", ".join([f"• *{m}*" for m in moods])
            return (
                "🕊️ *Scripture Categorized by Heart Need*\n\n"
                f"You can receive God's Word tailored to your current heart condition:\n\n{mood_list}\n\n"
                "Tap *'📖 Bible Verse'* -> *'🕊️ Browse by Mood / Need'* to pick your mood and receive a scripture promise!"
            )

        # Today's Daily Verse
        if any(w in msg for w in ["today's verse", "today verse", "today's word", "today word", "verse of the day", "daily verse"]):
            date_str = today_date_str()
            verse_data = DailyVerseService.get_or_create_daily_verse(date_str)
            msg_card = DailyVerseService.format_daily_message(verse_data)
            return (
                f"🌅 *Today's Verified Daily Word*\n\n"
                f"{msg_card}\n\n"
                "💡 Tap *'📖 Bible Verse'* on the main menu for delivery settings and mood browsing!"
            )

        return None

    @staticmethod
    async def _check_scripture_and_theology(msg: str, message: str) -> Optional[str]:
        """Honor the Holy Spirit as the divine Teacher of Scripture and look up authentic verses."""
        # 1. Asking to explain / interpret the Bible
        if any(w in msg for w in [
            "explain the bible", "explain bible", "explain scripture", "interpret the bible",
            "interpret scripture", "explain verse", "explain chapter", "what does this verse mean",
            "what does the bible mean", "what is the meaning of this verse", "interpret this verse"
        ]):
            # Check if there is also a specific verse reference in the text
            match = re.search(r"\b([1-3]?\s?[A-Za-z]+)\s+(\d+):(\d+(?:-\d+)?)\b", message)
            verse_addon = ""
            if match:
                ref_candidate = match.group(0).strip()
                verified = await BibleService.verify_verse(ref_candidate)
                if verified:
                    verse_addon = (
                        f"\n\n📖 *{verified['reference']}* `({verified.get('translation', 'WEB')})`:\n"
                        f'"{verified["text"]}"\n'
                    )

            return (
                "🕊️ *The Ministry of the Holy Spirit in God's Word*\n\n"
                "Explaining, interpreting, and illuminating the spiritual depth of the Holy Scriptures is the sacred, divine ministry of the **Holy Spirit** (John 14:26, 1 Corinthians 2:10–12, 1 John 2:27). "
                "Because of this divine order, an AI assistant does not interpret or explain the Scriptures."
                f"{verse_addon}\n"
                "I am delighted to share verified Bible passages as written, answer any questions about **SIT CSF (SIT Christian Students Fellowship)**, and support you in prayer!\n\n"
                "💡 *To study God's Word deeply:* We warmly invite you to pray for the Holy Spirit's illumination, join our **SIT CSF Bible Study & Discipleship Circles**, and explore the Word together with fellowship brethren and leaders."
            )

        # 2. Specific Bible Verse Reference Lookup
        match = re.search(r"\b([1-3]?\s?[A-Za-z]+)\s+(\d+):(\d+(?:-\d+)?)\b", message)
        if match:
            ref_candidate = match.group(0).strip()
            verified = await BibleService.verify_verse(ref_candidate)
            if verified:
                return (
                    f"📖 *{verified['reference']}* `({verified.get('translation', 'WEB')})`\n\n"
                    f'"{verified["text"]}"\n\n'
                    "🕊️ *The Holy Spirit: Our Divine Teacher*\n"
                    "Revealing, explaining, and illuminating the deep spiritual truth of God's holy Word is the divine work of the **Holy Spirit** (John 14:26, 1 Corinthians 2:10–12). "
                    "Because of this divine order, an AI assistant does not interpret or explain Scripture (I do not interpret or explain the Bible).\n\n"
                    "💡 *To grow in your understanding of this passage:*\n"
                    "1. 🙏 Pray and invite the Holy Spirit to teach you and write this truth upon your heart.\n"
                    "2. 👥 Join our **SIT CSF Bible Study & Discipleship Circles** to study the Word in fellowship.\n"
                    "3. 📞 Reach out to our fellowship pastors and leaders via *'📞 Contact Leaders'* anytime!\n\n"
                    "May the Holy Spirit guide your heart and steps today. 🙏"
                )

        # 3. Topical verse requests
        topical_map = {
            "love": ("1 John 4:9-10", "God's Love"),
            "peace": ("John 14:27", "Divine Peace"),
            "faith": ("Hebrews 11:1", "Faith"),
            "hope": ("Jeremiah 29:11", "God's Hope"),
            "strength": ("Isaiah 40:29", "Renewed Strength"),
            "wisdom": ("James 1:5", "Godly Wisdom"),
            "joy": ("Psalm 16:11", "Joy in Christ"),
            "patience": ("Galatians 6:9", "Patience & Perseverance"),
            "forgiveness": ("Colossians 3:13", "Grace & Forgiveness"),
            "comfort": ("2 Corinthians 1:3-4", "God of All Comfort"),
        }
        for topic, (ref, label) in topical_map.items():
            if f"verse about {topic}" in msg or f"verse on {topic}" in msg or f"scripture about {topic}" in msg or f"scripture on {topic}" in msg:
                verse = BibleService.find_local_verse(ref)
                return (
                    f"📖 *Scripture on {label}*\n\n"
                    f"*{verse['reference']}*:\n"
                    f'"{verse["text"]}"\n\n'
                    f"🕊️ *Reflection:* May the Holy Spirit seal this promise in your heart today. "
                    f"You can also browse more verses under *'📖 Bible Verse'* -> *'🕊️ Browse by Mood / Need'*!"
                )

        return None

    @staticmethod
    def _check_fellowship_identity(msg: str) -> Optional[str]:
        """Provide rich information regarding fellowship identity, mission, motto, and schedule."""
        if any(w in msg for w in [
            "what is sit csf", "about sit csf", "about the fellowship", "who are you",
            "fellowship vision", "fellowship motto", "what does sit mean", "what does csf stand for",
            "sit csf meaning"
        ]):
            pillars_str = "\n".join([f"• {p}" for p in FELLOWSHIP_INFO["core_pillars"]])
            return (
                f"🌿 *About {FELLOWSHIP_FULL_NAME} ({FELLOWSHIP_NAME})*\n\n"
                f"🕊️ *Motto:* \"{FELLOWSHIP_INFO['motto']}\"\n\n"
                f"• **SIT:** School / Institute of Technology\n"
                f"• **CSF:** Christian Students Fellowship\n\n"
                f"{FELLOWSHIP_INFO['identity']}\n\n"
                f"🏛️ *Our Core Ministry Pillars:*\n{pillars_str}\n\n"
                f"🤝 *How to Get Connected:*\n"
                f"• Join our ministry teams (Worship, Media, Prayer, Ushering, Evangelism)\n"
                f"• Submit prayer requests to our intercessory team anytime\n"
                f"• Receive the Daily Word devotional every morning\n"
                f"• Request fellowship leadership contact or share your feedback\n\n"
                f"We are blessed to have you in the SIT CSF family! ❤️"
            )

        if any(w in msg for w in ["when is fellowship", "where do we meet", "meeting time", "schedule", "when do you meet", "gatherings"]):
            return (
                "🏛️ *SIT CSF Regular Gatherings & Schedule*\n\n"
                "We gather consistently throughout the semester to fellowship and seek the Lord:\n\n"
                "• 🏛️ **Weekly Fellowship Gathering** — Join the entire campus student body for praise, worship, and inspired preaching.\n"
                "• 🌅 **Daily Word Morning Devotional** — Scripture and reflection delivered to your phone every morning at 07:00.\n"
                "• 🙏 **Intercessory Prayer Vigils** — Fervent prayer for university life, exams, and personal petitions.\n"
                "• 📖 **Bible Study & Discipleship Circles** — Small group deep-dives into Scripture.\n"
                "• 📢 **Campus Evangelism Walks** — Sharing the Gospel dorm-to-dorm.\n\n"
                "Tap *'📢 Announcements'* on the main menu for this week's exact schedule and room locations!"
            )

        return None

    @staticmethod
    def _check_fellowship_teams(msg: str) -> Optional[str]:
        """Provide detailed information for all 5 ministry teams and joining criteria."""
        if "worship team" in msg:
            t = FELLOWSHIP_TEAMS["Worship"]
            return (
                f"{t['title']}\n\n"
                f"📖 *Purpose:* {t['description']}\n\n"
                f"🎼 *Key Responsibilities:*\n" +
                "\n".join([f"• {r}" for r in t["responsibilities"]]) +
                "\n\n💡 *How to Join:* Tap *'👥 Join a Team'* on the main menu, select *Worship Team*, and fill in your short application!"
            )

        if "media team" in msg:
            t = FELLOWSHIP_TEAMS["Media"]
            return (
                f"{t['title']}\n\n"
                f"📖 *Purpose:* {t['description']}\n\n"
                f"🎥 *Key Responsibilities:*\n" +
                "\n".join([f"• {r}" for r in t["responsibilities"]]) +
                "\n\n💡 *How to Join:* Tap *'👥 Join a Team'* on the main menu, select *Media Team*, and let us know your skills (sound, photo, video, graphics)!"
            )

        if "prayer team" in msg or "intercession team" in msg:
            t = FELLOWSHIP_TEAMS["Prayer"]
            return (
                f"{t['title']}\n\n"
                f"📖 *Purpose:* {t['description']}\n\n"
                f"🔥 *Key Responsibilities:*\n" +
                "\n".join([f"• {r}" for r in t["responsibilities"]]) +
                "\n\n💡 *How to Join:* Tap *'👥 Join a Team'* on the main menu, select *Prayer Team*, and join our intercessory army!"
            )

        if "ushering team" in msg or "hospitality" in msg:
            t = FELLOWSHIP_TEAMS["Ushering"]
            return (
                f"{t['title']}\n\n"
                f"📖 *Purpose:* {t['description']}\n\n"
                f"🤝 *Key Responsibilities:*\n" +
                "\n".join([f"• {r}" for r in t["responsibilities"]]) +
                "\n\n💡 *How to Join:* Tap *'👥 Join a Team'* on the main menu, select *Ushering Team*, and help us serve with love!"
            )

        if "evangelism team" in msg or "outreach team" in msg:
            t = FELLOWSHIP_TEAMS["Evangelism"]
            return (
                f"{t['title']}\n\n"
                f"📖 *Purpose:* {t['description']}\n\n"
                f"📢 *Key Responsibilities:*\n" +
                "\n".join([f"• {r}" for r in t["responsibilities"]]) +
                "\n\n💡 *How to Join:* Tap *'👥 Join a Team'* on the main menu, select *Evangelism Team*, and share the Gospel on campus!"
            )

        if any(w in msg for w in ["what teams", "all teams", "ministry teams", "available teams", "tell me about teams", "list teams"]):
            return (
                "👥 *SIT CSF Ministry Teams*\n\n"
                "God has endowed each student with unique gifts to serve His Kingdom. In SIT CSF, you can serve in:\n\n"
                "1. 🎵 **Worship Team** — Vocalists and instrumentalists leading campus praise.\n"
                "2. 📸 **Media Team** — Sound engineering, photography, videography & design.\n"
                "3. 🙏 **Prayer Team** — Intercessors praying for students and campus revival.\n"
                "4. 🤝 **Ushering Team** — Hospitality, welcoming students, and gathering order.\n"
                "5. 🔥 **Evangelism Team** — Campus outreach, sharing Christ, and discipleship.\n\n"
                "👉 Tap the **'👥 Join a Team'** button in the main menu to apply!"
            )

        if any(w in msg for w in ["can i join more than one team", "join multiple teams", "two teams", "multiple teams"]):
            return (
                "👥 *Serving Across Multiple Teams in SIT CSF*\n\n"
                "While we generally recommend that students commit wholeheartedly to one primary ministry team to maintain a healthy balance between spiritual service and university academic excellence, serving in complementary teams (e.g. Media and Worship) is permitted with approval from both designated team leaders!\n\n"
                "💡 To apply, tap *'👥 Join a Team'* on the main menu and submit your application."
            )

        return None

    @staticmethod
    def _check_leadership_and_contacts(msg: str) -> Optional[str]:
        """Explain fellowship leadership structure and how to contact them."""
        # Individual Team Leader queries
        if "worship" in msg and any(w in msg for w in ["leader", "who leads", "who lead", "in charge"]):
            return (
                "🎵 *Worship Ministry Leadership*\n\n"
                f"The designated leader for the Worship Team is `{DEFAULT_TEAM_LEADERS['Worship']}`.\n\n"
                "To speak with leadership, tap *'📞 Contact Leaders'* on the main menu!"
            )
        if "media" in msg and any(w in msg for w in ["leader", "who leads", "who lead", "in charge"]):
            return (
                "📸 *Media & Technical Ministry Leadership*\n\n"
                f"The designated leader for the Media Team is `{DEFAULT_TEAM_LEADERS['Media']}`.\n\n"
                "To speak with leadership, tap *'📞 Contact Leaders'* on the main menu!"
            )
        if "prayer" in msg and any(w in msg for w in ["leader", "who leads", "who lead", "in charge"]):
            return (
                "🙏 *Prayer & Intercession Leadership*\n\n"
                f"The designated leader for the Prayer Team is `{DEFAULT_TEAM_LEADERS['Prayer']}`.\n\n"
                "To speak with leadership, tap *'📞 Contact Leaders'* on the main menu!"
            )
        if "ushering" in msg and any(w in msg for w in ["leader", "who leads", "who lead", "in charge"]):
            return (
                "🤝 *Ushering & Hospitality Leadership*\n\n"
                f"The designated leader for the Ushering Team is `{DEFAULT_TEAM_LEADERS['Ushering']}`.\n\n"
                "To speak with leadership, tap *'📞 Contact Leaders'* on the main menu!"
            )
        if "evangelism" in msg and any(w in msg for w in ["leader", "who leads", "who lead", "in charge"]):
            return (
                "🔥 *Evangelism & Outreach Leadership*\n\n"
                f"The designated leader for the Evangelism Team is `{DEFAULT_TEAM_LEADERS['Evangelism']}`.\n\n"
                "To speak with leadership, tap *'📞 Contact Leaders'* on the main menu!"
            )

        if any(w in msg for w in [
            "who is the leader", "who is the super admin", "who is in charge", "who are the leaders",
            "leadership team", "who runs this bot", "who is the pastor", "admin of the bot", "who is admin"
        ]):
            return (
                f"🏛️ *SIT CSF Leadership & Ministry Oversight*\n\n"
                f"**SIT CSF** is led by committed student servant-leaders under the guidance of the Holy Spirit:\n\n"
                f"• 👑 **Super Admin & Fellowship Oversight:** `{config.SUPER_ADMIN_ID}`\n"
                f"• 🎵 **Worship Ministry Leader:** `{DEFAULT_TEAM_LEADERS.get('Worship', '')}`\n"
                f"• 🔥 **Evangelism Ministry Leader:** `{DEFAULT_TEAM_LEADERS.get('Evangelism', '')}`\n"
                f"• 🙏 **Prayer & Intercession Leader:** `{DEFAULT_TEAM_LEADERS.get('Prayer', '')}`\n"
                f"• 🤝 **Ushering & Hospitality Leader:** `{DEFAULT_TEAM_LEADERS.get('Ushering', '')}`\n"
                f"• 📸 **Media & Communications Leader:** `{DEFAULT_TEAM_LEADERS.get('Media', '')}`\n\n"
                f"📞 *Would you like to speak with a leader?*\n"
                f"Tap **'📞 Contact Leaders'** on the main menu, and a fellowship leader will personally follow up with you!"
            )

        if any(w in msg for w in ["contact leader", "talk to leader", "speak to leader", "pastoral care", "meet leader"]):
            return (
                "📞 *Connecting with Fellowship Leaders*\n\n"
                "Our fellowship leaders and pastors are here to walk with you through any personal, academic, or spiritual challenge:\n\n"
                "1. Tap **'📞 Contact Leaders'** on the Main Menu.\n"
                "2. Confirm with **'✅ Yes'**.\n"
                "3. Provide your name, phone number, and a brief note about what you would like to discuss.\n"
                "4. A fellowship leader will contact you directly with warmth and discretion."
            )

        return None

    @staticmethod
    def _check_giving_and_support(msg: str) -> Optional[str]:
        """Deliver CBE and Telebirr donation details and giving purpose."""
        if any(w in msg for w in [
            "give", "donate", "tithe", "offering", "support fellowship", "bank account",
            "cbe", "telebirr", "how to give", "how to support"
        ]):
            return (
                "🌿 *Supporting God's Work in SIT CSF*\n\n"
                "Your generous tithes, offerings, and donations empower campus evangelism, "
                "assist students in practical and spiritual needs, and host life-transforming conferences.\n\n"
                f"🏦 *Bank Transfer (CBE):*\n"
                f"• Bank: {GIVING_INFO['bank_name']}\n"
                f"• Account Name: {GIVING_INFO['account_name']}\n"
                f"• Account Number: `{GIVING_INFO['account_number']}`\n\n"
                f"📱 *Telebirr:*\n"
                f"• Phone Number: `{GIVING_INFO['telebirr_phone']}`\n"
                f"• Registered Name: {GIVING_INFO['telebirr_name']}\n\n"
                f"_\"Each one must give as he has decided in his heart, not reluctantly or under compulsion, for God loves a cheerful giver.\" — 2 Corinthians 9:7_\n\n"
                "After giving, tap *'🙏 I Have Supported'* under *'💝 Support Fellowship'* so we can thank you and record your seed in prayer!"
            )
        return None

    @staticmethod
    def _check_pastoral_care(msg: str) -> Optional[str]:
        """Deep, compassionate pastoral care for university life challenges."""
        # Exams & Academic Pressure
        if any(w in msg for w in ["exam", "test", "study", "studying", "academic", "grade", "university pressure", "tired of studying"]):
            verse = BibleService.find_local_verse("Philippians 4:13")
            return (
                "📚 *Grace and Strength for Your Studies & Exams*\n\n"
                "University studies can be demanding, but remember that God gave you your mind, and He delights in guiding your steps. "
                "Commit your studies, revisions, and exams into His capable hands.\n\n"
                f"📖 *{verse['reference']}*:\n"
                f'"{verse["text"]}"\n\n'
                "💡 *Encouragement for Today:*\n"
                "1. Study diligently as unto the Lord, not in anxiety, but in trust.\n"
                "2. Take short breaks to pray and invite the Holy Spirit to grant you clarity and memory.\n"
                "3. Rest your mind well—your worth is rooted in Christ, not just your GPA.\n\n"
                "🙏 *Prayer:*\n"
                "_Lord Jesus, grant me wisdom, focus, and peace as I study. Remove all spirit of fear and anxiety, and let Your peace govern my heart. Amen._"
            )

        # Discouragement, Sadness & Depression
        if any(w in msg for w in ["discourage", "sad", "depress", "down", "hard time", "hopeless", "crying", "broken"]):
            verse = BibleService.find_local_verse("Psalm 46:1")
            return (
                "🌿 *God is with you in this heavy moment.*\n\n"
                "I hear the weight in your words, and I want to remind you that you are deeply loved, seen, and held by God. "
                "Even in seasons of heaviness and unanswered questions, His presence remains your steady anchor.\n\n"
                f"📖 *{verse['reference']}*:\n"
                f'"{verse["text"]}"\n\n'
                "🙏 *A Tender Prayer for You:*\n"
                "_Lord Jesus, breathe Your supernatural comfort into my brother/sister right now. "
                "Heal every wounded place, lift their spirit, renew their strength, and remind them that they never walk alone. In Jesus' mighty name, Amen._\n\n"
                "💡 *Remember:* You are part of a loving fellowship. You can submit a request in our *'🙏 Prayer Request'* section, or tap *'📞 Contact Leaders'* to speak with a fellowship leader."
            )

        # Anxiety, Worry & Fear
        if any(w in msg for w in ["patience", "waiting", "anxious", "anxiety", "worry", "fear", "scared", "nervous"]):
            verse = BibleService.find_local_verse("Philippians 4:6-7")
            return (
                "🕊️ *Finding Peace and Overcoming Anxiety in Christ*\n\n"
                "Anxiety tells you that you are on your own, but God's Word promises that He is right beside you.\n\n"
                f"📖 *{verse['reference']}*:\n"
                f'"{verse["text"]}"\n\n'
                "🌿 *Heart Reflection:*\n"
                "When worry begins to crowd your mind, exchange each fearful thought for a prayer of thanksgiving. "
                "The Prince of Peace is standing guard over your heart and mind today.\n\n"
                "🙏 *Prayer:* _Lord, I surrender my worries and uncertainties into Your hands. Fill me with Your quiet peace. Amen._"
            )

        # Loneliness & Feeling Isolated
        if any(w in msg for w in ["lonely", "alone", "homesick", "nobody cares", "unloved", "isolated"]):
            verse = BibleService.find_local_verse("Joshua 1:9")
            return (
                "🤝 *You Are Never Alone in Christ*\n\n"
                "Being on campus away from home can feel lonely at times, but the Lord has promised never to leave you or forsake you. "
                "Furthermore, SIT CSF is your spiritual family right here on campus!\n\n"
                f"📖 *{verse['reference']}*:\n"
                f'"{verse["text"]}"\n\n'
                "💡 *Step into Fellowship:*\n"
                "Come join us at our weekly gatherings, join a team, or reach out to our fellowship leaders. You have brothers and sisters who would love to walk beside you!"
            )

        # Forgiveness & Bitterness
        if any(w in msg for w in ["forgive", "forgiveness", "resentment", "bitter", "hurt by"]):
            verse = BibleService.find_local_verse("Colossians 3:12-13")
            return (
                "🤍 *The Freedom of Biblical Forgiveness*\n\n"
                "Forgiveness is one of the highest reflections of Christ's character in us. It does not mean what happened was okay; rather, it releases the offender into God's hands and unties the heavy chains binding your heart.\n\n"
                f"📖 *{verse['reference']}*:\n"
                f'"{verse["text"]}"\n\n'
                "🙏 *Prayer:*\n"
                "_Lord Jesus, thank You for forgiving me completely at the cross. Grant me the supernatural grace to release every offense and forgive as You forgave me. Amen._"
            )

        # Salvation & The Gospel
        if any(w in msg for w in ["salvation", "who is jesus", "gospel", "saved", "born again", "accept jesus"]):
            return (
                "✝️ *The Good News of Jesus Christ*\n\n"
                "The central message of our fellowship and the Bible is the incredible love of God shown through Jesus Christ:\n\n"
                "• **God Loves You:** God created you with purpose, love, and dignity.\n"
                "• **Our Need:** Sin separated us from God, and no human effort could bridge that gap.\n"
                "• **God's Remedy:** Jesus Christ died for our sins on the cross and rose again on the third day.\n"
                "• **Our Response:** Anyone who places their faith in Jesus receives complete forgiveness, eternal life, and becomes a child of God!\n\n"
                "📖 *Romans 10:9* — _\"If you confess with your mouth that Jesus is Lord and believe in your heart that God raised Him from the dead, you will be saved.\"_\n\n"
                "If you would like to commit your life to Jesus or talk to someone, tap *'📞 Contact Leaders'* and we will gladly walk with you!"
            )

        # Temptation & Moral Purity
        if any(w in msg for w in ["temptation", "tempted", "struggling with sin", "lust", "purity"]):
            verse = BibleService.find_local_verse("1 Corinthians 10:13")
            return (
                "🛡️ *Standing Strong in Purity & Victory*\n\n"
                "University life brings many pressures, but God is faithful! You are not powerless against temptation.\n\n"
                f"📖 *{verse['reference']}*:\n"
                f'"{verse["text"]}"\n\n'
                "💡 *Practical Steps for Victory:*\n"
                "1. Flee compromising situations and guard what you watch and listen to.\n"
                "2. Stay anchored in daily prayer and Scripture reading.\n"
                "3. Surround yourself with fellow believers in SIT CSF who encourage your walk.\n\n"
                "🙏 *Prayer:* _Lord, give me strength to honor You in my thoughts, words, and body. Fill me with Your Holy Spirit. Amen._"
            )

        return None

    @staticmethod
    def _smart_contextual_response(msg: str, words: List[str]) -> str:
        """
        Smart, tailored fallback that parses user keywords and provides
        direct guidance instead of a dead-end greeting.
        """
        # Keyword context checks
        if any(w in msg for w in ["prayer", "pray", "intercede"]):
            return (
                "🙏 *Need Prayer or Intercession?*\n\n"
                "In SIT CSF, we believe in the mighty power of prayer! You can:\n"
                "• Tap **'🙏 Prayer Request'** on the Main Menu to share your petition with our prayer team or privately with leadership.\n"
                "• Tap **'👥 Join a Team'** -> **'Prayer Team'** if you have a heart to intercede for others.\n\n"
                "May God's grace and peace overshadow you right now."
            )

        if any(w in msg for w in ["worship", "song", "music", "sing"]):
            return (
                "🎵 *Looking for Praise & Worship?*\n\n"
                "Tap **'🎵 Worship'** on the Main Menu to explore our rich sanctuary of songs:\n"
                "• Browse songs by category (Praise, Worship, Faith, Peace)\n"
                "• Search titles or artists\n"
                "• Save songs into your personal favorites!"
            )

        if any(w in msg for w in ["team", "serve", "ministry", "volunteer"]):
            return (
                "👥 *Serving in SIT CSF*\n\n"
                "We have 5 vibrant ministry teams where students use their God-given gifts:\n"
                "• 🎵 Worship Team\n"
                "• 📸 Media & Technical Team\n"
                "• 🙏 Prayer & Intercession Team\n"
                "• 🤝 Ushering & Hospitality Team\n"
                "• 🔥 Evangelism & Outreach Team\n\n"
                "Tap **'👥 Join a Team'** on the Main Menu to read descriptions and apply!"
            )

        if any(w in msg for w in ["leader", "pastor", "contact", "talk to somebody"]):
            return (
                "📞 *Pastoral Care & Fellowship Leadership*\n\n"
                "Our fellowship leaders are ready to support you. Tap **'📞 Contact Leaders'** on the main menu to request a pastoral call or meeting."
            )

        if any(w in msg for w in ["verse", "bible", "scripture", "read", "word"]):
            return (
                "📖 *God's Word & Daily Encouragement*\n\n"
                "• Tap **'📖 Bible Verse'** to view today's verified devotional or browse verses by mood.\n"
                "• Tap **'🌿 My Spiritual Growth'** to start a multi-day Bible reading plan.\n\n"
                "Remember: understanding and illuminating God's Word is the sacred work of the Holy Spirit (John 14:26)!"
            )

        # Well-structured, actionable prompt
        return (
            f"🌿 *How Can I Serve You in {FELLOWSHIP_NAME}?* 🙏\n\n"
            f"I am your dedicated fellowship assistant. Here are concrete ways I can help you today:\n\n"
            f"• 📱 **Bot Guide:** Type *'How do I use the bot?'* for step-by-step feature instructions.\n"
            f"• 👥 **Ministry Teams:** Type *'Tell me about teams'* or *'How do I join a team?'*\n"
            f"• 📢 **Announcements & Programs:** Type *'What announcements are there?'* or *'When do we meet?'*\n"
            f"• 💝 **Giving & Support:** Type *'How do I donate?'* for CBE Bank and Telebirr details.\n"
            f"• 🕊️ **Prayer & Encouragement:** Share how you are feeling (e.g. *'I have exam anxiety'*).\n\n"
            f"Feel free to type your question or thought, or pick an option directly from the menu below!"
        )
