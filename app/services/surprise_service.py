"""
Spiritual Surprise and Encouragement Service for SIT CSF Fellowship Bot.
Provides randomized, uplifting scripture promises, quotes, and reflections.
Preserves existing MongoDB surprises while providing a rich curated fallback library.
"""

import random
from typing import Any, Dict, List, Optional
from app.database import col_surprises
from app.utils.timezone import now_str

CURATED_SURPRISES: List[Dict[str, str]] = [
    {
        "text": "The Lord your God in your midst, The Mighty One, will save; He will rejoice over you with gladness, He will quiet you with His love, He will rejoice over you with singing.",
        "reference": "Zephaniah 3:17",
        "reflection": "God is not distant or indifferent toward you. Even right now, His heart overflows with joyful song and tender love over your life."
    },
    {
        "text": "For I know the thoughts that I think toward you, says the Lord, thoughts of peace and not of evil, to give you a future and a hope.",
        "reference": "Jeremiah 29:11",
        "reflection": "Your current circumstances are not your final chapter. God's blueprint for your destiny is infused with unwavering hope and shalom peace."
    },
    {
        "text": "He gives power to the weak, and to those who have no might He increases strength. Even the youths shall faint and be weary... but those who wait on the Lord shall renew their strength.",
        "reference": "Isaiah 40:29-31",
        "reflection": "When your natural strength reaches its limit, God's supernatural grace steps in. Wait upon Him in prayer today; you will soar like an eagle."
    },
    {
        "text": "And we know that all things work together for good to those who love God, to those who are the called according to His purpose.",
        "reference": "Romans 8:28",
        "reflection": "No trial is wasted in the economy of the Kingdom. Every difficulty you face is being redeemed into a testimony of His unfailing faithfulness."
    },
    {
        "text": "The Lord is my shepherd; I shall not want. He makes me to lie down in green pastures; He leads me beside the still waters.",
        "reference": "Psalm 23:1-2",
        "reflection": "Jesus is your good shepherd. He knows where the green pastures are, and He will guide you into peace and rest amidst life's busyness."
    },
    {
        "text": "Trust in the Lord with all your heart, and lean not on your own understanding; in all your ways acknowledge Him, and He shall direct your paths.",
        "reference": "Proverbs 3:5-6",
        "reflection": "You don't have to figure out everything today. Surrender your plans to Him, and trust His gentle guiding hand."
    },
    {
        "text": "Peace I leave with you, My peace I give to you; not as the world gives do I give to you. Let not your heart be troubled, neither let it be afraid.",
        "reference": "John 14:27",
        "reflection": "The peace of Christ is not the absence of trouble, but the presence of the Savior in the midst of the storm."
    },
    {
        "text": "Fear not, for I am with you; be not dismayed, for I am your God. I will strengthen you, yes, I will help you, I will uphold you with My righteous right hand.",
        "reference": "Isaiah 41:10",
        "reflection": "Whatever battle lies ahead, you do not face it alone. The right hand of the Creator of the universe is holding you fast."
    },
    {
        "text": "Come to Me, all you who labor and are heavy laden, and I will give you rest. Take My yoke upon you and learn from Me, for I am gentle and lowly in heart.",
        "reference": "Matthew 11:28-29",
        "reflection": "Lay down the heavy burdens you were never meant to carry. Jesus welcomes you with open arms into His gentle rest."
    },
    {
        "text": "The steadfast love of the Lord never ceases; His mercies never come to an end; they are new every morning; great is Your faithfulness.",
        "reference": "Lamentations 3:22-23",
        "reflection": "Yesterday's failures do not disqualify you from today's grace. God has loaded this brand new morning with fresh mercies for you."
    }
]


class SurpriseService:
    @staticmethod
    def get_random_surprise() -> Dict[str, str]:
        """Fetch a random surprise from MongoDB or curated collection."""
        db_items: List[Dict[str, Any]] = list(col_surprises().find({}, {"_id": 0}))
        all_pool: List[Dict[str, str]] = []

        for item in db_items:
            # Legacy or admin added structure
            t = item.get("text") or item.get("quote") or ""
            r = item.get("reference") or item.get("author") or "Scripture Promise"
            ref = item.get("reflection") or "Meditate on this truth throughout your day."
            if t:
                all_pool.append({"text": t, "reference": r, "reflection": ref})

        if not all_pool:
            all_pool = CURATED_SURPRISES

        return random.choice(all_pool)

    @staticmethod
    def format_surprise_card(s: Dict[str, str]) -> str:
        """Format an elegant card for the surprise encouragement."""
        return (
            "✨ *Spiritual Surprise for You!* 🕊️\n\n"
            f"📖 *\"{s.get('text', '')}\"*\n"
            f"— _{s.get('reference', 'Scripture')}_\n\n"
            f"💡 *Heart Reflection:*\n_{s.get('reflection', '')}_\n\n"
            "May the Holy Spirit illuminate this truth in your heart today! 🙏"
        )

    @staticmethod
    def list_surprises() -> List[Dict[str, Any]]:
        """List all surprises stored in MongoDB."""
        return list(col_surprises().find({}, {"_id": 0}))

    @staticmethod
    def add_surprise(text: str, reference: str = "", reflection: str = "") -> str:
        """Add a new surprise to MongoDB."""
        doc = {
            "text": text.strip(),
            "reference": reference.strip() or "SIT CSF Fellowship",
            "reflection": reflection.strip() or "Praise God for His goodness and grace.",
            "created_at": now_str(),
        }
        res = col_surprises().insert_one(doc)
        return str(res.inserted_id)

    @staticmethod
    def delete_surprise(text_match: str) -> bool:
        """Delete a surprise by matching text."""
        res = col_surprises().delete_one({"text": text_match})
        return res.deleted_count > 0
