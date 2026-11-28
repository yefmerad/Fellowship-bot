"""
Worship Service for SIT CSF Fellowship Bot.
Provides categorized praise & worship browsing, lyrics, search, recommendations,
and personal favorite song bookmarking.
"""

import random
from typing import Any, Dict, List, Optional
from app.repositories.worship_repository import WorshipRepository
from app.constants import WORSHIP_CATEGORIES


class WorshipService:
    @staticmethod
    def get_categories(language: str = "English") -> List[str]:
        """Return all available worship categories."""
        return WorshipRepository.list_all_categories(language)

    @staticmethod
    def get_songs_in_category(category: str, language: str = "English") -> List[Dict[str, str]]:
        """Return songs in the selected category."""
        return WorshipRepository.get_songs_for_category(category, language)

    @staticmethod
    def search_songs(query: str, language: str = "English") -> List[Dict[str, Any]]:
        """Search songs by query."""
        return WorshipRepository.search_songs(query, language)

    @staticmethod
    def get_recommendation(category: Optional[str] = None, language: str = "English") -> Optional[Dict[str, Any]]:
        """Return an uplifting song recommendation."""
        data = WorshipRepository.get_worship_data(language)
        if not data:
            return None

        if category and category in data and data[category]:
            song = random.choice(data[category]).copy()
            song["category"] = category
            return song

        # Pick random across all categories
        all_songs = []
        for cat, slist in data.items():
            for s in slist:
                s_copy = s.copy()
                s_copy["category"] = cat
                all_songs.append(s_copy)

        return random.choice(all_songs) if all_songs else None

    @staticmethod
    def add_song(category: str, title: str, link: str, description: str = "", language: str = "English") -> None:
        """Add new worship song."""
        WorshipRepository.add_song(category, title, link, description, language)

    @staticmethod
    def delete_song(category: str, index: int, language: str = "English") -> bool:
        """Delete song by index."""
        return WorshipRepository.delete_song(category, index, language)

    @staticmethod
    def save_favorite(user_id: str, title: str, link: str, category: str = "") -> None:
        """Bookmark favorite song."""
        WorshipRepository.add_favorite(user_id, title, link, category)

    @staticmethod
    def remove_favorite(user_id: str, title: str) -> None:
        """Remove bookmark."""
        WorshipRepository.remove_favorite(user_id, title)

    @staticmethod
    def get_favorites(user_id: str) -> List[Dict[str, Any]]:
        """Fetch user bookmarks."""
        return WorshipRepository.get_user_favorites(user_id)

