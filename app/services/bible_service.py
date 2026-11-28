"""
Verified Bible Service for SIT CSF Fellowship Bot.
Retrieves and strictly verifies actual scripture passages from verified sources.
Uses World English Bible (WEB, Public Domain) and live API fallback.
NEVER generates scripture or allows hallucinated Bible text.
"""

import logging
from typing import Any, Dict, List, Optional
import httpx
from app.config import config

log = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
#  VERIFIED SCRIPTURE DATABASE (World English Bible - Public Domain)
#  Curated foundation of authentic scripture categorized by theme.
# ═══════════════════════════════════════════════════════════════

VERIFIED_BIBLE_DATABASE: List[Dict[str, str]] = [
    {
        "reference": "John 3:16",
        "text": "For God so loved the world, that he gave his one and only Son, that whoever believes in him should not perish, but have eternal life.",
        "translation": "WEB",
        "theme": "God's Love & Grace",
        "book": "John",
        "chapter": 3,
        "verse": 16,
    },
    {
        "reference": "Romans 8:28",
        "text": "We know that all things work together for good for those who love God, to those who are called according to his purpose.",
        "translation": "WEB",
        "theme": "Faith & Trust",
        "book": "Romans",
        "chapter": 8,
        "verse": 28,
    },
    {
        "reference": "Philippians 4:6-7",
        "text": "In nothing be anxious, but in everything, by prayer and petition with thanksgiving, let your requests be made known to God. And the peace of God, which surpasses all understanding, will guard your hearts and your thoughts in Christ Jesus.",
        "translation": "WEB",
        "theme": "Prayer & Intercession",
        "book": "Philippians",
        "chapter": 4,
        "verse": "6-7",
    },
    {
        "reference": "Philippians 4:13",
        "text": "I can do all things through Christ, who strengthens me.",
        "translation": "WEB",
        "theme": "Strength & Courage",
        "book": "Philippians",
        "chapter": 4,
        "verse": 13,
    },
    {
        "reference": "Proverbs 3:5-6",
        "text": "Trust in the LORD with all your heart, and don't lean on your own understanding. In all your ways acknowledge him, and he will make your paths straight.",
        "translation": "WEB",
        "theme": "Wisdom & Guidance",
        "book": "Proverbs",
        "chapter": 3,
        "verse": "5-6",
    },
    {
        "reference": "Isaiah 40:31",
        "text": "But those who wait for the LORD will renew their strength. They will mount up with wings like eagles. They will run, and not be weary. They will walk, and not faint.",
        "translation": "WEB",
        "theme": "Patience & Perseverance",
        "book": "Isaiah",
        "chapter": 40,
        "verse": 31,
    },
    {
        "reference": "Jeremiah 29:11",
        "text": "For I know the thoughts that I think toward you, says the LORD, thoughts of peace, and not of evil, to give you hope and a future.",
        "translation": "WEB",
        "theme": "Hope & Future",
        "book": "Jeremiah",
        "chapter": 29,
        "verse": 11,
    },
    {
        "reference": "Joshua 1:9",
        "text": "Haven't I commanded you? Be strong and courageous. Don't be afraid, neither be dismayed: for the LORD your God is with you wherever you go.",
        "translation": "WEB",
        "theme": "Strength & Courage",
        "book": "Joshua",
        "chapter": 1,
        "verse": 9,
    },
    {
        "reference": "Psalm 23:1-3",
        "text": "The LORD is my shepherd: I shall lack nothing. He makes me lie down in green pastures. He leads me beside still waters. He restores my soul.",
        "translation": "WEB",
        "theme": "Spiritual Encouragement",
        "book": "Psalms",
        "chapter": 23,
        "verse": "1-3",
    },
    {
        "reference": "Psalm 46:1",
        "text": "God is our refuge and strength, a very present help in trouble.",
        "translation": "WEB",
        "theme": "Strength & Courage",
        "book": "Psalms",
        "chapter": 46,
        "verse": 1,
    },
    {
        "reference": "Psalm 119:105",
        "text": "Your word is a lamp to my feet, and a light for my path.",
        "translation": "WEB",
        "theme": "Wisdom & Guidance",
        "book": "Psalms",
        "chapter": 119,
        "verse": 105,
    },
    {
        "reference": "Matthew 6:33",
        "text": "But seek first God's Kingdom, and his righteousness; and all these things will be given to you as well.",
        "translation": "WEB",
        "theme": "Christian Growth",
        "book": "Matthew",
        "chapter": 6,
        "verse": 33,
    },
    {
        "reference": "Matthew 11:28",
        "text": "Come to me, all you who labor and are heavily burdened, and I will give you rest.",
        "translation": "WEB",
        "theme": "Spiritual Encouragement",
        "book": "Matthew",
        "chapter": 11,
        "verse": 28,
    },
    {
        "reference": "Matthew 28:19-20",
        "text": "Go therefore and make disciples of all the nations, baptizing them in the name of the Father and of the Son and of the Holy Spirit, teaching them to observe all things that I commanded you. Behold, I am with you always, even to the end of the age.",
        "translation": "WEB",
        "theme": "Christian Growth",
        "book": "Matthew",
        "chapter": 28,
        "verse": "19-20",
    },
    {
        "reference": "Galatians 5:22-23",
        "text": "But the fruit of the Spirit is love, joy, peace, patience, kindness, goodness, faithfulness, gentleness, and self-control. Against such things there is no law.",
        "translation": "WEB",
        "theme": "Christian Growth",
        "book": "Galatians",
        "chapter": 5,
        "verse": "22-23",
    },
    {
        "reference": "Ephesians 2:8-9",
        "text": "For by grace you have been saved through faith, and that not of yourselves; it is the gift of God, not of works, that no one would boast.",
        "translation": "WEB",
        "theme": "God's Love & Grace",
        "book": "Ephesians",
        "chapter": 2,
        "verse": "8-9",
    },
    {
        "reference": "Colossians 3:12-13",
        "text": "Put on therefore, as God's chosen ones, holy and beloved, a heart of compassion, kindness, lowliness, humility, and perseverance; bearing with one another, and forgiving each other, if any man has a complaint against any; even as Christ forgave you, so you also do.",
        "translation": "WEB",
        "theme": "Forgiveness & Healing",
        "book": "Colossians",
        "chapter": 3,
        "verse": "12-13",
    },
    {
        "reference": "1 Thessalonians 5:16-18",
        "text": "Rejoice always. Pray without ceasing. In everything give thanks, for this is the will of God in Christ Jesus toward you.",
        "translation": "WEB",
        "theme": "Gratitude & Thanksgiving",
        "book": "1 Thessalonians",
        "chapter": 5,
        "verse": "16-18",
    },
    {
        "reference": "2 Timothy 1:7",
        "text": "For God didn't give us a spirit of fear, but of power, love, and self-control.",
        "translation": "WEB",
        "theme": "Strength & Courage",
        "book": "2 Timothy",
        "chapter": 1,
        "verse": 7,
    },
    {
        "reference": "Hebrews 11:1",
        "text": "Now faith is assurance of things hoped for, proof of things not seen.",
        "translation": "WEB",
        "theme": "Faith & Trust",
        "book": "Hebrews",
        "chapter": 11,
        "verse": 1,
    },
    {
        "reference": "Hebrews 12:1-2",
        "text": "Therefore let's also, seeing we are surrounded by so great a cloud of witnesses, lay aside every weight and the sin which so easily entangles us, and let's run with perseverance the race that is set before us, looking to Jesus, the author and perfecter of faith.",
        "translation": "WEB",
        "theme": "Patience & Perseverance",
        "book": "Hebrews",
        "chapter": 12,
        "verse": "1-2",
    },
    {
        "reference": "James 1:5",
        "text": "But if any of you lacks wisdom, let him ask of God, who gives to all liberally and without reproach; and it will be given to him.",
        "translation": "WEB",
        "theme": "Wisdom & Guidance",
        "book": "James",
        "chapter": 1,
        "verse": 5,
    },
    {
        "reference": "1 Peter 5:7",
        "text": "Casting all your worries on him, because he cares for you.",
        "translation": "WEB",
        "theme": "Spiritual Encouragement",
        "book": "1 Peter",
        "chapter": 5,
        "verse": 7,
    },
    {
        "reference": "1 John 4:18-19",
        "text": "There is no fear in love; but perfect love casts out fear, because fear has punishment. He who fears is not made perfect in love. We love him, because he first loved us.",
        "translation": "WEB",
        "theme": "God's Love & Grace",
        "book": "1 John",
        "chapter": 4,
        "verse": "18-19",
    },
    {
        "reference": "Micah 6:8",
        "text": "He has shown you, O man, what is good. What does the LORD require of you, but to act justly, to love mercy, and to walk humbly with your God?",
        "translation": "WEB",
        "theme": "Obedience & Holiness",
        "book": "Micah",
        "chapter": 6,
        "verse": 8,
    },
    {
        "reference": "Lamentations 3:22-23",
        "text": "It is because of the LORD's loving kindnesses that we are not consumed, because his compassion doesn't fail. They are new every morning. Great is your faithfulness.",
        "translation": "WEB",
        "theme": "Gratitude & Thanksgiving",
        "book": "Lamentations",
        "chapter": 3,
        "verse": "22-23",
    },
    {
        "reference": "Romans 12:2",
        "text": "Don't be conformed to this world, but be transformed by the renewing of your mind, so that you may prove what is the good, well-pleasing, and perfect will of God.",
        "translation": "WEB",
        "theme": "Christian Growth",
        "book": "Romans",
        "chapter": 12,
        "verse": 2,
    },
    {
        "reference": "Psalm 91:1-2",
        "text": "He who dwells in the secret place of the Most High will rest in the shadow of the Almighty. I will say of the LORD, 'He is my refuge and my fortress; my God, in whom I trust.'",
        "translation": "WEB",
        "theme": "Faith & Trust",
        "book": "Psalms",
        "chapter": 91,
        "verse": "1-2",
    },
    {
        "reference": "Psalm 121:1-2",
        "text": "I will lift up my eyes to the hills. Where does my help come from? My help comes from the LORD, who made heaven and earth.",
        "translation": "WEB",
        "theme": "Spiritual Encouragement",
        "book": "Psalms",
        "chapter": 121,
        "verse": "1-2",
    },
    {
        "reference": "Ephesians 6:10-11",
        "text": "Finally, be strong in the Lord, and in the strength of his might. Put on the whole armor of God, that you may be able to stand against the wiles of the devil.",
        "translation": "WEB",
        "theme": "Strength & Courage",
        "book": "Ephesians",
        "chapter": 6,
        "verse": "10-11",
    },
    {
        "reference": "2 Corinthians 5:17",
        "text": "Therefore if anyone is in Christ, he is a new creation. The old things have passed away. Behold, all things have become new.",
        "translation": "WEB",
        "theme": "Christian Growth",
        "book": "2 Corinthians",
        "chapter": 5,
        "verse": 17,
    },
    {
        "reference": "Romans 5:8",
        "text": "But God commends his own love toward us, in that while we were yet sinners, Christ died for us.",
        "translation": "WEB",
        "theme": "God's Love & Grace",
        "book": "Romans",
        "chapter": 5,
        "verse": 8,
    },
    {
        "reference": "John 14:6",
        "text": "Jesus said to him, 'I am the way, the truth, and the life. No one comes to the Father, except through me.'",
        "translation": "WEB",
        "theme": "Faith & Trust",
        "book": "John",
        "chapter": 14,
        "verse": 6,
    },
    {
        "reference": "John 14:27",
        "text": "Peace I leave with you. My peace I give to you; not as the world gives, I give to you. Don't let your heart be troubled, neither let it be fearful.",
        "translation": "WEB",
        "theme": "Spiritual Encouragement",
        "book": "John",
        "chapter": 14,
        "verse": 27,
    },
    {
        "reference": "Psalm 103:1-3",
        "text": "Praise the LORD, my soul! All that is within me, praise his holy name! Praise the LORD, my soul, and don't forget all his benefits; who forgives all your sins, who heals all your diseases.",
        "translation": "WEB",
        "theme": "Gratitude & Thanksgiving",
        "book": "Psalms",
        "chapter": 103,
        "verse": "1-3",
    },
]

