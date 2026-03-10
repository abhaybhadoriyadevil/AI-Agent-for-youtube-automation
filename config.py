"""
config.py — Central configuration for AI Content Automation System
Loads from .env file and provides typed config values to all modules.
"""

import sys
import io
# Force UTF-8 output on Windows to avoid CP1252 encoding errors
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        # Fallback for very old Python versions
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env
load_dotenv()

# ── Base Paths ────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.resolve()
OUTPUT_DIR = BASE_DIR / "output"
ASSETS_DIR = BASE_DIR / "assets"

# Sub-output directories
SCRIPTS_DIR = OUTPUT_DIR / "scripts"
VOICE_DIR = OUTPUT_DIR / "voice"
VIDEOS_DIR = OUTPUT_DIR / "videos"
METADATA_DIR = OUTPUT_DIR / "metadata"
ANALYTICS_DIR = OUTPUT_DIR / "analytics"
SESSIONS_FILE = OUTPUT_DIR / "sessions.json"

# Assets
MUSIC_DIR = ASSETS_DIR / "music"
FONTS_DIR = ASSETS_DIR / "fonts"
SUBTITLE_FONT = str(FONTS_DIR / "Roboto-Bold.ttf")
# Create required directories automatically
for d in [SCRIPTS_DIR, VOICE_DIR, VIDEOS_DIR, METADATA_DIR,
          ANALYTICS_DIR, MUSIC_DIR, FONTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── API Keys ──────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY   = os.getenv("GROQ_API_KEY", "")   # Free fallback: groq.com
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "AIContentBot/1.0")

# True only when real credentials are provided (not placeholders)
_REDDIT_PLACEHOLDERS = {"your_reddit_client_id_here", "your_reddit_client_secret_here", ""}
REDDIT_CONFIGURED = (
    bool(REDDIT_CLIENT_ID) and
    REDDIT_CLIENT_ID not in _REDDIT_PLACEHOLDERS and
    REDDIT_CLIENT_SECRET not in _REDDIT_PLACEHOLDERS
)

# ── YouTube OAuth ─────────────────────────────────────────────────────────────
YOUTUBE_CLIENT_SECRET_FILE = BASE_DIR / "client_secret.json"
YOUTUBE_TOKEN_FILE = BASE_DIR / "token.json"
YOUTUBE_PRIVACY = os.getenv("YOUTUBE_PRIVACY", "public")
YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
                  "https://www.googleapis.com/auth/youtube.readonly",
                  "https://www.googleapis.com/auth/yt-analytics.readonly"]

# ── Google Drive & Storage ────────────────────────────────────────────────────
ENABLE_GDRIVE_BACKUP = os.getenv("ENABLE_GDRIVE_BACKUP", "false").lower() == "true"
ENABLE_AUTO_CLEANUP = os.getenv("ENABLE_AUTO_CLEANUP", "true").lower() == "true"

# ── TTS / Voice ───────────────────────────────────────────────────────────────
TTS_VOICE = os.getenv("TTS_VOICE", "en-US-GuyNeural")
TTS_RATE = os.getenv("TTS_RATE", "+10%")
TTS_VOLUME = os.getenv("TTS_VOLUME", "+0%")

# ── Video Settings ────────────────────────────────────────────────────────────
VIDEO_WIDTH = int(os.getenv("VIDEO_WIDTH", "1080"))
VIDEO_HEIGHT = int(os.getenv("VIDEO_HEIGHT", "1920"))
VIDEO_FPS = int(os.getenv("VIDEO_FPS", "30"))
VIDEO_ASPECT = VIDEO_WIDTH / VIDEO_HEIGHT  # 9:16

# ── Scheduler ─────────────────────────────────────────────────────────────────
SCHEDULE_HOUR = int(os.getenv("SCHEDULE_HOUR", "9"))
SCHEDULE_MINUTE = int(os.getenv("SCHEDULE_MINUTE", "0"))

