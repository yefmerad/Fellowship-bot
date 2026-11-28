"""
Repository for Bible verses, moods, and legacy scripture data.
Fully backward compatible with existing bible_col structure:
{ "language": "English", "data": { mood: [ { "verse": "...", "text": "..." } ] } }
"""

from typing import Any, Dict, List, Optional
from app.database import col_bible
from app.constants import BIBLE_MOODS


class BibleRepository:
    @staticmethod
    def get_mood_data(language: str = "English") -> Dict[str, List[Dict[str, str]]]:
        """Fetch mood map for a given language."""
        doc = col_bible().find_one({"language": language})
        if doc and "data" in doc:
            return doc["data"]
        return {}

    @staticmethod
    def get_verses_for_mood(mood: str, language: str = "English") -> List[Dict[str, str]]:
        """Fetch all verses under a given mood."""
        data = BibleRepository.get_mood_data(language)
        return data.get(mood, [])

    @staticmethod
    def add_verse_to_mood(mood: str, reference: str, text: str, language: str = "English") -> None:
        """Add a verse to a mood in the legacy structure."""
        data = BibleRepository.get_mood_data(language)
        if mood not in data:
            data[mood] = []
        data[mood].append({"verse": reference.strip(), "text": text.strip()})
        col_bible().update_one(
            {"language": language},
            {"$set": {"language": language, "data": data}},
            upsert=True
        )

    @staticmethod
    def delete_verse_from_mood(mood: str, index: int, language: str = "English") -> bool:
        """Delete a verse by its index in the mood list."""
        data = BibleRepository.get_mood_data(language)
        if mood in data and 0 <= index < len(data[mood]):
            data[mood].pop(index)
            col_bible().update_one(
                {"language": language},
                {"$set": {"language": language, "data": data}},
                upsert=True
            )
            return True
        return False

    @staticmethod
    def create_mood(mood: str, language: str = "English") -> None:
        """Create a new mood category."""
        data = BibleRepository.get_mood_data(language)
        if mood not in data:
            data[mood] = []
            col_bible().update_one(
                {"language": language},
                {"$set": {"language": language, "data": data}},
                upsert=True
            )

    @staticmethod
    def list_all_moods(language: str = "English") -> List[str]:
        """List all available mood categories."""
        existing = list(BibleRepository.get_mood_data(language).keys())
        return list(dict.fromkeys(BIBLE_MOODS + existing))

