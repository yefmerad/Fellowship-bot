"""
Daily Bible Verse Service for SIT CSF Fellowship Bot (TOP PRIORITY).
Intelligently selects and prepares daily verified devotional scripture with
thoughtful reflections, questions, and prayers.

Guarantees:
- Authentic scripture text from verified sources (never fabricated).
- Theme-based variety without repeating recent passages.
- Approval workflow support for administrators.
"""

import json
import logging
import random
from typing import Any, Dict, List, Optional
import httpx

from app.config import config
from app.constants import DAILY_VERSE_THEMES, DEFAULT_TIMEZONE, DEFAULT_BIBLE_TRANSLATION
from app.services.bible_service import BibleService
from app.repositories.daily_verse_repository import DailyVerseRepository
from app.utils.timezone import today_date_str, now_str
from app.utils.formatting import format_daily_verse_card

log = logging.getLogger(__name__)


class DailyVerseService:
    @staticmethod
    def get_or_create_daily_verse(date_str: Optional[str] = None, force_new: bool = False) -> Dict[str, Any]:
        """
        Retrieve today's daily verse or generate one if not yet selected.
        If force_new is True, generates a fresh selection for the date.
        """
        if not date_str:
            date_str = today_date_str(DEFAULT_TIMEZONE)

        existing = DailyVerseRepository.get_verse_for_date(date_str)
        if existing and not force_new:
            return existing

        return DailyVerseService.generate_daily_verse(date_str)

    @staticmethod
    def generate_daily_verse(date_str: str, preferred_theme: Optional[str] = None) -> Dict[str, Any]:
        """
        Select an authentic verified verse and generate reflection, question, and prayer.
        Ensures recent verses are excluded to maintain variety.
        """
        recent_refs = DailyVerseRepository.get_recent_references(days=45)
        all_verses = BibleService.get_database()

        # Filter out recently used passages
        candidates = [v for v in all_verses if v["reference"] not in recent_refs]
        if not candidates:
            candidates = all_verses  # Fallback if all have been cycled

        # Pick theme
        theme = preferred_theme or random.choice(DAILY_VERSE_THEMES)
        theme_matches = [v for v in candidates if theme.lower() in v.get("theme", "").lower()]
        selected_verse = random.choice(theme_matches) if theme_matches else random.choice(candidates)

        reference = selected_verse["reference"]
        verse_text = selected_verse["text"]
        translation = selected_verse.get("translation", "WEB")
        actual_theme = selected_verse.get("theme", theme)

        # Generate Devotional Content (Reflection, Question, Prayer)
        devotional = DailyVerseService._generate_devotional_content(reference, verse_text, actual_theme)

        verse_record = {
            "date": date_str,
            "reference": reference,
            "verse_text": verse_text,
            "translation": translation,
            "theme": actual_theme,
            "title": devotional.get("title", "Today's Word"),
            "reflection": devotional.get("reflection", ""),
            "question": devotional.get("question", ""),
            "prayer": devotional.get("prayer", ""),
            "is_approved": not config.AI_DAILY_APPROVAL_REQUIRED,
            "created_at": now_str(),
            "source": selected_verse.get("source", "Verified WEB Scripture"),
        }

        DailyVerseRepository.save_daily_verse(verse_record)
        log.info(f"✅ Daily verse generated for {date_str}: {reference} ({actual_theme})")
        return verse_record

    @staticmethod
    def _generate_devotional_content(reference: str, verse_text: str, theme: str) -> Dict[str, str]:
        """
        Generate or curate reflection, question, and prayer.
        Uses AI if configured, or thoughtful pastoral templates.
        """
        # If AI is available, attempt AI-assisted devotional synthesis
        if config.AI_API_KEY and config.AI_API_KEY != "your_ai_api_key_here":
            try:
                ai_result = DailyVerseService._ai_generate_devotional(reference, verse_text, theme)
                if ai_result:
                    return ai_result
            except Exception as e:
                log.warning(f"AI devotional generation failed: {e}. Using pastoral template.")

        # Pastoral template fallback
        return {
            "title": f"Walking in {theme}",
            "reflection": (
                f"In this passage, God reminds us of His unwavering character and divine presence. "
                f"Whatever challenges or decisions lie ahead today, anchor your confidence in His promises. "
                f"When we fix our eyes on the Lord, He fills our hearts with steadfast peace and heavenly direction."
            ),
            "question": f"How can you practically live out the truth of {reference} in your studies, relationships, and thoughts today?",
            "prayer": (
                f"Father, thank You for the truth and power of Your Word in {reference}. "
                f"Help me walk faithfully in Your love, wisdom, and grace throughout this day. In Jesus' name, Amen."
            ),
        }

    @staticmethod
    def _ai_generate_devotional(reference: str, verse_text: str, theme: str) -> Optional[Dict[str, str]]:
        """Call AI to generate title, reflection, question, and prayer for verified passage."""
        prompt = (
            f"Given this VERIFIED Bible passage:\n"
            f"Reference: {reference}\n"
            f"Text: \"{verse_text}\"\n"
            f"Theme: {theme}\n\n"
            f"Provide a devotional reflection formatted as JSON with the following keys:\n"
            f"- 'title': A short, inspiring daily title (3-6 words)\n"
            f"- 'reflection': A warm, spiritually enriching 2-3 sentence reflection/explanation\n"
            f"- 'question': One thoughtful personal reflection question for a Christian student\n"
            f"- 'prayer': A heartfelt, short 1-2 sentence prayer inspired by the passage\n"
            f"Return ONLY valid JSON."
        )

        headers = {
            "Authorization": f"Bearer {config.AI_API_KEY}",
            "Content-Type": "application/json",
        }
        base_url = config.AI_BASE_URL or "https://api.openai.com/v1"

        if config.AI_PROVIDER == "gemini":
            api_key = config.AI_API_KEY
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.AI_MODEL}:generateContent?key={api_key}"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.4}
            }
            with httpx.Client(timeout=15.0) as client:
                res = client.post(url, json=payload)
                if res.status_code == 200:
                    text = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    # Clean markdown code block if present
                    if text.startswith("```"):
                        text = text.split("```")[1]
                        if text.startswith("json"):
                            text = text[4:]
                    return json.loads(text.strip())
        else:
            url = f"{base_url.rstrip('/')}/chat/completions"
            payload = {
                "model": config.AI_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4,
            }
            with httpx.Client(timeout=15.0) as client:
                res = client.post(url, json=payload, headers=headers)
                if res.status_code == 200:
                    content = res.json()["choices"][0]["message"]["content"].strip()
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    return json.loads(content.strip())
        return None

    @staticmethod
    def format_daily_message(verse_data: Dict[str, Any]) -> str:
        """Render the complete, beautiful daily devotional card."""
        return format_daily_verse_card(
            reference=verse_data.get("reference", ""),
            verse_text=verse_data.get("verse_text", ""),
            translation=verse_data.get("translation", "WEB"),
            theme=verse_data.get("theme", "Spiritual Encouragement"),
            title=verse_data.get("title", "Today's Word"),
            reflection=verse_data.get("reflection", ""),
            question=verse_data.get("question", ""),
            prayer=verse_data.get("prayer", ""),
        )

    @staticmethod
    def approve_verse(date_str: str) -> bool:
        """Approve daily verse for delivery (used in manual approval mode)."""
        DailyVerseRepository.save_daily_verse({"date": date_str, "is_approved": True})
        return True
