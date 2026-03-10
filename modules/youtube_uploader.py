"""
modules/youtube_uploader.py — Step 8a: YouTube Shorts Upload
Uploads videos to YouTube using YouTube Data API v3 with OAuth2.
"""

import json
import os
import sys
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from rich.console import Console

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()


def _get_youtube_service():
    """Authenticate and return YouTube API service. Handles OAuth2 token cache."""
    creds = None

    # Load cached token
    if config.YOUTUBE_TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(
                str(config.YOUTUBE_TOKEN_FILE),
                config.YOUTUBE_SCOPES
            )
        except Exception:
            creds = None

    # Refresh or re-auth
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                console.print("[dim]  Token refreshed successfully[/dim]")
            except Exception:
                creds = None
        if not creds:
            if not config.YOUTUBE_CLIENT_SECRET_FILE.exists():
                raise FileNotFoundError(
                    f"client_secret.json not found at {config.YOUTUBE_CLIENT_SECRET_FILE}\n"
                    "Download it from Google Cloud Console → APIs & Services → Credentials"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(config.YOUTUBE_CLIENT_SECRET_FILE),
                scopes=config.YOUTUBE_SCOPES
            )
            creds = flow.run_local_server(port=0)
            console.print("[green]  YouTube OAuth2 authorized successfully[/green]")

        # Save token
        with open(config.YOUTUBE_TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def upload_to_youtube(
    video_path: str,
    title: str,
    description: str,
    tags: list[str],
    hashtags: list[str],
    category_id: str = "28",
    privacy: str = None,
) -> dict:
    """
    Upload a video to YouTube as a Short.
    Returns {"video_id": str, "url": str}
    """
    console.print(f"\n[bold cyan]📤 Uploading to YouTube Shorts[/bold cyan]")
    console.print(f"[dim]  Title: {title[:60]}[/dim]")

    if not config.YOUTUBE_CLIENT_SECRET_FILE.exists():
        console.print("[yellow]  ⚠ client_secret.json not found — skipping YouTube upload[/yellow]")
        return {"video_id": None, "url": None, "skipped": True}

    privacy_status = privacy or config.YOUTUBE_PRIVACY

    # Ensure #Shorts is in title
    if "#Shorts" not in title and "#shorts" not in title:
        title = title + " #Shorts"

    # Append hashtags to description
    hashtag_str = " ".join(hashtags[:15])
    full_description = description + f"\n\n{hashtag_str}"

    body = {
        "snippet": {
            "title": title[:100],
            "description": full_description[:5000],
            "tags": tags[:500],
            "categoryId": category_id,
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        }
    }

    try:
        youtube = _get_youtube_service()
        media = MediaFileUpload(
            video_path,
            mimetype="video/mp4",
            resumable=True,
            chunksize=1024 * 1024 * 5  # 5MB chunks
        )
        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media
        )

        response = None
        console.print("[dim]  Uploading (this may take a minute)...[/dim]")
        while response is None:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                console.print(f"[dim]  Upload progress: {pct}%[/dim]", end="\r")

        video_id = response.get("id")
        url = f"https://www.youtube.com/shorts/{video_id}"

        console.print(f"\n[bold green]✓ YouTube upload complete![/bold green]")
        console.print(f"[cyan]  URL: {url}[/cyan]")
        return {"video_id": video_id, "url": url, "skipped": False}

    except HttpError as e:
        console.print(f"[red]YouTube API error: {e}[/red]")
        return {"video_id": None, "url": None, "skipped": False, "error": str(e)}
    except Exception as e:
        console.print(f"[red]YouTube upload error: {e}[/red]")
        return {"video_id": None, "url": None, "skipped": False, "error": str(e)}


def run_youtube_upload(pipeline_data: dict) -> dict:
    """Main entry point."""
    video_path = pipeline_data.get("video_path", "")
    meta = pipeline_data.get("metadata", {})

    if not video_path or not Path(video_path).exists():
        console.print("[yellow]  ⚠ No video file found — skipping YouTube upload[/yellow]")
        return {**pipeline_data, "youtube_result": {"skipped": True}}

    result = upload_to_youtube(
        video_path=video_path,
        title=meta.get("best_title", "Amazing Short Video"),
        description=meta.get("description", ""),
        tags=meta.get("youtube_tags", []),
        hashtags=meta.get("youtube_hashtags", []),
        category_id=meta.get("category_id", "28"),
    )
    return {**pipeline_data, "youtube_result": result}


if __name__ == "__main__":
    console.print("[cyan]YouTube uploader — testing OAuth2 connection...[/cyan]")
    try:
        svc = _get_youtube_service()
        console.print("[green]✓ YouTube OAuth2 connected successfully![/green]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
