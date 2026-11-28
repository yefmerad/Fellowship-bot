"""
Reading Plan Service for SIT CSF Fellowship Bot.
Provides structured, authentic Bible reading plans and tracks personal member progress.
"""

from typing import Any, Dict, List, Optional
from app.repositories.reading_plan_repository import ReadingPlanRepository

# Curated, verified reading plans
READING_PLANS: Dict[str, Dict[str, Any]] = {
    "foundations_7d": {
        "id": "foundations_7d",
        "title": "🌱 7-Day Foundations of Faith",
        "description": "Establish your spiritual walk on the essential truths of God's love, grace, prayer, and salvation.",
        "duration_days": 7,
        "days": [
            {"day": 1, "passage": "John 1:1-14", "focus": "The Word Became Flesh"},
            {"day": 2, "passage": "John 3:1-21", "focus": "Born Again by the Spirit"},
            {"day": 3, "passage": "Romans 5:1-11", "focus": "Peace with God Through Faith"},
            {"day": 4, "passage": "Romans 8:31-39", "focus": "More Than Conquerors in Christ"},
            {"day": 5, "passage": "Ephesians 2:1-10", "focus": "Saved by Grace Through Faith"},
            {"day": 6, "passage": "Philippians 4:4-13", "focus": "Peace, Contentment, and Strength"},
            {"day": 7, "passage": "1 John 1:1-10", "focus": "Walking in the Light of God"},
        ],
    },
    "gospels_14d": {
        "id": "gospels_14d",
        "title": "✝️ 14-Day Walk with Jesus (The Gospels)",
        "description": "Follow Christ's life, miracles, parables, death, and triumphant resurrection.",
        "duration_days": 14,
        "days": [
            {"day": 1, "passage": "Luke 1:26-38", "focus": "The Annunciation of the Savior"},
            {"day": 2, "passage": "Luke 2:1-20", "focus": "The Birth of Jesus Christ"},
            {"day": 3, "passage": "Matthew 3:13-17", "focus": "The Baptism of the Lord"},
            {"day": 4, "passage": "Matthew 4:1-11", "focus": "Overcoming Temptation in the Wilderness"},
            {"day": 5, "passage": "Matthew 5:1-16", "focus": "The Sermon on the Mount: Beatitudes"},
            {"day": 6, "passage": "Matthew 6:5-15", "focus": "The Lord's Model Prayer"},
            {"day": 7, "passage": "Mark 4:35-41", "focus": "Jesus Calms the Tempest"},
            {"day": 8, "passage": "Luke 15:11-32", "focus": "The Parable of the Prodigal Son"},
            {"day": 9, "passage": "John 11:17-44", "focus": "The Resurrection and the Life"},
            {"day": 10, "passage": "John 13:1-17", "focus": "Christ Washes the Disciples' Feet"},
            {"day": 11, "passage": "Matthew 26:36-46", "focus": "Gethsemane: Surrender to God's Will"},
            {"day": 12, "passage": "John 19:16-30", "focus": "The Crucifixion: It Is Finished"},
            {"day": 13, "passage": "Matthew 28:1-10", "focus": "The Glorious Resurrection"},
            {"day": 14, "passage": "Matthew 28:16-20", "focus": "The Great Commission to the Nations"},
        ],
    },
    "prayer_faith_14d": {
        "id": "prayer_faith_14d",
        "title": "🙏 14-Day Deepening in Prayer & Faith",
        "description": "Cultivate an intimate, unshakable prayer life rooted in bold biblical faith.",
        "duration_days": 14,
        "days": [
            {"day": 1, "passage": "Hebrews 11:1-6", "focus": "The Nature of Living Faith"},
            {"day": 2, "passage": "Mark 11:22-26", "focus": "Having Faith in God"},
            {"day": 3, "passage": "James 1:2-8", "focus": "Endurance and Asking in Faith"},
            {"day": 4, "passage": "1 Thessalonians 5:16-24", "focus": "Praying Without Ceasing"},
            {"day": 5, "passage": "Ephesians 6:10-18", "focus": "The Full Armor of God & Prayer"},
            {"day": 6, "passage": "Luke 18:1-8", "focus": "Persistent Prayer: Don't Lose Heart"},
            {"day": 7, "passage": "Psalm 23:1-6", "focus": "The Lord Is My Shepherd"},
            {"day": 8, "passage": "Psalm 91:1-16", "focus": "Abiding Under the Shadow of the Almighty"},
            {"day": 9, "passage": "Daniel 6:10-23", "focus": "Steadfast Devotion in Adversity"},
            {"day": 10, "passage": "1 Kings 18:36-39", "focus": "The Fire of Earnest Prayer"},
            {"day": 11, "passage": "Colossians 4:2-6", "focus": "Devoting Yourself to Prayer & Thanksgiving"},
            {"day": 12, "passage": "Jeremiah 33:1-3", "focus": "Call Unto Me and I Will Answer"},
            {"day": 13, "passage": "2 Chronicles 7:14-16", "focus": "Humility, Repentance, and Healing"},
            {"day": 14, "passage": "Jude 1:20-25", "focus": "Building Up Yourself on Your Most Holy Faith"},
        ],
    },
    "disciplines_30d": {
        "id": "disciplines_30d",
        "title": "🌿 30-Day Spiritual Disciplines for Students",
        "description": "A month of daily scripture, character growth, holiness, and godly wisdom on campus.",
        "duration_days": 30,
        "days": [
            {"day": i, "passage": f"Proverbs {i}", "focus": f"Wisdom for Daily Living — Chapter {i}"}
            for i in range(1, 31)
        ],
    },
}


