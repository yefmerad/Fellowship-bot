"""
Universal Search Service for SIT CSF Fellowship Bot.
Searches across Bible passages, worship songs, announcements, programs, and reading plans.
"""

from typing import Any, Dict, List
from app.services.bible_service import BibleService
from app.services.worship_service import WorshipService
from app.services.reading_plan_service import ReadingPlanService
from app.repositories.announcement_repository import AnnouncementRepository
from app.repositories.program_repository import ProgramRepository


class SearchService:
    @staticmethod
    def search_all(query: str, language: str = "English") -> Dict[str, List[Any]]:
        """Perform unified search across all fellowship resources."""
        q = query.lower().strip()
        results: Dict[str, List[Any]] = {
            "bible": [],
            "worship": [],
            "announcements": [],
            "reading_plans": [],
            "programs": [],
        }

        # 1. Search Bible Database
        for v in BibleService.get_database():
            ref = v.get("reference", "").lower()
            text = v.get("text", "").lower()
            theme = v.get("theme", "").lower()
            if q in ref or q in text or q in theme:
                results["bible"].append(v)

        # 2. Search Worship Songs
        results["worship"] = WorshipService.search_songs(q, language)

        # 3. Search Active Announcements
        for ann in AnnouncementRepository.list_active_announcements():
            ann_text = ann.get("text", "").lower()
            cat = ann.get("category", "").lower()
            if q in ann_text or q in cat:
                results["announcements"].append(ann)

        # 4. Search Reading Plans
        for plan in ReadingPlanService.list_available_plans():
            p_title = plan.get("title", "").lower()
            p_desc = plan.get("description", "").lower()
            if q in p_title or q in p_desc:
                results["reading_plans"].append(plan)

        # 5. Search Programs & Events
        for p_key, events in ProgramRepository.list_programs().items():
            if q in p_key.lower():
                results["programs"].append({"program_key": p_key, "match": "program"})
            else:
                for ev in events:
                    if q in ev.get("title", "").lower():
                        results["programs"].append({
                            "program_key": p_key,
                            "event_title": ev.get("title"),
                            "match": "event",
                        })

        return results

