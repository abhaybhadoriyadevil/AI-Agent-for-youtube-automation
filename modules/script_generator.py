"""
modules/script_generator.py — Step 2: Script Generation
Generates 30–45 second viral short video scripts using Google Gemini API.
"""

import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from rich.console import Console
from rich.panel import Panel

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()


SCRIPT_PROMPT_TEMPLATE = """You are a viral short-form video scriptwriter. Your goal is to create addictive, emotionally engaging scripts for YouTube Shorts.

Topic: {topic}
Hook options to inspire you (pick or remix the best one): {hooks}

REQUIREMENTS:
- Total script duration: 30–45 seconds when read aloud (approx 75–115 words)
- The FIRST 3 SECONDS must be a powerful hook that creates curiosity, shock, or urgency
- Use emotional storytelling: curiosity → tension → revelation → call-to-action
- Language: simple, punchy, conversational. No jargon.
- DO NOT copy any existing content. Be 100% original.
- End with a CTA: "Follow for more" or "Comment below" or "Share this"
- Do NOT use filler words like "um", "so", "basically"

OUTPUT FORMAT (strict JSON only, no markdown):
{{
  "hook": "<first 1–2 sentences, max 15 words>",
  "full_script": "<complete word-for-word narration script>",
  "scenes": [
    {{
      "scene_number": 1,
      "duration_seconds": 5,
      "narration": "<exact words spoken in this scene>",
      "visual_description": "<what should be shown on screen>",
      "visual_type": "<one of: aerial_footage, close_up, tech_animation, person_speaking, data_visualization, nature_cinematic, urban_timelapse, abstract_motion>",
      "stock_keywords": ["keyword1", "keyword2", "keyword3"],
      "subtitle_text": "<clean subtitle for this scene, max 8 words per line>"
    }}
  ],
  "total_duration_seconds": <integer>,
  "emotional_arc": "<one sentence describing the emotional journey>",
  "target_audience": "<who this resonates with>"
}}
"""


def _get_client() -> genai.Client:
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured. Add it to your .env file.")
    return genai.Client(api_key=config.GEMINI_API_KEY)


def _script_hash(script_data: dict) -> str:
    """Return a short fingerprint of a script's full content."""
    content = script_data.get("full_script", "") + script_data.get("hook", "")
    return hashlib.md5(content.encode("utf-8")).hexdigest()


def _get_used_script_hashes() -> set:
    """Return hashes of scripts already uploaded to YouTube."""
    try:
        from modules.storage_manager import load_sessions
        sessions = load_sessions()
        return {s.get("script_hash") for s in sessions if s.get("script_hash") and s.get("youtube_uploaded")}
    except Exception:
        return set()


