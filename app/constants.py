"""
Constants for SIT CSF (SIT Christian Students Fellowship).
"""

FELLOWSHIP_NAME = "SIT CSF"
FELLOWSHIP_FULL_NAME = "SIT Christian Students Fellowship"
BOT_TITLE = "SIT CSF Fellowship Assistant"

# Comprehensive Fellowship Profile & Knowledge Base
FELLOWSHIP_INFO = {
    "name": "SIT CSF",
    "full_name": "SIT Christian Students Fellowship",
    "motto": "Knowing Christ and Making Him Known",
    "identity": (
        "SIT CSF (SIT Christian Students Fellowship) is a vibrant, Christ-centered, "
        "interdenominational Christian student fellowship operating across the university campus. "
        "Our heartbeat is to build a loving spiritual home away from home where students encounter Jesus, "
        "grow deep in biblical discipleship, support one another in Christian brotherly/sisterly love, "
        "and proclaim the life-transforming Gospel across campus."
    ),
    "core_pillars": [
        "📖 Sound Biblical Teaching & Daily Discipleship",
        "🙏 Fervent Intercessory Prayer & Fasting",
        "🎵 Reverent, Spirit-Filled Praise & Worship",
        "📢 Passionate Campus Evangelism & Outreach",
        "👥 Authentic Christian Community & Mentorship",
        "🤝 Loving Service & Mutual Academic/Spiritual Support",
    ],
    "gatherings": [
        {"name": "Weekly Fellowship Gathering", "desc": "Corporate campus gathering with heartfelt worship, inspired preaching, and testimonies."},
        {"name": "Morning Devotionals (Daily Word)", "desc": "Automated, verified daily scripture delivered to each member every morning."},
        {"name": "Intercessory Prayer Vigils", "desc": "Standing in the gap for students, campus revival, national peace, and individual prayer petitions."},
        {"name": "Bible Study & Discipleship Circles", "desc": "Small group inductive study walking systematically through books of the Bible."},
        {"name": "Campus Evangelism Outreaches", "desc": "Dorm-to-dorm sharing of God's love and distributing Christian tracts."},
        {"name": "Annual Conferences & Retreats", "desc": "Transformative weekend conferences and spiritual growth retreats."},
    ],
    "support_giving": {
        "bank_name": "Commercial Bank of Ethiopia (CBE)",
        "account_name": "SIT CSF (SIT CHRISTIAN STUDENTS FELLOWSHIP)",
        "account_number": "1000743977517",
        "telebirr_phone": "0929222199",
        "telebirr_name": "SIT CSF",
    }
}

# Default Timezone & Daily Verse Settings
DEFAULT_TIMEZONE = "Africa/Addis_Ababa"
DEFAULT_DAILY_VERSE_HOUR = 7
DEFAULT_DAILY_VERSE_MINUTE = 0
DEFAULT_DELIVERY_TIME = "07:00"
DEFAULT_BIBLE_TRANSLATION = "WEB"  # World English Bible (public domain)

# Default Administrator IDs (Override via ADMIN_IDS env var in production)
DEFAULT_ADMIN_IDS = [
    1000000001, 1000000002, 1000000003, 1000000004, 1000000005,
]

# Primary Super Admin (Override via SUPER_ADMIN_ID env var in production)
DEFAULT_SUPER_ADMIN_ID = 1000000001

# Default Team Leaders
DEFAULT_TEAM_LEADERS = {
    "Worship":    1000000002,
    "Evangelism": 1000000003,
    "Prayer":     1000000004,
    "Ushering":   1000000005,
    "Media":      1000000001,
}

# Role Definitions for Role-Based Access Control
class UserRole:
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    PRAYER_LEADER = "prayer_leader"
    TEAM_LEADER = "team_leader"
    MEDIA_MANAGER = "media_manager"
    MEMBER = "member"

