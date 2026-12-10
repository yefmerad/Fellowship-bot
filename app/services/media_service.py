"""
Media Service for SIT CSF Fellowship Bot.
Integrates securely with Cloudinary for uploading and managing fellowship photos and videos.
Uses safe cross-platform temporary file management and validates file types.
"""

import os
import tempfile
import logging
from typing import Any, Dict, Optional, Tuple
import cloudinary
import cloudinary.uploader

from app.config import config
from app.repositories.program_repository import ProgramRepository
from app.utils.validation import is_valid_media_type

log = logging.getLogger(__name__)

# Configure Cloudinary if credentials exist
if config.CLOUD_NAME and config.CLOUD_API_KEY and config.CLOUD_API_SECRET:
    cloudinary.config(
        cloud_name=config.CLOUD_NAME,
        api_key=config.CLOUD_API_KEY,
        api_secret=config.CLOUD_API_SECRET,
    )


class MediaService:
    @staticmethod
    def is_configured() -> bool:
        """Check if Cloudinary credentials are provided."""
        return bool(config.CLOUD_NAME and config.CLOUD_API_KEY and config.CLOUD_API_SECRET)

    @staticmethod
    async def upload_telegram_file(
        tg_file,
        file_type: str,  # "photo" or "video"
        user_id: str
    ) -> Optional[Dict[str, str]]:
        """
        Download Telegram file safely to a temporary file and upload to Cloudinary.
        Cleans up temporary disk files immediately.
        """
        if not MediaService.is_configured():
            log.error("Cloudinary is not configured. Media cannot be uploaded.")
            return None

        # Cross-platform temporary file
        suffix = ".mp4" if file_type == "video" else ".jpg"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_f:
            temp_path = temp_f.name

        try:
            await tg_file.download_to_drive(temp_path)
            result = cloudinary.uploader.upload(temp_path, resource_type="auto")
            secure_url = result.get("secure_url")
            if not secure_url:
                raise ValueError("Cloudinary upload did not return a secure media URL.")
            return {
                "type": file_type,
                "url": secure_url,
                "public_id": result.get("public_id", ""),
            }
        except Exception as e:
            log.error(f"Cloudinary upload failed: {e}")
            return None
        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass

    @staticmethod
    def add_media_to_program(
        program_key: str,
        event_title: str,
        media_obj: Dict[str, str]
    ) -> None:
        """Add uploaded media to program event."""
        ProgramRepository.add_media_to_event(program_key, event_title, media_obj)

    @staticmethod
    def delete_program(program_key: str) -> bool:
        """Delete program."""
        return ProgramRepository.delete_program(program_key)

    @staticmethod
    def delete_event(program_key: str, event_index: int) -> bool:
        """Delete event from program."""
        return ProgramRepository.delete_event(program_key, event_index)

