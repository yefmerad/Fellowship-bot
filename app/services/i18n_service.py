"""
Internationalization (i18n) and localization service for SIT CSF Fellowship Bot.
Provides multi-language text strings for English, Amharic (አማርኛ), and Afaan Oromoo.
"""

from typing import Dict

MESSAGES: Dict[str, Dict[str, str]] = {
    "English": {
        "menu_bible": "📖 Bible Verse",
        "menu_ai_chat": "🤖 AI Assistant",
        "menu_spiritual": "🌿 My Spiritual Growth",
        "menu_worship": "🎵 Worship Sanctuary",
        "menu_prayer": "🙏 Prayer Center",
        "menu_teams": "👥 Fellowship Teams",
        "menu_announcements": "📢 Announcements",
        "menu_programs": "📸 View Programs",
        "menu_contact": "📞 Contact Leaders",
        "menu_support": "💝 Support Fellowship",
        "menu_profile": "⚙️ My Profile",
        "menu_admin": "🛠️ Admin Dashboard",
        "btn_back": "🔙 Back",
        "btn_main_menu": "🏠 Main Menu",
        "btn_cancel": "❌ Cancel",
        "btn_done": "✅ Done",
    },
    "Amharic": {
        "menu_bible": "📖 የዕለቱ የመጽሐፍ ቅዱስ ቃል",
        "menu_ai_chat": "🤖 የሕብረት AI ረዳት",
        "menu_spiritual": "🌿 መንፈሳዊ እድገት",
        "menu_worship": "🎵 የአምልኮ እና ምስጋና መዝሙራት",
        "menu_prayer": "🙏 የጸሎት ጥያቄ",
        "menu_teams": "👥 የሕብረት ቡድኖች",
        "menu_announcements": "📢 ማስታወቂያዎች",
        "menu_programs": "📸 የሕብረት መርሐ-ግብራት",
        "menu_contact": "📞 መሪዎችን ያግኙ",
        "menu_support": "💝 ሕብረቱን ይደግፉ",
        "menu_profile": "⚙️ የግል መገለጫ",
        "menu_admin": "🛠️ የአስተዳዳሪ ክፍል",
        "btn_back": "🔙 ተመለስ",
        "btn_main_menu": "🏠 ዋና ገጽ",
        "btn_cancel": "❌ ሰርዝ",
        "btn_done": "✅ ተጠናቀቀ",
    },
    "Afaan Oromoo": {
        "menu_bible": "📖 Sagalee Guyyaa",
        "menu_ai_chat": "🤖 Gargaaraa AI",
        "menu_spiritual": "🌿 Guddina Hafuuraa",
        "menu_worship": "🎵 Faarfannaa fi Waaqeffannaa",
        "menu_prayer": "🙏 Kadhata",
        "menu_teams": "👥 Gareewwan Waldaa",
        "menu_announcements": "📢 Beeksisa",
        "menu_programs": "📸 Sagantaalee Waldaa",
        "menu_contact": "📞 Hoggantoota Qunnamaa",
        "menu_support": "💝 Waldaa Deggeraa",
        "menu_profile": "⚙️ Piroofaayilii Kiyya",
        "menu_admin": "🛠️ Boordii Bulchiinsaa",
        "btn_back": "🔙 Duubatti",
        "btn_main_menu": "🏠 Fuula Duraa",
        "btn_cancel": "❌ Dhiisi",
        "btn_done": "✅ Xumurameera",
    },
}


class I18nService:
    @staticmethod
    def get_text(key: str, language: str = "English", default: str = "") -> str:
        """Fetch localized string with fallback to English."""
        lang_dict = MESSAGES.get(language, MESSAGES["English"])
        return lang_dict.get(key, MESSAGES["English"].get(key, default or key))