# Fellowship Teams and Descriptions
FELLOWSHIP_TEAMS = {
    "Worship": {
        "title": "🎵 Worship Team",
        "leader_id": 1000000002,
        "description": "Leads the congregation in praise, worship, and spiritual intimacy with God through music and songs.",
        "responsibilities": [
            "Weekly worship rehearsal and spiritual preparation",
            "Leading praise & worship during fellowship gatherings",
            "Arranging musical instruments and vocal harmony",
            "Cultivating an atmosphere of reverent worship",
        ],
    },
    "Evangelism": {
        "title": "🔥 Evangelism & Outreach Team",
        "leader_id": 1000000003,
        "description": "Shares the Gospel of Jesus Christ across the campus, organizes outreaches, and nurtures seekers.",
        "responsibilities": [
            "Organizing campus evangelism walks and outreach events",
            "Sharing biblical truth with love and clarity",
            "Following up with new converts and visitors",
            "Distributing Christian literature and discipleship material",
        ],
    },
    "Prayer": {
        "title": "🙏 Prayer & Intercession Team",
        "leader_id": 1000000004,
        "description": "Stands in the gap in constant prayer for fellowship members, campus revival, leaders, and global needs.",
        "responsibilities": [
            "Interceding daily for submitted prayer requests",
            "Organizing morning and overnight prayer gatherings",
            "Praying over fellowship events and leadership decisions",
            "Providing pastoral prayer support to members in need",
        ],
    },
    "Ushering": {
        "title": "🤝 Ushering & Hospitality Team",
        "leader_id": 1000000005,
        "description": "Welcomes members and guests warmly, coordinates seating, and maintains an orderly gathering.",
        "responsibilities": [
            "Welcoming attendees with warmth and Christian love",
            "Assisting with seating and offering collection",
            "Maintaining order and reverence during services",
            "Helping new members feel at home in SIT CSF",
        ],
    },
    "Media": {
        "title": "📸 Media & Technical Team",
        "leader_id": 1000000001,
        "description": "Manages sound, visuals, photography, video recordings, and digital communication for the fellowship.",
        "responsibilities": [
            "Capturing fellowship moments through photos and videos",
            "Managing audio systems, microphones, and projection",
            "Designing announcements, social media, and digital content",
            "Supporting online streaming and media archives",
        ],
    },
}

# Prayer Request Categories
PRAYER_CATEGORIES = [
    "Personal",
    "Family",
    "Health",
    "Education & Exams",
    "Spiritual Growth",
    "Thanksgiving",
    "Fellowship",
    "Other",
]

# Worship Categories
WORSHIP_CATEGORIES = [
    "Thanksgiving",
    "Prayer",
    "Praise",
    "Worship",
    "Hope",
    "Surrender",
    "Faith",
    "Peace",
    "Strength",
]

# Bible Moods (for mood-based scripture browsing)
BIBLE_MOODS = [
    "Happy",
    "Sad",
    "Angry",
    "Worried",
    "Thankful",
    "Lonely",
    "Strength",
    "Peace",
    "Guidance",
    "Forgiveness",
]

# Daily Verse Themes
DAILY_VERSE_THEMES = [
    "Spiritual Encouragement",
    "Christian Growth",
    "Faith & Trust",
    "God's Love & Grace",
    "Patience & Perseverance",
    "Forgiveness & Healing",
    "Prayer & Intercession",
    "Hope & Future",
    "Strength & Courage",
    "Gratitude & Thanksgiving",
    "Wisdom & Guidance",
    "Obedience & Holiness",
]

# Supported Languages
SUPPORTED_LANGUAGES = {
    "English": "English",
    "Amharic": "አማርኛ",
    "Afaan Oromoo": "Afaan Oromoo",
}

# Pagination
DEFAULT_PAGE_SIZE = 8
GALLERY_PAGE_SIZE = 3

# Support & Giving Info
GIVING_INFO = {
    "bank_name": "Commercial Bank of Ethiopia",
    "account_name": "SIT CSF (SIT CHRISTIAN STUDENTS FELLOWSHIP)",
    "account_number": "1000743977517",
    "telebirr_phone": "0929222199",
    "telebirr_name": "SIT CSF",
}