def load_unused_cached_script() -> dict:
    """Load a cached script that has NOT been uploaded before."""
    used_hashes = _get_used_script_hashes()
    try:
        scripts = sorted(config.SCRIPTS_DIR.glob("*.json"), key=os.path.getmtime, reverse=True)
        for script_path in scripts:
            try:
                with open(script_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                h = _script_hash(data)
                if h not in used_hashes:
                    console.print(f"[yellow]  Falling back to cached script: {script_path.name}[/yellow]")
                    data["_is_fallback"] = True
                    data["_script_hash"] = h
                    return data
            except Exception:
                continue
    except Exception as e:
        console.print(f"[dim red]  Cache load error: {e}[/dim red]")
    console.print("[bold red]  ✗ No unused cached scripts available — cannot generate unique content.[/bold red]")
    return None


def _generate_with_groq(topic: str, hooks: list[str]) -> dict:
    """
    Use Groq API (free tier) as fallback when Gemini quota is exceeded.
    Requires: pip install groq  |  GROQ_API_KEY in .env
    """
    if not config.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not configured")

    try:
        from groq import Groq
    except ImportError:
        raise ImportError("groq package not installed. Run: pip install groq")

    client = Groq(api_key=config.GROQ_API_KEY)
    hooks_str = "\n".join(f"- {h}" for h in (hooks[:5] if hooks else ["Use your creativity"]))
    prompt = SCRIPT_PROMPT_TEMPLATE.format(topic=topic, hooks=hooks_str)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        max_tokens=4096,
        response_format={"type": "json_object"},
    )
    raw_text = response.choices[0].message.content.strip()
    script_data = json.loads(raw_text)

    required = ["hook", "full_script", "scenes", "total_duration_seconds"]
    for field in required:
        if field not in script_data:
            raise ValueError(f"Missing field in Groq response: {field}")

    console.print(f"[bold green]✓ Script generated via Groq (Llama 3):[/bold green] {script_data['total_duration_seconds']}s, {len(script_data['scenes'])} scenes")
    return script_data


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=10, max=60),
    retry=retry_if_exception_type(Exception),
    reraise=True
)
def generate_script(topic: str, hooks: list[str]) -> dict:
    """
    Call Gemini API to generate a complete viral script.
    Falls back to Groq (free) if Gemini quota is exceeded.
    Returns parsed JSON dict with hook, full_script, scenes, etc.
    """
    console.print(f"\n[bold cyan]✍ Step 2: Generating Script[/bold cyan]")
    console.print(f"[dim]Topic: {topic}[/dim]")

    hooks_str = "\n".join(f"- {h}" for h in (hooks[:5] if hooks else ["Use your creativity"]))
    prompt = SCRIPT_PROMPT_TEMPLATE.format(topic=topic, hooks=hooks_str)

    client = _get_client()
    try:
        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.85,
                top_p=0.95,
                max_output_tokens=4096,
                response_mime_type="application/json",
            )
        )
        raw_text = response.text.strip()
    except Exception as gemini_err:
        console.print(f"[yellow]  Gemini API error (likely quota): trying Groq fallback...[/yellow]")

        # ── Fallback 1: Groq (free, fast) ────────────────────────────────────
        try:
            groq_data = _generate_with_groq(topic, hooks)
            console.print("[green]  ✓ Groq fallback succeeded![/green]")
            return groq_data
        except Exception as groq_err:
            console.print(f"[yellow]  Groq fallback failed: {groq_err}[/yellow]")

        # ── Fallback 2: Unused cached script ─────────────────────────────────
        cached = load_unused_cached_script()
        if cached:
            return cached

        raise RuntimeError(
            "All script sources failed (Gemini quota + Groq unavailable + no unused cached scripts). "
            "Skipping upload to avoid duplicate content."
        )


    # Strip markdown code fences if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
    raw_text = raw_text.strip().rstrip("```").strip()

    try:
        script_data = json.loads(raw_text)
    except json.JSONDecodeError as e:
        console.print(f"[red]JSON parse error: {e}[/red]")
        console.print(f"[dim]Raw response:\n{raw_text[:500]}[/dim]")
        raise ValueError(f"Gemini returned invalid JSON: {e}")

    # Validate required fields
    required = ["hook", "full_script", "scenes", "total_duration_seconds"]
    for field in required:
        if field not in script_data:
            raise ValueError(f"Missing field in LLM response: {field}")

    console.print(f"[bold green]✓ Script generated:[/bold green] {script_data['total_duration_seconds']}s, {len(script_data['scenes'])} scenes")
    console.print(Panel(f"[bold]Hook:[/bold] {script_data['hook']}", title="Generated Hook", border_style="cyan"))

    return script_data


def save_script(script_data: dict, topic: str) -> Path:
    """Save generated script to output/scripts/ as JSON and TXT."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_topic = "".join(c if c.isalnum() else "_" for c in topic[:30])

    json_path = config.SCRIPTS_DIR / f"script_{safe_topic}_{timestamp}.json"
    txt_path = config.SCRIPTS_DIR / f"script_{safe_topic}_{timestamp}.txt"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(script_data, f, indent=2, ensure_ascii=False)

    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(f"TOPIC: {topic}\n")
        f.write(f"TOTAL DURATION: {script_data.get('total_duration_seconds', '?')}s\n")
        f.write(f"EMOTIONAL ARC: {script_data.get('emotional_arc', '')}\n\n")
        f.write("=" * 60 + "\n")
        f.write("HOOK:\n")
        f.write(script_data.get("hook", "") + "\n\n")
        f.write("FULL SCRIPT:\n")
        f.write(script_data.get("full_script", "") + "\n\n")
        f.write("=" * 60 + "\nSCENES:\n")
        for sc in script_data.get("scenes", []):
            f.write(f"\n[Scene {sc.get('scene_number')}] — {sc.get('duration_seconds')}s\n")
            f.write(f"  Narration: {sc.get('narration')}\n")
            f.write(f"  Visual: {sc.get('visual_description')}\n")
            f.write(f"  Keywords: {', '.join(sc.get('stock_keywords', []))}\n")
            f.write(f"  Subtitle: {sc.get('subtitle_text')}\n")

    console.print(f"[green]✓ Script saved:[/green] {json_path.name}")
    return json_path


def run_script_generation(trend_data: dict) -> dict:
    """Main entry point. Takes trend_data dict, returns script_data dict + file path."""
    topic = trend_data.get("topic", "artificial intelligence")
    hooks = trend_data.get("hooks", [])

    script_data = generate_script(topic, hooks)
    # Attach a content hash so sessions.json can track what was already uploaded
    if "_script_hash" not in script_data:
        script_data["_script_hash"] = _script_hash(script_data)
    script_path = save_script(script_data, topic)
    script_data["_script_path"] = str(script_path)
    script_data["_topic"] = topic
    return script_data


if __name__ == "__main__":
    test_trend = {
        "topic": "artificial intelligence replacing jobs",
        "hooks": [
            "99% of people don't know this about AI...",
            "AI is about to change everything you know about work.",
        ]
    }
    result = run_script_generation(test_trend)
    console.print("\n[bold green]Script generation complete![/bold green]")