class ReadingPlanService:
    @staticmethod
    def list_available_plans() -> List[Dict[str, Any]]:
        """Return all available reading plans."""
        return list(READING_PLANS.values())

    @staticmethod
    def get_plan(plan_id: str) -> Optional[Dict[str, Any]]:
        """Get plan by ID."""
        return READING_PLANS.get(plan_id)

    @staticmethod
    def enroll_user(user_id: str, plan_id: str) -> Optional[Dict[str, Any]]:
        """Enroll user in plan."""
        plan = ReadingPlanService.get_plan(plan_id)
        if not plan:
            return None
        return ReadingPlanRepository.enroll_user(user_id, plan_id)

    @staticmethod
    def get_user_progress_overview(user_id: str, plan_id: str) -> Optional[Dict[str, Any]]:
        """Get user progress and next reading day for the plan."""
        plan = ReadingPlanService.get_plan(plan_id)
        if not plan:
            return None

        prog = ReadingPlanRepository.get_user_progress(user_id, plan_id)
        completed = prog.get("completed_days", []) if prog else []
        total_days = plan["duration_days"]

        # Find next uncompleted day
        next_day = 1
        for d in range(1, total_days + 1):
            if d not in completed:
                next_day = d
                break
        else:
            next_day = total_days  # Finished

        percentage = int((len(completed) / total_days) * 100) if total_days else 0

        # Retrieve next day's reading details
        next_reading = None
        for item in plan["days"]:
            if item["day"] == next_day:
                next_reading = item
                break

        return {
            "plan": plan,
            "completed_days": completed,
            "next_day": next_day,
            "percentage": percentage,
            "is_completed": len(completed) >= total_days,
            "next_reading": next_reading,
        }

    @staticmethod
    def complete_day(user_id: str, plan_id: str, day: int) -> Dict[str, Any]:
        """Mark a day completed for user."""
        return ReadingPlanRepository.mark_day_completed(user_id, plan_id, day)

    @staticmethod
    def leave_plan(user_id: str, plan_id: str) -> bool:
        """Leave reading plan."""
        return ReadingPlanRepository.leave_plan(user_id, plan_id)

