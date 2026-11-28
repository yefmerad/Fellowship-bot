"""
Configuration management for SIT CSF Fellowship Bot.
Loads from environment variables with sensible defaults and validation.
"""

import os
import logging
from dataclasses import dataclass, field
from typing import List, Optional

log = logging.getLogger(__name__)

# Try to load .env if python-dotenv is present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from app.constants import (
    DEFAULT_ADMIN_IDS,
    DEFAULT_SUPER_ADMIN_ID,
    DEFAULT_TIMEZONE,
    DEFAULT_BIBLE_TRANSLATION,
)


def _parse_admin_ids(env_val: Optional[str]) -> List[int]:
    if not env_val:
        return DEFAULT_ADMIN_IDS
    ids = []
    for item in env_val.split(","):
        item = item.strip()
        if item.isdigit():
            ids.append(int(item))
    return ids or DEFAULT_ADMIN_IDS


@dataclass
class Config:
    # Telegram Bot
    BOT_TOKEN: str = field(
        default_factory=lambda: os.environ.get("BOT_TOKEN", "").strip()
    )
    WEBHOOK_URL: str = field(
        default_factory=lambda: os.environ.get("WEBHOOK_URL", "").strip()
    )
    WEBHOOK_SECRET_TOKEN: str = field(
        default_factory=lambda: os.environ.get("WEBHOOK_SECRET_TOKEN", "").strip()
    )
    LOCAL_MODE: bool = field(
        default_factory=lambda: os.environ.get("LOCAL", "1").strip() != "0"
    )

    # MongoDB
    MONGO_URI: str = field(
        default_factory=lambda: os.environ.get("MONGO_URI", "mongodb://localhost:27017/fellowship_bot").strip()
    )
    MONGO_DB_NAME: str = field(
        default_factory=lambda: os.environ.get("MONGO_DB_NAME", "fellowship_bot").strip()
    )
    MONGO_ALLOW_INVALID_CERTS: bool = field(
        default_factory=lambda: os.environ.get("MONGO_ALLOW_INVALID_CERTS", "false").lower() == "true"
    )

    # Cloudinary Media
    CLOUD_NAME: str = field(default_factory=lambda: os.environ.get("CLOUD_NAME", "").strip())
    CLOUD_API_KEY: str = field(default_factory=lambda: os.environ.get("CLOUD_API_KEY", "").strip())
    CLOUD_API_SECRET: str = field(default_factory=lambda: os.environ.get("CLOUD_API_SECRET", "").strip())

    # External AI Integration (Flexible: Gemini, OpenAI-compatible, Groq, Ollama)
    AI_PROVIDER: str = field(
        default_factory=lambda: os.environ.get("AI_PROVIDER", "gemini").strip().lower()
    )
    AI_API_KEY: str = field(default_factory=lambda: os.environ.get("AI_API_KEY", "").strip())
    AI_MODEL: str = field(
        default_factory=lambda: os.environ.get("AI_MODEL", "gemini-1.5-flash").strip()
    )
    AI_BASE_URL: str = field(
        default_factory=lambda: os.environ.get("AI_BASE_URL", "").strip()
    )
    AI_DAILY_APPROVAL_REQUIRED: bool = field(
        default_factory=lambda: os.environ.get("AI_DAILY_APPROVAL_REQUIRED", "false").lower() == "true"
    )

    # Bible API Settings
    BIBLE_API_URL: str = field(
        default_factory=lambda: os.environ.get("BIBLE_API_URL", "https://bible-api.com").strip()
    )
    DEFAULT_TRANSLATION: str = field(
        default_factory=lambda: os.environ.get("DEFAULT_TRANSLATION", DEFAULT_BIBLE_TRANSLATION).strip()
    )

    # Timezone & Scheduling Defaults
    DEFAULT_TZ: str = field(
        default_factory=lambda: os.environ.get("DEFAULT_TIMEZONE", DEFAULT_TIMEZONE).strip()
    )
    DEFAULT_DELIVERY_TIME: str = field(
        default_factory=lambda: os.environ.get("DEFAULT_DELIVERY_TIME", "07:00").strip()
    )

    # Administration
    ADMIN_IDS: List[int] = field(
        default_factory=lambda: _parse_admin_ids(os.environ.get("ADMIN_IDS"))
    )
    SUPER_ADMIN_ID: int = field(
        default_factory=lambda: int(os.environ.get("SUPER_ADMIN_ID", str(DEFAULT_SUPER_ADMIN_ID)))
    )

    def validate(self) -> List[str]:
        """Validate critical configuration; return list of warnings/errors."""
        warnings = []
        if not self.BOT_TOKEN:
            warnings.append("BOT_TOKEN is not set. Bot cannot connect to Telegram.")

        if not os.environ.get("MONGO_URI"):
            warnings.append("MONGO_URI not explicitly set; using default local connection.")

        if not self.AI_API_KEY:
            warnings.append(
                "AI_API_KEY is not set. AI assistant will run in rule-based pastoral fallback mode."
            )

        if not self.CLOUD_NAME or not self.CLOUD_API_KEY or not self.CLOUD_API_SECRET:
            warnings.append(
                "Cloudinary credentials missing. Gallery media uploads will be disabled until set."
            )

        return warnings


config = Config()