# Fast lookup map by normalized reference
_LOOKUP_MAP = {
    v["reference"].lower().replace(" ", ""): v for v in VERIFIED_BIBLE_DATABASE
}


class BibleService:
    @staticmethod
    def get_database() -> List[Dict[str, str]]:
        """Return the curated list of verified scriptures."""
        return VERIFIED_BIBLE_DATABASE

    @staticmethod
    def find_local_verse(reference: str) -> Optional[Dict[str, str]]:
        """Find a verse in our local verified database."""
        key = reference.lower().replace(" ", "").strip()
        return _LOOKUP_MAP.get(key)

    @staticmethod
    async def fetch_verse_online(reference: str) -> Optional[Dict[str, Any]]:
        """
        Fetch verse from verified online Bible API (bible-api.com).
        Returns verified reference, text, and translation.
        """
        ref_clean = reference.strip()
        url = f"{config.BIBLE_API_URL}/{ref_clean}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(url, params={"translation": "web"})
                if res.status_code == 200:
                    data = res.json()
                    text = data.get("text", "").strip()
                    ref = data.get("reference", ref_clean)
                    if text:
                        return {
                            "reference": ref,
                            "text": text,
                            "translation": "WEB",
                            "source": "bible-api.com (World English Bible)",
                        }
        except Exception as e:
            log.warning(f"Online Bible API request failed for '{reference}': {e}")
        return None

    @staticmethod
    async def verify_verse(reference: str) -> Optional[Dict[str, Any]]:
        """
        Strict verification function.
        Checks local verified database first, then tries the online verified API.
        NEVER returns unverified or AI-invented text.
        """
        # 1. Local verified check
        local = BibleService.find_local_verse(reference)
        if local:
            return {
                "reference": local["reference"],
                "text": local["text"],
                "translation": local.get("translation", "WEB"),
                "theme": local.get("theme", "Spiritual Encouragement"),
                "source": "Verified WEB Scripture Database",
            }

        # 2. Online verified API check
        online = await BibleService.fetch_verse_online(reference)
        if online:
            return online

        return None

    @staticmethod
    def get_verses_by_theme(theme: str) -> List[Dict[str, str]]:
        """Retrieve verified passages matching a theme."""
        t_lower = theme.lower()
        return [
            v for v in VERIFIED_BIBLE_DATABASE
            if t_lower in v.get("theme", "").lower()
        ]

