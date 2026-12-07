"""
flask_app.py — SIT CSF Fellowship Telegram Bot Webhook & Application Entry Point.
Serving: SIT CSF (SIT Christian Students Fellowship).

Production Run: gunicorn flask_app:flask_app --workers 1 --threads 4 --timeout 120
Local Run:      python flask_app.py
"""

import os
import asyncio
import threading
import logging
from typing import Optional
from flask import Flask, request as flask_request, jsonify
from telegram import Update, Bot
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from telegram.request import HTTPXRequest

from app.config import config
from app.migrations.migrate_data import run_migrations
from app.services.scheduler_service import SchedulerService
from app.handlers.start import handle_start
from app.handlers.user import handle_user_text
from app.handlers.media import handle_admin_media_upload
from app.handlers.callbacks import handle_callback_query

# Structured Logging
logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
# Telegram API request URLs contain the bot token; HTTPX logs those URLs at INFO.
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("sit_csf_bot")

# Flask Web Server
flask_app = Flask(__name__)
_update_queue: asyncio.Queue[Update] = asyncio.Queue()

_application: Optional[Application] = None
_bot: Optional[Bot] = None
_loop: Optional[asyncio.AbstractEventLoop] = None
_scheduler: Optional[SchedulerService] = None
_initialized: bool = False
_bot_lock = threading.Lock()
_started_pid: Optional[int] = None


def _ensure_bot_started() -> None:
    """Start the background bot worker in the current (HTTP worker) process."""
    global _started_pid
    if config.LOCAL_MODE:
        return
    pid = os.getpid()
    if _started_pid == pid:
        return
    with _bot_lock:
        if _started_pid != pid:
            _started_pid = pid
            t = threading.Thread(target=_bot_thread, name="sit-csf-bot-loop", daemon=True)
            t.start()
            log.info(f"🚀 Background bot worker thread dispatched in worker PID {pid}.")


@flask_app.before_request
def _before_request():
    _ensure_bot_started()


@flask_app.route("/")
def index():
    """Health check endpoint."""
    status = "✅ Bot is active and running." if _initialized else "⏳ Bot initializing…"
    return jsonify({
        "status": "online" if _initialized else "initializing",
        "fellowship": "SIT CSF (SIT Christian Students Fellowship)",
        "message": status,
        "mode": "local" if config.LOCAL_MODE else "webhook",
    }), 200


@flask_app.route("/health")
def health():
    return jsonify({"status": "ok", "ready": _initialized}), 200


@flask_app.route("/webhook", methods=["POST"])
def webhook():
    """Secure Telegram Webhook Endpoint."""
    if _loop is None or _bot is None:
        return "Service Unavailable", 503

    if not _initialized:
        return "ok", 200  # Avoid 503 during startup

    # Webhook Secret Token Validation (Security enhancement)
    if config.WEBHOOK_SECRET_TOKEN:
        received_token = flask_request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if received_token != config.WEBHOOK_SECRET_TOKEN:
            log.warning("⚠️ Webhook request rejected: Invalid secret token.")
            return "Unauthorized", 401

    try:
        data = flask_request.get_json(force=True)
        if not data:
            return "Bad Request", 400

        upd = Update.de_json(data, _bot)
        if upd:
            asyncio.run_coroutine_threadsafe(_update_queue.put(upd), _loop)
        return "ok", 200
    except Exception as e:
        log.error(f"Error handling webhook request: {e}", exc_info=True)
        return "Internal Error", 500


def _build_ptb_application() -> Application:
    """Construct python-telegram-bot Application instance with all handlers."""
    global _application, _bot
    warnings = config.validate()
    for w in warnings:
        log.warning(f"⚠️ Config Warning: {w}")

    req = HTTPXRequest(connect_timeout=25.0, read_timeout=25.0, write_timeout=25.0, pool_timeout=25.0)
    app = ApplicationBuilder().token(config.BOT_TOKEN).request(req).build()
    _application = app
    _bot = app.bot

    # Register handlers
    app.add_handler(CommandHandler("start", handle_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_user_text))
    app.add_handler(MessageHandler(filters.PHOTO | filters.VIDEO, handle_admin_media_upload))
    app.add_handler(CallbackQueryHandler(handle_callback_query))

    log.info("✅ PTB application built with modernized handlers.")
    return app


async def _bot_main():
    """Lifecycle loop for webhook execution inside daemon thread."""
    global _initialized, _loop, _scheduler

    _loop = asyncio.get_running_loop()

    # Run non-destructive database migrations
    try:
        run_migrations()
    except Exception as e:
        log.error(f"Database migration error (continuing): {e}")

    app = _build_ptb_application()
    bot = app.bot

    async with app:
        await app.start()

        # Initialize and launch timezone-aware scheduler
        _scheduler = SchedulerService(bot)
        _scheduler.start()

        # Set Webhook with Telegram if not placeholder
        if config.WEBHOOK_URL and "your-service.onrender.com" not in config.WEBHOOK_URL:
            webhook_kwargs = {
                "url": config.WEBHOOK_URL,
                "allowed_updates": ["message", "callback_query"],
                "drop_pending_updates": True,
            }
            if config.WEBHOOK_SECRET_TOKEN:
                webhook_kwargs["secret_token"] = config.WEBHOOK_SECRET_TOKEN

            try:
                await bot.set_webhook(**webhook_kwargs)
                log.info(f"✅ Webhook configured → {config.WEBHOOK_URL}")
            except Exception as e:
                log.error(f"Failed to set webhook: {e}")

        _initialized = True
        log.info("🎉 SIT CSF Fellowship Bot is fully initialized and operational!")

        # Process incoming updates from the queue
        while True:
            try:
                upd = await asyncio.wait_for(_update_queue.get(), timeout=1.0)
                await app.process_update(upd)
            except asyncio.TimeoutError:
                pass
            except Exception as e:
                log.error(f"Error processing update: {e}", exc_info=True)


def _bot_thread():
    """Daemon thread running the async event loop."""
    asyncio.run(_bot_main())


# ═══════════════════════════════════════════════════════════════
#  APPLICATION ENTRY POINT
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if config.LOCAL_MODE:
        log.info("🔧 Starting SIT CSF Bot in LOCAL polling mode…")

        async def _run_local_polling():
            global _scheduler
            try:
                run_migrations()
            except Exception as e:
                log.warning(f"Migration warning: {e}")

            app = _build_ptb_application()
            await app.initialize()

            # Clean any old webhook so polling doesn't conflict
            try:
                await app.bot.delete_webhook(drop_pending_updates=True)
                log.info("🧹 Removed old webhook for local polling mode.")
            except Exception as e:
                log.warning(f"Could not delete webhook: {e}")

            _scheduler = SchedulerService(app.bot)
            _scheduler.start()

            await app.start()
            if app.updater:
                await app.updater.start_polling(drop_pending_updates=True)
            log.info("🎉 SIT CSF Bot is now ACTIVE and polling for Telegram messages! Press Ctrl+C to stop.")

            try:
                while True:
                    await asyncio.sleep(1)
            except (KeyboardInterrupt, asyncio.CancelledError):
                pass
            finally:
                if _scheduler:
                    _scheduler.stop()
                if app.updater:
                    await app.updater.stop()
                await app.stop()
                await app.shutdown()

        asyncio.run(_run_local_polling())
    else:
        # Webhook server execution
        _ensure_bot_started()
        port = int(os.environ.get("PORT", 5000))
        log.info(f"🌐 Serving Flask webhook server on port {port}…")
        flask_app.run(host="0.0.0.0", port=port)
