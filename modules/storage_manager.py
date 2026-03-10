"""
modules/storage_manager.py — Step 7: Storage
Saves all session assets locally and optionally backs up to Google Drive.
"""

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()


def save_session(
    script_data: dict,
    video_path: str,
    metadata: dict,
    audio_path: Optional[str] = None,
) -> dict:
    """
    Record complete session info to sessions.json.
    Returns session dict.
    """
    console.print(f"\n[bold cyan]💾 Step 7: Saving Session[/bold cyan]")

    session = {
        "session_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "timestamp": datetime.now().isoformat(),
        "topic": script_data.get("_topic", "unknown"),
        "hook": script_data.get("hook", ""),
        "script_hash": script_data.get("_script_hash", ""),
        "script_path": script_data.get("_script_path", ""),
        "audio_path": audio_path or script_data.get("audio_path", ""),
        "video_path": video_path,
        "meta_path": script_data.get("_meta_path", ""),
        "best_title": metadata.get("best_title", ""),
        "youtube_uploaded": False,
        "youtube_video_id": None,
        "youtube_views": 0,
        "youtube_likes": 0,
    }

    # Load existing sessions
    sessions = []
    if config.SESSIONS_FILE.exists():
        try:
            with open(config.SESSIONS_FILE, "r", encoding="utf-8") as f:
                sessions = json.load(f)
        except Exception:
            sessions = []

    sessions.append(session)

    with open(config.SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions, f, indent=2, ensure_ascii=False)

    console.print(f"[green]✓ Session saved:[/green] {session['session_id']}")

    # Optional Google Drive backup
    if config.ENABLE_GDRIVE_BACKUP:
        _upload_to_gdrive(video_path, session["session_id"])

    return session


def _upload_to_gdrive(video_path: str, session_id: str) -> None:
    """Upload video to Google Drive using PyDrive2."""
    try:
        from pydrive2.auth import GoogleAuth
        from pydrive2.drive import GoogleDrive

        gauth = GoogleAuth()
        gauth.LocalWebserverAuth()
        drive = GoogleDrive(gauth)

        # Create or find folder
        folder_list = drive.ListFile({
            "q": "title='AI_Content_Bot' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        }).GetList()
        if folder_list:
            folder_id = folder_list[0]["id"]
        else:
            folder = drive.CreateFile({
                "title": "AI_Content_Bot",
                "mimeType": "application/vnd.google-apps.folder"
            })
            folder.Upload()
            folder_id = folder["id"]

        # Upload video
        f = drive.CreateFile({
            "title": f"video_{session_id}.mp4",
            "parents": [{"id": folder_id}]
        })
        f.SetContentFile(video_path)
        f.Upload()
        console.print(f"[green]✓ Uploaded to Google Drive[/green]")
    except ImportError:
        console.print("[yellow]PyDrive2 not installed — skipping Drive upload[/yellow]")
    except Exception as e:
        console.print(f"[red]Google Drive upload error: {e}[/red]")


def load_sessions() -> list[dict]:
    """Load all past sessions from sessions.json."""
    if not config.SESSIONS_FILE.exists():
        return []
    try:
        with open(config.SESSIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def update_session(session_id: str, **updates) -> None:
    """Update a session record by session_id (e.g., after upload or analytics)."""
    sessions = load_sessions()
    for s in sessions:
        if s.get("session_id") == session_id:
            s.update(updates)
            break
    with open(config.SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions, f, indent=2, ensure_ascii=False)


def get_past_topics() -> list[str]:
    """Return a list of topics that have already been generated."""
    sessions = load_sessions()
    past_topics = [s.get("topic") for s in sessions if s.get("topic")]
    return list(set(past_topics))


def run_storage(script_data: dict, video_data: dict) -> dict:
    """Main entry point."""
    video_path = video_data.get("video_path", "")
    metadata = video_data.get("metadata", {})
    audio_path = video_data.get("audio_path", "")
    session = save_session(script_data, video_path, metadata, audio_path)
    return {**video_data, "session": session}


if __name__ == "__main__":
    sessions = load_sessions()
    console.print(f"[green]Total sessions logged:[/green] {len(sessions)}")
    for s in sessions[-3:]:
        console.print(f"  [{s['session_id']}] {s['topic'][:40]} | YT: {s['youtube_uploaded']}")

