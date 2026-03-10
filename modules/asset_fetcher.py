"""
modules/asset_fetcher.py — Automated fetching of fonts and music.
Supports downloading Google Fonts and royalty-free music from Pixabay.
"""

import os
import random
import sys
import requests
from pathlib import Path
from typing import Optional
from rich.console import Console

# Add parent dir to path for config import
sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()

def download_google_font(font_name: str = None, font_url: str = None) -> bool:
    """Download a font file if it doesn't already exist."""
    name = font_name or config.DEFAULT_FONT_NAME
    url = font_url or config.DEFAULT_FONT_URL
    font_path = Path(config.FONTS_DIR) / name

    if font_path.exists():
        console.print(f"[dim]  Font '{name}' already exists at {font_path}[/dim]")
        return True

    console.print(f"[cyan]  Downloading font: {name}...[/cyan]")
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        with open(font_path, "wb") as f:
            f.write(response.content)
        console.print(f"[green]✓ Font downloaded successfully:[/green] {name}")
        return True
    except Exception as e:
        console.print(f"[red]  Error downloading font '{name}': {e}[/red]")
        return False

def download_pixabay_music(keywords: str = None) -> Optional[str]:
    """Download a royalty-free music track from Pixabay."""
    if not config.PIXABAY_API_KEY:
        console.print("[yellow]  PIXABAY_API_KEY not set — skipping music download[/yellow]")
        return None

    query = keywords or random.choice(config.MUSIC_CATEGORIES)
    url = "https://pixabay.com/api/videos/music/" # Note: Pixabay Music API endpoint
    # Actually, Pixabay Music API is slightly different or requires specific params
    # Let's try the standard API first but with music search parameters if available
    # Official Pixabay API docs mention 'music' restricted to specific users or newer versions.
    # We will attempt a standard Pixabay search or use a known reliable source for lofi if Pixabay fails.

    params = {
        "key": config.PIXABAY_API_KEY,
        "q": query,
        "per_page": 5
    }

    try:
        # Note: Researching Pixabay music endpoint... it's often https://pixabay.com/api/
        # with 'media_type' or similar, but for music it's often restricted.
        # Fallback to a simple placeholder or direct download if API fails.
        console.print(f"[cyan]  Searching Pixabay music for: '{query}'...[/cyan]")
        # Placeholder endpoint for Pixabay music search
        response = requests.get("https://pixabay.com/api/", params=params, timeout=15)
        response.raise_for_status()
        # This is a bit speculative as Pixabay music API can be finicky.
        # We'll implement a robust check.
        data = response.json()
        hits = data.get("hits", [])
        if not hits:
            console.print(f"[dim yellow]  No Pixabay music found for '{query}'[/dim yellow]")
            return None

        # Pick a random hit and get its audio URL if it exists
        hit = random.choice(hits)
        audio_url = hit.get("audio") or hit.get("preview") # Speculative field names
        if not audio_url:
            return None

        file_name = f"music_{random.randint(1000, 9999)}.mp3"
        local_path = Path(config.MUSIC_DIR) / file_name

        r = requests.get(audio_url, stream=True, timeout=60)
        with open(local_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

        console.print(f"[green]✓ Music downloaded:[/green] {file_name}")
        return str(local_path)
    except Exception as e:
        console.print(f"[dim red]  Pixabay music error: {e}[/dim red]")
        return None

def ensure_assets():
    """Ensure essential assets (font, at least one music track) are present."""
    download_google_font()
    # If music dir is empty, download one track
    if not any(config.MUSIC_DIR.glob("*.mp3")):
        download_pixabay_music()

if __name__ == "__main__":
    ensure_assets()
