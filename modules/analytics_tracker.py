"""
modules/analytics_tracker.py — Step 9: Learning Loop
Tracks YouTube video performance and generates hook improvement insights.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()

ANALYTICS_FILE = config.ANALYTICS_DIR / "analytics.json"


def _get_youtube_data_service():
    """Get YouTube v3 service for video stats."""
    from googleapiclient.discovery import build
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    if not config.YOUTUBE_TOKEN_FILE.exists():
        return None
    try:
        creds = Credentials.from_authorized_user_file(
            str(config.YOUTUBE_TOKEN_FILE), config.YOUTUBE_SCOPES
        )
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        return build("youtube", "v3", credentials=creds)
    except Exception:
        return None


def fetch_video_stats(video_id: str) -> dict:
    """Fetch views, likes, comments for a YouTube video."""
    if not video_id:
        return {}
    try:
        service = _get_youtube_data_service()
        if not service:
            return {}
        resp = service.videos().list(
            part="statistics",
            id=video_id
        ).execute()
        items = resp.get("items", [])
        if not items:
            return {}
        stats = items[0].get("statistics", {})
        return {
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comments": int(stats.get("commentCount", 0)),
        }
    except Exception as e:
        console.print(f"[dim red]  Stats fetch error: {e}[/dim red]")
        return {}


def update_analytics_for_all_sessions() -> None:
    """Loop through all sessions and update YouTube stats."""
    console.print(f"\n[bold cyan]📊 Step 9: Analytics Update[/bold cyan]")

    if not config.SESSIONS_FILE.exists():
        console.print("[dim]  No sessions to track yet.[/dim]")
        return

    with open(config.SESSIONS_FILE, "r") as f:
        sessions = json.load(f)

    updated = 0
    for session in sessions:
        video_id = session.get("youtube_video_id")
        if not video_id:
            continue
        stats = fetch_video_stats(video_id)
        if stats:
            session.update(stats)
            updated += 1

    with open(config.SESSIONS_FILE, "w") as f:
        json.dump(sessions, f, indent=2, ensure_ascii=False)

    analytics_entry = {
        "timestamp": datetime.now().isoformat(),
        "sessions_tracked": updated,
        "sessions": [
            {
                "session_id": s.get("session_id"),
                "topic": s.get("topic"),
                "hook": s.get("hook", "")[:80],
                "views": s.get("views", 0),
                "likes": s.get("likes", 0),
                "comments": s.get("comments", 0),
            }
            for s in sessions if s.get("youtube_video_id")
        ]
    }

    history = []
    if ANALYTICS_FILE.exists():
        with open(ANALYTICS_FILE, "r") as f:
            history = json.load(f)
    history.append(analytics_entry)
    with open(ANALYTICS_FILE, "w") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

    console.print(f"[green]✓ Updated analytics for {updated} sessions[/green]")


def get_top_hooks(n: int = 5) -> list[dict]:
    """Return top-performing hooks by view count."""
    if not config.SESSIONS_FILE.exists():
        return []
    with open(config.SESSIONS_FILE, "r") as f:
        sessions = json.load(f)
    with_stats = [s for s in sessions if s.get("views", 0) > 0]
    with_stats.sort(key=lambda s: s.get("views", 0), reverse=True)
    return with_stats[:n]


def generate_hook_improvement_report() -> str:
    """Use Gemini to analyze top hooks and suggest improvements."""
    top = get_top_hooks(5)
    if not top:
        return "Not enough data yet to generate improvement report."
    if not config.GEMINI_API_KEY:
        return "GEMINI_API_KEY not set — cannot generate AI report."

    from google import genai
    client = genai.Client(api_key=config.GEMINI_API_KEY)

    hooks_summary = "\n".join(
        f"- Hook: '{h.get('hook', '')[:100]}' | Views: {h.get('views', 0)} | Topic: {h.get('topic', '')}"
        for h in top
    )
    prompt = f"""Analyze these top-performing viral video hooks and provide:
1. What patterns make them successful
2. 5 new improved hook formulas to use next
3. Which emotional triggers work best

Top hooks by views:
{hooks_summary}

Reply in clear, actionable bullet points."""

    response = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=prompt,
    )
    report = response.text.strip()

    report_path = config.ANALYTICS_DIR / f"hook_report_{datetime.now().strftime('%Y%m%d')}.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    console.print(f"[green]✓ Hook improvement report saved:[/green] {report_path.name}")
    return report


def print_dashboard() -> None:
    """Print a summary analytics table in the terminal."""
    if not config.SESSIONS_FILE.exists():
        console.print("[dim]  No data yet.[/dim]")
        return

    with open(config.SESSIONS_FILE, "r") as f:
        sessions = json.load(f)

    table = Table(title="[bold cyan]📊 Content Performance Dashboard[/bold cyan]", show_lines=True)
    table.add_column("Date", style="dim")
    table.add_column("Topic", style="cyan")
    table.add_column("Views", justify="right", style="green")
    table.add_column("Likes", justify="right", style="yellow")
    table.add_column("YT ✓", justify="center")

    for s in sorted(sessions, key=lambda x: x.get("timestamp", ""), reverse=True)[:10]:
        ts = s.get("timestamp", "")[:10]
        topic = s.get("topic", "")[:30]
        views = str(s.get("views", "—"))
        likes = str(s.get("likes", "—"))
        yt = "✓" if s.get("youtube_uploaded") else "✗"
        table.add_row(ts, topic, views, likes, yt)

    console.print(table)


if __name__ == "__main__":
    update_analytics_for_all_sessions()
    print_dashboard()
    console.print("\n[bold]Hook Improvement Report:[/bold]")
    console.print(generate_hook_improvement_report())
