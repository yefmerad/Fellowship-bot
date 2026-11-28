"""
Database migration and data integrity assurance for SIT CSF Fellowship Bot.
Safely migrates existing records, ensures indexes, and seeds initial verified records
without modifying or destroying any existing user, prayer, program, or verse data.
"""

import logging
from app.database import get_db, init_db_indexes
from app.repositories.user_repository import UserRepository
from app.repositories.bible_repository import BibleRepository
from app.repositories.worship_repository import WorshipRepository
from app.services.bible_service import BibleService
from app.services.daily_verse_service import DailyVerseService
from app.utils.timezone import today_date_str

log = logging.getLogger(__name__)


def run_migrations():
    """Execute safe non-destructive database migrations."""
    db = get_db()
    log.info("🚀 Running SIT CSF database migrations…")

    # 1. Initialize MongoDB Indexes
    init_db_indexes(db)

    # 2. Ensure all existing users have user_settings
    users_col = db["users"]
    user_count = 0
    settings_col = db["user_settings"]
    for u in users_col.find({}, {"user_id": 1}):
        uid = str(u.get("user_id"))
        if not settings_col.find_one({"user_id": uid}):
            UserRepository.save_settings(uid, {
                "daily_verse_enabled": True,
                "delivery_time": "07:00",
                "timezone": "Africa/Addis_Ababa",
                "translation": "WEB",
                "language": "English",
            })
            user_count += 1
    if user_count > 0:
        log.info(f"✅ Created default delivery settings for {user_count} existing users.")

    # 3. Ensure legacy Bible moods have foundational verses if empty
    mood_data = BibleRepository.get_mood_data("English")
    if not mood_data:
        log.info("🌱 Seeding foundational mood verses for legacy scripture browsing…")
        seed_moods = {
            "Peace": [
                {"verse": "John 14:27", "text": "Peace I leave with you. My peace I give to you; not as the world gives, I give to you."},
                {"verse": "Philippians 4:7", "text": "And the peace of God, which surpasses all understanding, will guard your hearts and thoughts in Christ Jesus."},
            ],
            "Strength": [
                {"verse": "Philippians 4:13", "text": "I can do all things through Christ, who strengthens me."},
                {"verse": "Isaiah 40:31", "text": "Those who wait for the LORD will renew their strength. They will mount up with wings like eagles."},
            ],
            "Thankful": [
                {"verse": "1 Thessalonians 5:18", "text": "In everything give thanks, for this is the will of God in Christ Jesus toward you."},
                {"verse": "Psalm 103:1", "text": "Praise the LORD, my soul! All that is within me, praise his holy name!"},
            ],
            "Worried": [
                {"verse": "1 Peter 5:7", "text": "Casting all your worries on him, because he cares for you."},
                {"verse": "Matthew 6:34", "text": "Therefore don't be anxious for tomorrow, for tomorrow will be anxious for itself."},
            ],
            "Happy": [
                {"verse": "Nehemiah 8:10", "text": "Don't be grieved; for the joy of the LORD is your strength."},
                {"verse": "Psalm 118:24", "text": "This is the day that the LORD has made. We will rejoice and be glad in it."},
            ],
        }
        for m, vlist in seed_moods.items():
            for v in vlist:
                BibleRepository.add_verse_to_mood(m, v["verse"], v["text"])

    # 4. Ensure today's daily verse is generated and verified
    today = today_date_str()
    DailyVerseService.get_or_create_daily_verse(today)
    log.info(f"✅ Verified Daily Word ready for {today}")

    log.info("🎉 SIT CSF database migrations completed successfully.")


if __name__ == "__main__":
    run_migrations()

