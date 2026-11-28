"""
MongoDB database connection and index initialization for SIT CSF Fellowship Bot.
Preserves all legacy collections and schemas while providing safe indexing.
"""

import logging
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from app.config import config

log = logging.getLogger(__name__)

_mongo_client: MongoClient | None = None
_db = None


def get_db():
    """Retrieve or initialize MongoDB database instance with automatic local fallback."""
    global _mongo_client, _db
    if _db is not None:
        return _db

    # Check if placeholder or missing URI for instant local startup
    if not config.MONGO_URI or "<username>" in config.MONGO_URI or "<password>" in config.MONGO_URI:
        try:
            import mongomock
            log.info("ℹ️ Local environment without remote cluster detected. Using in-memory database (mongomock).")
            _mongo_client = mongomock.MongoClient()
            _db = _mongo_client[config.MONGO_DB_NAME]
            init_db_indexes(_db)
            return _db
        except ImportError:
            pass

    try:
        kwargs = {"serverSelectionTimeoutMS": 3000}
        if config.MONGO_ALLOW_INVALID_CERTS:
            kwargs["tlsAllowInvalidCertificates"] = True
            log.warning("⚠️ MONGO_ALLOW_INVALID_CERTS is enabled. Use valid TLS certificates in production.")

        _mongo_client = MongoClient(config.MONGO_URI, **kwargs)
        # Test server availability
        _mongo_client.admin.command("ping")
        _db = _mongo_client[config.MONGO_DB_NAME]
        log.info(f"✅ Connected to MongoDB: {config.MONGO_DB_NAME}")
        init_db_indexes(_db)
        return _db
    except Exception as e:
        log.warning(f"⚠️ MongoDB connection to '{config.MONGO_URI}' timed out or unavailable: {e}")
        try:
            import mongomock
            log.info("📦 Initialized in-memory database (mongomock) for local execution.")
            _mongo_client = mongomock.MongoClient()
            _db = _mongo_client[config.MONGO_DB_NAME]
            init_db_indexes(_db)
            return _db
        except ImportError:
            log.error("❌ mongomock not installed and MongoDB connection failed.")
            raise


def get_collection(name: str):
    """Retrieve a MongoDB collection by name."""
    return get_db()[name]


# ═══════════════════════════════════════════════════════════════
#  COLLECTION ACCESSORS (Preserves all legacy collection names)
# ═══════════════════════════════════════════════════════════════

def col_users():
    return get_collection("users")

def col_programs():
    return get_collection("programs")

def col_prayer():
    return get_collection("prayer_requests")

def col_team_requests():
    return get_collection("team_requests")

def col_contact_requests():
    return get_collection("contact_requests")

def col_comments():
    return get_collection("comments")

def col_announcements():
    return get_collection("announcements")

def col_surprises():
    return get_collection("surprises")

def col_bible():
    return get_collection("bible_verses")

def col_worship():
    return get_collection("worship_songs")

def col_qualified():
    return get_collection("qualified_users")

# New Enhanced Collections
def col_daily_verses():
    return get_collection("daily_verse_selections")

def col_daily_deliveries():
    return get_collection("daily_verse_deliveries")

def col_user_settings():
    return get_collection("user_settings")

def col_reading_plans():
    return get_collection("reading_plans")

def col_reading_progress():
    return get_collection("reading_plans_progress")

def col_prayer_journal():
    return get_collection("prayer_journal")

def col_user_favorites():
    return get_collection("user_favorites")

def col_ai_conversations():
    return get_collection("ai_conversations")

def col_admin_audit_logs():
    return get_collection("admin_audit_logs")

def col_bot_state():
    return get_collection("bot_state")


def init_db_indexes(db):
    """Create essential indexes to guarantee performance and data integrity."""
    try:
        # Users: fast lookups by user_id
        db["users"].create_index([("user_id", ASCENDING)], unique=True, sparse=True)

        # Qualified Users
        db["qualified_users"].create_index([("user_id", ASCENDING)], unique=True)

        # Prayer Requests
        db["prayer_requests"].create_index([("pid", ASCENDING)], unique=True, sparse=True)
        db["prayer_requests"].create_index([("user_id", ASCENDING)])
        db["prayer_requests"].create_index([("category", ASCENDING)])
        db["prayer_requests"].create_index([("status", ASCENDING)])

        # Team Requests
        db["team_requests"].create_index([("rid", ASCENDING)], unique=True, sparse=True)
        db["team_requests"].create_index([("team", ASCENDING)])
        db["team_requests"].create_index([("user_id", ASCENDING)])

        # Contact Requests
        db["contact_requests"].create_index([("cid", ASCENDING)], unique=True, sparse=True)
        db["contact_requests"].create_index([("user_id", ASCENDING)])

        # Daily Verse Deliveries (UNIQUE user_id + date constraint prevents duplicate delivery!)
        db["daily_verse_deliveries"].create_index(
            [("user_id", ASCENDING), ("date", ASCENDING)],
            unique=True
        )
        db["daily_verse_deliveries"].create_index([("status", ASCENDING)])

        # Daily Verse Selections
        db["daily_verse_selections"].create_index([("date", ASCENDING)], unique=True)

        # User Settings
        db["user_settings"].create_index([("user_id", ASCENDING)], unique=True)

        # Reading Plans Progress
        db["reading_plans_progress"].create_index(
            [("user_id", ASCENDING), ("plan_id", ASCENDING)],
            unique=True
        )

        # Prayer Journal
        db["prayer_journal"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

        # User Favorites (Worship)
        db["user_favorites"].create_index([("user_id", ASCENDING)])

        # AI Conversations
        db["ai_conversations"].create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])

        # Admin Audit Logs
        db["admin_audit_logs"].create_index([("timestamp", DESCENDING)])

        # Bot State (Persistent conversation state)
        db["bot_state"].create_index([("user_id", ASCENDING)], unique=True)

        log.info("✅ Database indexes initialized successfully.")
    except Exception as e:
        log.warning(f"⚠️ Index creation warning (non-fatal): {e}")

