"""
modules/voice_generator.py — Step 4: Voice Generation
Converts script to natural-sounding audio using Microsoft Edge TTS (free, no API key).
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

import edge_tts
from rich.console import Console

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()


async def _generate_voice_async(text: str, output_path: Path, subtitle_path: Path) -> None:
    """Async call to edge-tts to generate audio + word-timing subtitles."""
    communicate = edge_tts.Communicate(
        text=text,
        voice=config.TTS_VOICE,
        rate=config.TTS_RATE,
        volume=config.TTS_VOLUME,
    )
    sub_maker = edge_tts.SubMaker()

    with open(output_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                # Support both old API (.feed) and new API (.create_sub)
                try:
                    sub_maker.create_sub(
                        (chunk["offset"], chunk["duration"]),
                        chunk["text"]
                    )
                except AttributeError:
                    try:
                        sub_maker.feed(chunk)
                    except Exception:
                        pass

    # Save subtitle file (SRT format) — support both old and new API
    try:
        srt_content = sub_maker.generate_subs()
    except AttributeError:
        try:
            srt_content = sub_maker.get_srt()
        except AttributeError:
            srt_content = ""

    with open(subtitle_path, "w", encoding="utf-8") as sub_file:
        sub_file.write(srt_content if srt_content else "")


def generate_voice(full_script: str, topic: str = "") -> dict:
    """
    Generate voice audio from the full script text.

    Returns:
    {
        "audio_path": str,
        "subtitle_path": str,
        "duration_estimate_s": float
    }
    """
    console.print(f"\n[bold cyan]🎙 Step 4: Generating Voice Audio[/bold cyan]")
    console.print(f"[dim]Voice: {config.TTS_VOICE} | Rate: {config.TTS_RATE}[/dim]")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_topic = "".join(c if c.isalnum() else "_" for c in (topic or "video")[:20])

    audio_path = config.VOICE_DIR / f"voice_{safe_topic}_{timestamp}.mp3"
    subtitle_path = config.VOICE_DIR / f"subs_{safe_topic}_{timestamp}.srt"

    # Run async generator
    asyncio.run(_generate_voice_async(full_script, audio_path, subtitle_path))

    # Estimate duration: average 150 words per minute, rate adjusted
    word_count = len(full_script.split())
    rate_pct = config.TTS_RATE.replace("+", "").replace("%", "")
    try:
        rate_adj = 1 + float(rate_pct) / 100
    except ValueError:
        rate_adj = 1.0
    duration_estimate = (word_count / 150) * 60 / rate_adj

    console.print(f"[bold green]✓ Voice generated:[/bold green] {audio_path.name}")
    console.print(f"[dim]Estimated duration: {duration_estimate:.1f}s | Words: {word_count}[/dim]")

    return {
        "audio_path": str(audio_path),
        "subtitle_path": str(subtitle_path),
        "duration_estimate_s": round(duration_estimate, 1),
    }


def run_voice_generation(script_data: dict) -> dict:
    """Main entry point. Reads full_script from script_data dict."""
    full_script = script_data.get("full_script", "")
    topic = script_data.get("_topic", "")
    if not full_script:
        raise ValueError("No full_script found in script_data")
    voice_result = generate_voice(full_script, topic)
    return {**script_data, **voice_result}


if __name__ == "__main__":
    # Standalone test
    test_script = {
        "full_script": (
            "Did you know that artificial intelligence has already replaced "
            "over 300 million jobs worldwide? And the next wave is coming faster "
            "than anyone predicted. The workers who survive won't be the smartest. "
            "They'll be the ones who learn to work WITH AI, not against it. "
            "Are you ready? Follow for more AI secrets they don't want you to know."
        ),
        "_topic": "artificial_intelligence"
    }
    result = run_voice_generation(test_script)
    console.print(f"\n[green]Voice saved to:[/green] {result['audio_path']}")
    console.print(f"[green]Subtitles saved to:[/green] {result['subtitle_path']}")
