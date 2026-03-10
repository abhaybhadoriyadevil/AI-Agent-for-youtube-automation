"""
modules/metadata_generator.py — Step 6: Title & Description
Generates SEO-optimized YouTube metadata using Gemini API.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

from google import genai
from google.genai import types
from rich.console import Console
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()


METADATA_PROMPT = """You are an expert YouTube Shorts SEO strategist.

Video topic: {topic}
Script hook: {hook}
Script summary: {summary}

Generate viral, high-CTR metadata for this short-form video.

OUTPUT FORMAT (strict JSON only, no markdown):
{{
  "youtube_titles": [
    "<title option 1 — under 60 chars, includes #Shorts>",
    "<title option 2 — under 60 chars, power word hook>",
    "<title option 3 — question format>"
  ],
  "description": "<YouTube description, 150-200 words, includes keywords naturally, ends with subscribe CTA>",
  "youtube_hashtags": ["#Shorts", "#AI", "<10 more relevant hashtags>"],
  "youtube_tags": ["tag1", "tag2", "<8-12 searchable tags without #>"],
  "best_title": "<the single best title from your 3 options>",
  "thumbnail_text": "<5-7 word punchy thumbnail text in ALL CAPS>",
  "category_id": "28"
}}

Rules:
- Titles must create curiosity gap or shock
- Use numbers and power words (secret, shocking, truth, billion)
- Hashtags must be relevant, not spammy
- No clickbait that misrepresents the content
"""


def _get_client() -> genai.Client:
    return genai.Client(api_key=config.GEMINI_API_KEY)


def generate_metadata(script_data: dict) -> dict:
    """Generate SEO metadata using Gemini."""
    if not config.GEMINI_API_KEY:
        console.print("[yellow]⚠ GEMINI_API_KEY not set — using fallback metadata[/yellow]")
        return _fallback_metadata(script_data)

    console.print(f"\n[bold cyan]📋 Step 6: Generating Metadata[/bold cyan]")

    topic = script_data.get("_topic", "viral technology")
    hook = script_data.get("hook", "")
    full_script = script_data.get("full_script", "")
    summary = full_script[:200].strip() + "..." if len(full_script) > 200 else full_script

    prompt = METADATA_PROMPT.format(topic=topic, hook=hook, summary=summary)
    client = _get_client()
    try:
        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=2048,
                response_mime_type="application/json",
            )
        )
        raw = response.text.strip()
    except Exception as e:
        console.print(f"[yellow]  Gemini API error in metadata (likely quota): {e}[/yellow]")
        return _fallback_metadata(script_data)

    # Strip markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip().rstrip("```").strip()

    try:
        meta = json.loads(raw)
    except json.JSONDecodeError:
        console.print("[yellow]Metadata JSON parse failed — using fallback[/yellow]")
        return _fallback_metadata(script_data)

    console.print(f"[bold green]✓ Metadata generated[/bold green]")
    _display_metadata(meta)
    return meta


def _fallback_metadata(script_data: dict) -> dict:
    """Minimal fallback metadata when API is unavailable."""
    topic = script_data.get("_topic", "AI facts")
    return {
        "youtube_titles": [
            f"This Will SHOCK You About {topic} #Shorts",
            f"The Truth About {topic} Nobody Tells You #Shorts",
            f"Why {topic} Is Changing Everything #Shorts",
        ],
        "best_title": f"This Will SHOCK You About {topic} #Shorts",
        "description": f"In this video we reveal shocking truths about {topic}. Subscribe for more daily content!",
        "youtube_hashtags": ["#Shorts", "#AI", "#Technology", "#Facts", "#Viral"],
        "youtube_tags": [topic, "ai facts", "technology", "viral", "shorts"],
        "thumbnail_text": f"SHOCKING TRUTH ABOUT {topic.upper()}",
        "category_id": "28",
    }


def _display_metadata(meta: dict) -> None:
    """Pretty-print metadata in a Rich table."""
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Field")
    table.add_column("Value")
    table.add_row("Best Title", meta.get("best_title", "")[:70])
    table.add_row("Thumbnail Text", meta.get("thumbnail_text", ""))
    yt_tags = " ".join(meta.get("youtube_hashtags", [])[:6])
    table.add_row("YT Hashtags", yt_tags)
    console.print(table)


def save_metadata(meta: dict, topic: str) -> Path:
    """Save metadata JSON to output/metadata/."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_topic = "".join(c if c.isalnum() else "_" for c in topic[:25])
    path = config.METADATA_DIR / f"meta_{safe_topic}_{timestamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    console.print(f"[green]✓ Metadata saved:[/green] {path.name}")
    return path


def run_metadata_generation(script_data: dict) -> dict:
    """Main entry point. Returns merged dict with metadata fields added."""
    meta = generate_metadata(script_data)
    meta_path = save_metadata(meta, script_data.get("_topic", "video"))
    return {**script_data, "metadata": meta, "_meta_path": str(meta_path)}


if __name__ == "__main__":
    test_script = {
        "_topic": "artificial intelligence",
        "hook": "AI has already replaced 300 million jobs worldwide.",
        "full_script": "AI is changing the world faster than anyone expected...",
    }
    result = run_metadata_generation(test_script)
    console.print("\n[bold]Best Title:[/bold]", result["metadata"].get("best_title"))
