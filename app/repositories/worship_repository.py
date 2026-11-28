"""
Worship songs repository for SIT CSF Fellowship Bot.
Maintains full backward compatibility with worship_col structure:
{ "language": "English", "data": { mood: [ { "title": "...", "link": "...", "text": "..." } ] } }
And supports user favorite song bookmarks.
"""

from typing import Any, Dict, List, Optional
from app.database import col_worship, col_user_favorites
from app.constants import WORSHIP_CATEGORIES
from app.utils.timezone import now_str


class WorshipRepository:
    @staticmethod
    def get_worship_data(language: str = "English") -> Dict[str, List[Dict[str, str]]]:
        """Fetch worship songs map for a given language."""
        doc = col_worship().find_one({"language": language})
        if doc and "data" in doc:
            return doc["data"]
        return {}

    @staticmethod
    def get_songs_for_category(category: str, language: str = "English") -> List[Dict[str, str]]:
        """Fetch all songs in a given mood/category."""
        data = WorshipRepository.get_worship_data(language)
        return data.get(category, [])

    @staticmethod
    def add_song(category: str, title: str, link: str, description: str = "", language: str = "English") -> None:
        """Add song to category."""
        data = WorshipRepository.get_worship_data(language)
        if category not in data:
            data[category] = []
        data[category].append({
            "title": title.strip(),
            "link": link.strip(),
            "text": description.strip(),
        })
        col_worship().update_one(
            {"language": language},
            {"$set": {"language": language, "data": data}},
            upsert=True
        )

    @staticmethod
    def delete_song(category: str, index: int, language: str = "English") -> bool:
        """Delete song by category and index."""
        data = WorshipRepository.get_worship_data(language)
        if category in data and 0 <= index < len(data[category]):
            data[category].pop(index)
            col_worship().update_one(
                {"language": language},
                {"$set": {"language": language, "data": data}},
                upsert=True
            )
            return True
        return False

    @staticmethod
    def list_all_categories(language: str = "English") -> List[str]:
        """List all worship categories."""
        existing = list(WorshipRepository.get_worship_data(language).keys())
        return list(dict.fromkeys(WORSHIP_CATEGORIES + existing))

    @staticmethod
    def search_songs(query: str, language: str = "English") -> List[Dict[str, Any]]:
        """Search songs by title or lyric text."""
        q = query.lower().strip()
        data = WorshipRepository.get_worship_data(language)
        results = []
        for cat, song_list in data.items():
            for song in song_list:
                title = song.get("title", "").lower()
                desc = song.get("text", "").lower()
                if q in title or q in desc:
                    s_copy = song.copy()
                    s_copy["category"] = cat
                    results.append(s_copy)
        return results

    # ── User Favorites ────────────────────────────────────────────

    @staticmethod
    def add_favorite(user_id: str, title: str, link: str, category: str = "") -> None:
        """Save song to user's favorites list."""
        col_user_favorites().update_one(
            {"user_id": str(user_id), "title": title},
            {"$set": {
                "user_id": str(user_id),
                "title": title,
                "link": link,
                "category": category,
                "saved_at": now_str(),
            }},
            upsert=True
        )

    @staticmethod
    def remove_favorite(user_id: str, title: str) -> None:
        """Remove song from user's favorites."""
        col_user_favorites().delete_one({"user_id": str(user_id), "title": title})

    @staticmethod
    def get_user_favorites(user_id: str) -> List[Dict[str, Any]]:
        """Get all favorites saved by user."""
        cursor = col_user_favorites().find({"user_id": str(user_id)}, {"_id": 0}).sort("saved_at", -1)
        return list(cursor)

