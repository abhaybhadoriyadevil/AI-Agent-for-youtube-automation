"""
modules/cleanup_manager.py — Deletes generated assets to save disk space.
"""

import sys
from pathlib import Path
from rich.console import Console

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()

def cleanup_session_assets(pipeline_data: dict) -> None:
    """Delete script, voice, video, and metadata files associated with a successful upload."""
    if not config.ENABLE_AUTO_CLEANUP:
        return

    console.print("\n[bold cyan]🗑️ Step 10: Auto-Cleanup[/bold cyan]")
    deleted_count = 0

    # Paths to clean
    paths_to_delete = [
        pipeline_data.get("_script_path"),
        pipeline_data.get("audio_path"),
        pipeline_data.get("video_path"),
        pipeline_data.get("_meta_path")
    ]

    for p in paths_to_delete:
        if p:
            try:
                target_path = Path(p)
                if target_path.exists() and target_path.is_file():
                    target_path.unlink()
                    console.print(f"[dim]  Deleted: {target_path.name}[/dim]")
                    deleted_count += 1
            except Exception as e:
                console.print(f"[dim red]  Failed to delete {p}: {e}[/dim red]")

    if deleted_count > 0:
        console.print(f"[green]✓ Cleaned up {deleted_count} generated files to save space.[/green]")
    else:
        console.print("[dim]  No files needed cleanup.[/dim]")
