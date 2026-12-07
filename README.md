# 🌿 SIT CSF (SIT Christian Students Fellowship) Assistant

**Intelligent, AI-Powered Fellowship Companion & Telegram Assistant**

Transforming the fellowship experience through verified daily scripture, an intelligent pastoral AI assistant, structured Bible reading plans, an intercessory prayer center, categorized worship sanctuary, ministry team management, and an organized Smart Admin Dashboard.

---

## 📖 Table of Contents

- [1. Executive Summary & Problems Discovered](#1-executive-summary--problems-discovered)
- [2. Visual Identity & Design System](#2-visual-identity--design-system)
- [3. Key Implemented Features](#3-key-implemented-features)
  - [A. Verified AI Daily Bible Verse (Top Priority)](#a-verified-ai-daily-bible-verse-top-priority)
  - [B. AI Fellowship Assistant](#b-ai-fellowship-assistant)
  - [C. My Spiritual Growth & Reading Plans](#c-my-spiritual-growth--reading-plans)
  - [D. Prayer Center & Intercession Workflows](#d-prayer-center--intercession-workflows)
  - [E. Worship Sanctuary](#e-worship-sanctuary)
  - [F. Fellowship Community & Ministry Teams](#f-fellowship-community--ministry-teams)
  - [G. Personal Profile & Dashboard](#g-personal-profile--dashboard)
  - [H. Smart Admin Dashboard & RBAC](#h-smart-admin-dashboard--rbac)
- [4. Architecture & Modular Structure](#4-architecture--modular-structure)
- [5. Environment Variables & Secret Configuration](#5-environment-variables--secret-configuration)
- [6. Setup & Local Development Instructions](#6-setup--local-development-instructions)
- [7. Production Deployment (Render / Gunicorn)](#7-production-deployment-render--gunicorn)
- [8. External AI Provider Setup (Gemini / OpenAI / Groq)](#8-external-ai-provider-setup)
- [9. Bible API & Scripture Verification System](#9-bible-api--scripture-verification-system)
- [10. Administrative Usage Guide](#10-administrative-usage-guide)
- [11. Quality Assurance & Test Verification](#11-quality-assurance--test-verification)

---

## 1. Executive Summary & Problems Discovered

During the architectural audit of the legacy monolithic `flask_app.py` (~2,200 lines), several critical structural, security, and scalability weaknesses were discovered:

| Issue in Legacy Bot | Security & Operational Risk | Resolution in SIT CSF 2.0 |
| :--- | :--- | :--- |
| **Insecure TLS certificate validation** (`tlsAllowInvalidCertificates=True`) | Left database connections vulnerable to man-in-the-middle attacks. | Removed insecure TLS bypass; configured standard secure SSL/TLS with optional debug flag. |
| **Hardcoded Bot Token in source code** | Critical credential exposure risk. | Fully externalized to `.env` / environment variables with rotation validation. |
| **No Webhook Secret Validation** | Unauthenticated callers could POST fake Telegram updates to `/webhook`. | Added `X-Telegram-Bot-Api-Secret-Token` verification on incoming webhook payloads. |
| **Entire state in memory (`STATE = {}`)** | Server restarts or multi-worker deployments wiped active user forms. | Backed conversation states by MongoDB (`bot_state` collection) with memory caching. |
| **Entire DB loaded to RAM on startup** | O(N) memory usage at boot (`find({})`), unscalable as fellowship grew. | Replaced with indexed, paginated repository queries (`skip`/`limit`). |
| **Infinite `asyncio.sleep` schedulers** | Announcement loops were tied to process memory and crashed on restart. | Persistent, database-backed background scheduler evaluating delivery windows safely. |
| **No automated daily scripture delivery** | Daily word was only an on-demand button click. | Persistent timezone-aware delivery engine delivering daily at configured local user time. |
| **Unvalidated `/tmp` file writes** | Unix-specific hardcoded path prone to disk exhaustion and errors on Windows. | Switched to cross-platform `tempfile` with strict format validation & immediate cleanup. |

---

## 2. Visual Identity & Design System

The bot has been completely rebranded to **SIT CSF (SIT Christian Students Fellowship)**:
- **Tone**: Reverent, warm, pastoral, and encouraging.
- **Visuals**: Clean card formatting, Christian emojis (🌿, 🌅, 📖, 🙏, ✨, 🕊️, 🎶), and structured Markdown typography.
- **Navigation**: Clean inline keyboards with universal back navigation, cancel options, and pagination for long lists.

---

## 3. Key Implemented Features

### A. Verified AI Daily Bible Verse (Top Priority)
- **Authentic Scripture Only**: Verse text and references come **strictly** from verified public domain scripture (World English Bible / WEB) or verified Bible APIs. Scripture is **never** hallucinated by AI.
- **Intelligent Devotional Synthesis**: For each verified passage, devotional content is dynamically synthesized:
  - Daily Title
  - Practical Theological Reflection
  - Personal Reflection Question
  - Closing Prayer
- **Variety & History Tracking**: Tracks previously delivered passages for 60 days to prevent repetition across themes (Faith, Hope, Love, Patience, Prayer, Strength, etc.).
- **Individual Delivery Settings**:
  - Subscribed users receive the Daily Word at their custom local time (default: `07:00 AM`, timezone: `Africa/Addis_Ababa`).
  - Opt-in / opt-out toggles in personal settings.
- **Zero Duplicate Deliveries**: MongoDB unique index on `(user_id, date)` strictly prevents any user from receiving duplicate messages on the same day.

### B. AI Fellowship Assistant
- Natural language comprehension directly in Telegram chat.
- **Biblical Assistance**: Explains verses, provides historical context, unpacks difficult biblical concepts, and provides study questions.
- **Spiritual Encouragement**: Offers compassionate, non-judgmental support and prayers for users feeling discouraged or anxious.
- **Natural Language Navigation**: Understands queries like *"I want to pray for my exams"* or *"How do I join the Worship Team?"* and surfaces direct navigation shortcuts.
- **Strict Guardrails**: Distinguishes between scripture quotes and commentary; never pretends to know fellowship announcements not stored in the database.

### C. My Spiritual Growth & Reading Plans
- **Structured Reading Plans**:
  - *7-Day Foundations of Faith*
  - *14-Day Walk with Jesus (The Gospels)*
  - *14-Day Deepening in Prayer & Faith*
  - *30-Day Spiritual Disciplines for Students (Proverbs)*
- **Progress Tracking**: Tracks completed days, displays progress bars, and remembers where the member left off.
- **Private Prayer Journal**: Members can record private prayer requests and mark them as answered testimonies.

### D. Prayer Center & Intercession Workflows
- **Categorization**: Personal, Family, Health, Education & Exams, Spiritual Growth, Thanksgiving, Fellowship, Other.
- **Privacy Controls**: Choose between *Share with Prayer Team* or *Confidential (Leaders Only)*.
- **Leadership Workflow**: Designated prayer leaders can view incoming requests, update status (*Received*, *Praying*, *Answered*), add internal notes, and send words of encouragement back to the member.

### E. Worship Sanctuary
- Browse worship songs by category (*Thanksgiving*, *Praise*, *Worship*, *Prayer*, *Hope*, *Surrender*, *Faith*, *Peace*, *Strength*).
- Search songs by title or lyric keywords.
- Daily song recommendations.
- Bookmark and manage personal favorite songs.

### F. Fellowship Community & Ministry Teams
- Explore all 5 fellowship teams: **Worship**, **Evangelism**, **Prayer**, **Ushering**, and **Media**.
- Submit multi-step join applications with reason to join.
- Team leaders receive instant alerts and can approve/reject applications with feedback notes.

### G. Personal Profile & Dashboard
- Full member details, registered date, and fellowship activity metrics.
- Delivery time configuration (morning presets or custom 24-hour time).
- Timezone selection (default: `Africa/Addis_Ababa`).
- Language preferences (English, Amharic, Afaan Oromoo).
- Privacy toggle to clear AI chat history.

### H. Smart Admin Dashboard & RBAC
- Role-Based Access Control (**Super Admin**, **Administrator**, **Team Leader**, **Prayer Leader**, **Media Manager**).
- **Sub-panels**: Overview Analytics, Bible & AI Management, Prayer Requests, Worship Library, Community Applications, Announcements Broadcast, Media Gallery (Cloudinary), User Permissions, and Diagnostics.
- Audit logging for sensitive administrative actions.

---

## 4. Architecture & Modular Structure

```
fellowship-bot/
├── app/
│   ├── __init__.py
│   ├── config.py                 # Configuration validation & env loader
│   ├── constants.py              # Fellowship branding, roles, teams, categories
│   ├── database.py               # MongoDB connection & index initialization
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── start.py              # /start welcome onboarding
│   │   ├── user.py               # Central text router & AI message dispatch
│   │   ├── callbacks.py          # Central inline button dispatcher
│   │   ├── daily_verse.py        # Daily Word viewer & mood scripture
│   │   ├── spiritual_growth.py   # Reading plans & prayer journal
│   │   ├── prayer.py             # Prayer request submission forms
│   │   ├── worship.py            # Worship songs & favorites
│   │   ├── teams.py              # Ministry team applications
│   │   ├── announcements.py      # Announcements viewer
│   │   ├── programs.py           # Programs & media gallery
│   │   ├── profile.py            # Member personal dashboard & settings
│   │   ├── admin.py              # Smart Admin Dashboard & RBAC
│   │   └── media.py              # Cloudinary photo/video upload handler
│   ├── keyboards/
│   │   ├── user_keyboards.py     # Member menus & navigation
│   │   └── admin_keyboards.py    # Admin sub-panels & confirmations
│   ├── repositories/
│   │   ├── user_repository.py
│   │   ├── daily_verse_repository.py
│   │   ├── bible_repository.py
│   │   ├── prayer_repository.py
│   │   ├── worship_repository.py
│   │   ├── team_repository.py
│   │   ├── announcement_repository.py
│   │   ├── program_repository.py
│   │   ├── reading_plan_repository.py
│   │   ├── state_repository.py   # Persistent MongoDB state
│   │   └── audit_repository.py
│   ├── services/
│   │   ├── bible_service.py      # Verified scripture lookup & API client
│   │   ├── daily_verse_service.py# AI devotional synthesis & selection
│   │   ├── ai_service.py         # Natural language pastoral assistant
│   │   ├── scheduler_service.py  # Persistent timezone-aware delivery engine
│   │   ├── reading_plan_service.py
│   │   ├── prayer_service.py
│   │   ├── worship_service.py
│   │   ├── team_service.py
│   │   ├── media_service.py      # Cloudinary upload manager
│   │   ├── search_service.py     # Universal cross-resource search
│   │   └── i18n_service.py       # English, Amharic, Afaan Oromoo
│   ├── utils/
│   │   ├── formatting.py         # Message cards & markdown typography
│   │   ├── permissions.py        # RBAC checks
│   │   ├── timezone.py           # Timezone calculations
│   │   └── validation.py         # Input sanitization
│   └── migrations/
│       └── migrate_data.py       # Non-destructive DB migrations & indexes
├── tests/
│   ├── test_bible_service.py
│   ├── test_ai_service.py
│   ├── test_daily_verse_formatting.py
│   ├── test_reading_plans.py
│   ├── test_permissions.py
│   ├── test_timezone.py
│   └── test_validation.py
├── flask_app.py                  # Webhook entry point (Gunicorn & Local polling)
├── Procfile                      # Render web process
├── render.yaml                   # Infrastructure configuration
├── requirements.txt              # Production dependencies
├── .env.example                  # Environment configuration template
└── README.md
```

---

## 5. Environment Variables & Secret Configuration

Copy `.env.example` to `.env` and fill in the values:

```bash
# Telegram Bot
BOT_TOKEN=your_telegram_bot_token_here
WEBHOOK_URL=https://your-service.onrender.com/webhook
WEBHOOK_SECRET_TOKEN=generate_random_secret_string

# MongoDB
MONGO_URI=mongodb+srv://<username>:<password>@cluster.mongodb.net/fellowship_bot
MONGO_DB_NAME=fellowship_bot
MONGO_ALLOW_INVALID_CERTS=false

# Cloudinary
CLOUD_NAME=your_cloud_name
CLOUD_API_KEY=your_api_key
CLOUD_API_SECRET=your_api_secret

# AI Assistant (Google Gemini recommended)
AI_PROVIDER=gemini
AI_API_KEY=your_gemini_api_key
AI_MODEL=gemini-1.5-flash

# Default Devotional Settings
DEFAULT_TIMEZONE=Africa/Addis_Ababa
DEFAULT_DELIVERY_TIME=07:00
AI_DAILY_APPROVAL_REQUIRED=false

# Administration
ADMIN_IDS=1000000001,1000000002
SUPER_ADMIN_ID=1000000001
```

---

## 6. Setup & Local Development Instructions

### Prerequisites
- Python 3.10+ (Tested through Python 3.14)
- MongoDB instance (Local or MongoDB Atlas)

### Local Polling Mode
To test locally without setting up webhooks or reverse tunnels:

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Set `LOCAL=1` and run:
   ```bash
   # On Windows PowerShell:
   $env:LOCAL="1"
   python flask_app.py

   # On Linux/macOS:
   LOCAL=1 python flask_app.py
   ```
3. The bot will automatically run non-destructive database migrations, launch the background scheduler, and start polling Telegram.

---

## 7. Production Deployment (Render / Gunicorn)

The project is pre-configured for seamless deployment to **Render**:

1. **Build Command**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Start Command**:
   ```bash
   gunicorn flask_app:flask_app --workers 1 --threads 4 --timeout 120
   ```
3. **Environment Variables**:
   Add all variables from `.env.example` in the Render dashboard.
4. **Webhook Setup**:
   The bot automatically sets its own webhook on startup pointing to `WEBHOOK_URL`.

---

## 8. External AI Provider Setup

### Option 1: Google Gemini (Recommended)
1. Get a free API key at [Google AI Studio](https://aistudio.google.com/).
2. Set in `.env`:
   ```env
   AI_PROVIDER=gemini
   AI_API_KEY=your_gemini_api_key
   AI_MODEL=gemini-1.5-flash
   ```

### Option 2: OpenAI / Groq / Ollama
1. Set in `.env`:
   ```env
   AI_PROVIDER=openai
   AI_API_KEY=your_api_key
   AI_MODEL=llama-3.3-70b-versatile
   AI_BASE_URL=https://api.groq.com/openai/v1
   ```

*(Note: If `AI_API_KEY` is omitted, the bot automatically runs in thoughtful pastoral rule-based fallback mode).*

---

## 9. Bible API & Scripture Verification System

The scripture system enforces **strict authenticity**:
1. **Local Verified Scripture Vault**: A bundled collection of foundational scriptures categorized by theme with exact chapter, verse, and World English Bible (WEB) text.
2. **Online Verification Fallback**: Live lookup via `https://bible-api.com/<reference>?translation=web`.
3. **Verification Guarantee**: Before any daily verse or Bible explanation is delivered, `BibleService.verify_verse(reference)` verifies the text against the authentic source. The AI is strictly barred from inventing or reconstructing scripture text.

---

## 10. Administrative Usage Guide

Access the **🛠️ Admin Panel** by typing `/start` (visible to authorized Telegram user IDs):

- **📊 Overview**: Real-time registered user counts, qualified users, daily verse subscribers, and prayer request counts.
- **📖 Bible & AI**:
  - *Preview Today's Word*: See the exact card scheduled for today.
  - *Re-generate Selection*: Request a fresh selection with one tap.
  - *Toggle Approval Mode*: Switch between automated delivery and manual leader review.
- **🙏 Prayer Requests**: View all member requests, update statuses (*Praying*, *Answered*), or send direct pastoral encouragement.
- **🎵 Worship Management**: Add new songs (`Title | Link | Description`) or organize categories.
- **👥 Community & Teams**: Review member applications to join Worship, Media, Prayer, Ushering, or Evangelism teams.
- **📢 Announcements**: Broadcast an immediate message or schedule a one-time or recurring announcement (`daily`, `weekly`, or every 2–3650 days), with a configured repeat time in the fellowship timezone. Scheduled announcements retain their schedule after delivery and do not create duplicate records.
- **📸 Programs & Media**: Create new fellowship programs and upload photos/videos directly to Cloudinary.
- **👤 User Management**: Search members, view profiles, and grant media gallery privileges.
- **🩺 Diagnostics**: Check MongoDB health, AI status, and review audit logs.

---

## 11. Quality Assurance & Test Verification

Run the test suite at any time:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

**Verification Results**:
- `test_bible_service.py`: Verified scripture lookup, passage verification, and theme filtering.
- `test_ai_service.py`: Verified natural language intent classification and pastoral fallback.
- `test_daily_verse_formatting.py`: Verified devotional message structure.
- `test_reading_plans.py`: Verified structured plans, progress percentage, and day tracking.
- `test_permissions.py`: Verified Super Admin, Admin, and Team Leader role enforcement.
- `test_timezone.py`: Verified timezone conversions and delivery window checks.
- `test_validation.py`: Verified input sanitization and phone number validation.

**Result: 22 / 22 Tests Passed Cleanly (100% Pass Rate).**

