"""
run.py — Main Orchestrator for AI Content Automation System
Runs the complete pipeline: Trend → Script → Voice → Video → Metadata → Upload → Analytics
Usage:
    python run.py              # Full run (includes upload)
    python run.py --dry-run    # Skip upload steps
    python run.py --analytics  # Only update analytics
"""

import argparse
import sys
import io
import json
import traceback
from datetime import datetime
from pathlib import Path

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

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import config
from modules.trend_research import run_trend_research
from modules.script_generator import run_script_generation
from modules.voice_generator import run_voice_generation
from modules.video_creator import run_video_creation
from modules.metadata_generator import run_metadata_generation
from modules.storage_manager import run_storage, update_session
from modules.youtube_uploader import run_youtube_upload
from modules.cleanup_manager import cleanup_session_assets
from modules.asset_fetcher import ensure_assets
from modules.analytics_tracker import update_analytics_for_all_sessions, print_dashboard

console = Console()


def print_banner():
    console.print(Panel.fit(
        "[bold cyan]🤖 AI Content Automation System[/bold cyan]\n"
        "[dim]YouTube Shorts — Fully Automated[/dim]",
        border_style="cyan"
    ))


def run_pipeline(dry_run: bool = False) -> dict:
    """
    Execute the full content production pipeline.
    Returns the final pipeline_data dict with all results.
    """
    start_time = datetime.now()
    print_banner()
    console.print(f"[dim]Pipeline started at {start_time.strftime('%Y-%m-%d %H:%M:%S')}[/dim]")

    if dry_run:
        console.print("[bold yellow]⚠ DRY RUN MODE — Upload steps will be skipped[/bold yellow]")

    # ── STEP 0: Asset Preparation ─────────────────────────────────────────────
    console.print(f"\n{Rule('[bold]STEP 0: Preparing Assets (Fonts/Music)[/bold]')}")
    ensure_assets()

    # Validate config
    warnings = config.validate_config()
    if warnings:
        for w in warnings:
            console.print(f"[yellow]  ⚠ {w}[/yellow]")

    pipeline_data = {}

    try:
        # ── STEP 1: Trend Research ─────────────────────────────────────────────
        console.print(f"\n{Rule('[bold]STEP 1 of 9: Trend Research[/bold]')}")
        trend_data = run_trend_research()
        pipeline_data.update(trend_data)

        # ── STEP 2: Script Generation ──────────────────────────────────────────
        console.print(f"\n{Rule('[bold]STEP 2 of 9: Script Generation[/bold]')}")
        script_data = run_script_generation(trend_data)
        pipeline_data.update(script_data)

        # ── STEP 3: Content Structuring (embedded in script_generator) ─────────
        # Scene breakdown is already included in script_data["scenes"]
        console.print(f"\n[bold cyan]📐 Step 3: Content Structuring[/bold cyan]")
        console.print(f"[green]  ✓ {len(script_data.get('scenes', []))} scenes structured[/green]")
        for i, sc in enumerate(script_data.get("scenes", []), 1):
            console.print(
                f"  [dim]Scene {i}: {sc.get('duration_seconds')}s — "
                f"{sc.get('visual_type', 'video')} — "
                f"Keywords: {', '.join(sc.get('stock_keywords', [])[:2])}[/dim]"
            )

        # ── STEP 4: Voice Generation ───────────────────────────────────────────
        console.print(f"\n{Rule('[bold]STEP 4 of 9: Voice Generation[/bold]')}")
        voice_data = run_voice_generation(script_data)
        pipeline_data.update(voice_data)

        # ── STEP 5: Video Creation ─────────────────────────────────────────────
        console.print(f"\n{Rule('[bold]STEP 5 of 9: Video Creation[/bold]')}")
        video_data = run_video_creation(script_data, voice_data)
        pipeline_data.update(video_data)

        # ── STEP 6: Metadata Generation ────────────────────────────────────────
        console.print(f"\n{Rule('[bold]STEP 6 of 9: Metadata Generation[/bold]')}")
        meta_data = run_metadata_generation(script_data)
        pipeline_data.update(meta_data)

        # ── STEP 7: Storage ────────────────────────────────────────────────────
        console.print(f"\n{Rule('[bold]STEP 7 of 9: Storage[/bold]')}")
        storage_data = run_storage(pipeline_data, pipeline_data)
        pipeline_data.update(storage_data)
        session_id = pipeline_data.get("session", {}).get("session_id")

        if not dry_run:
            # ── STEP 8a: YouTube Upload ────────────────────────────────────────
            console.print(f"\n{Rule('[bold]STEP 8 of 9: Platform Upload[/bold]')}")
            yt_data = run_youtube_upload(pipeline_data)
            pipeline_data.update(yt_data)

            yt_result = pipeline_data.get("youtube_result", {})
            if yt_result.get("video_id"):
                if session_id:
                    update_session(
                        session_id,
                        youtube_uploaded=True,
                        youtube_video_id=yt_result["video_id"],
                    )
                # Cleanup files after successful upload
                cleanup_session_assets(pipeline_data)


            # ── STEP 9: Analytics ──────────────────────────────────────────────
            console.print(f"\n{Rule('[bold]STEP 9 of 9: Analytics Update[/bold]')}")
            update_analytics_for_all_sessions()
        else:
            console.print(f"\n[bold yellow]⏭ Skipping Steps 8–9 (dry run)[/bold yellow]")

        # ── Summary ────────────────────────────────────────────────────────────
        elapsed = (datetime.now() - start_time).seconds
        console.print(f"\n{Rule()}")
        console.print(Panel.fit(
            f"[bold green]✅ Pipeline Complete![/bold green]\n\n"
            f"[cyan]Topic:[/cyan]  {pipeline_data.get('_topic', '')}\n"
            f"[cyan]Video:[/cyan]  {Path(pipeline_data.get('video_path', '')).name}\n"
            f"[cyan]Title:[/cyan]  {pipeline_data.get('metadata', {}).get('best_title', '')[:60]}\n"
            f"[cyan]Time:[/cyan]   {elapsed}s\n"
            + (f"[cyan]YouTube:[/cyan] https://www.youtube.com/shorts/{pipeline_data.get('youtube_result', {}).get('video_id', 'N/A')}\n"
               if not dry_run else ""),
            border_style="green"
        ))

    except Exception as e:
        console.print(f"\n[bold red]❌ Pipeline Error:[/bold red] {e}")
        console.print(f"[dim red]{traceback.format_exc()}[/dim red]")
        pipeline_data["error"] = str(e)

    return pipeline_data


def main():
    parser = argparse.ArgumentParser(
        description="AI Content Automation Bot — YouTube Shorts"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run the full pipeline but skip actual platform uploads"
    )
    parser.add_argument(
        "--analytics",
        action="store_true",
        help="Only fetch and update analytics for existing videos"
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Show the analytics dashboard"
    )
    args = parser.parse_args()

    if args.analytics:
        print_banner()
        update_analytics_for_all_sessions()
        print_dashboard()
        return

    if args.dashboard:
        print_banner()
        print_dashboard()
        return

    run_pipeline(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