# ── Niche Topics ──────────────────────────────────────────────────────────────
NICHE_TOPICS_RAW = os.getenv(
    "NICHE_TOPICS",
    "artificial intelligence,future technology,psychology,money making,motivation,life hacks"
)
NICHE_TOPICS = [t.strip() for t in NICHE_TOPICS_RAW.split(",")]

# ── Reddit Subreddits for trend research ──────────────────────────────────────
REDDIT_SUBREDDITS = [
    "artificial", "ChatGPT", "Futurology", "mindblowing",
    "GetMotivated", "Entrepreneur", "psychology", "technology",
    "interestingasfuck", "nextfuckinglevel"
]

# ── Gemini Model ──────────────────────────────────────────────────────────────
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-pro-latest")

# ── Font & Music ─────────────────────────────────────────────────────────────
DEFAULT_FONT_NAME = "Roboto-Bold.ttf"
# Definitive raw URL from Google Fonts repo
DEFAULT_FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/roboto/static/Roboto-Bold.ttf"
MUSIC_CATEGORIES = ["lofi", "ambient", "cinematic", "electronic", "upbeat"]

# ── Premium Enhancements ──────────────────────────────────────────────────────
WATERMARK_TEXT = os.getenv("WATERMARK_TEXT", "@ai_content_bot")
ENABLE_TRANSITIONS = os.getenv("ENABLE_TRANSITIONS", "true").lower() == "true"
CROSSFADE_DURATION = float(os.getenv("CROSSFADE_DURATION", "0.5"))

# ── Hook Patterns for script generation ──────────────────────────────────────
HOOK_PATTERNS = [
    "Did you know that {topic} is about to change everything?",
    "99% of people don't know this about {topic}...",
    "In the next 5 years, {topic} will shock the world.",
    "This one fact about {topic} will blow your mind.",
    "Scientists just discovered something terrifying about {topic}.",
    "The truth about {topic} that no one is talking about.",
    "If you're not using {topic} yet, you're already behind.",
    "What if I told you {topic} can make you rich?",
]

def validate_config():
    """Check required API keys and warn about missing ones."""
    warnings = []
    if not GEMINI_API_KEY:
        warnings.append("GEMINI_API_KEY is not set — script generation will fail")
    if not PEXELS_API_KEY:
        warnings.append("PEXELS_API_KEY is not set — will use fallback visuals only")
    if not REDDIT_CONFIGURED:
        warnings.append("Reddit API not configured — Reddit trends will be skipped (get keys at reddit.com/prefs/apps)")

    if not YOUTUBE_CLIENT_SECRET_FILE.exists():
        warnings.append("client_secret.json not found — YouTube upload will be skipped")
    return warnings

if __name__ == "__main__":
    from rich.console import Console
    from rich.table import Table
    console = Console()

    table = Table(title="[bold cyan]AI Content Bot — Config Status[/bold cyan]")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Base Directory", str(BASE_DIR))
    table.add_row("Output Directory", str(OUTPUT_DIR))
    table.add_row("Gemini API Key", "[OK] Set" if GEMINI_API_KEY else "[MISSING]")
    table.add_row("Pexels API Key", "[OK] Set" if PEXELS_API_KEY else "[MISSING]")
    table.add_row("Pixabay API Key", "[OK] Set" if PIXABAY_API_KEY else "[MISSING]")
    table.add_row("Reddit Client ID", "[OK] Set" if REDDIT_CLIENT_ID else "[MISSING]")

    table.add_row("TTS Voice", TTS_VOICE)
    table.add_row("Video Resolution", f"{VIDEO_WIDTH}x{VIDEO_HEIGHT} @ {VIDEO_FPS}fps")
    table.add_row("Daily Post Time", f"{SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d}")
    table.add_row("Niche Topics", ", ".join(NICHE_TOPICS))
    table.add_row("GDrive Backup", "Enabled" if ENABLE_GDRIVE_BACKUP else "Disabled")

    console.print(table)

    warnings = validate_config()
    if warnings:
        console.print("\n[bold yellow]Warnings:[/bold yellow]")
        for w in warnings:
            console.print(f"  [yellow]* {w}[/yellow]")
    else:
        console.print("\n[bold green]All configurations look good![/bold green]")
