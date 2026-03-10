"""
test_dry_run.py — Quick module-level test for AI Content Automation System
Tests each module individually without rendering video (fast — ~15 seconds).

Usage:
    python test_dry_run.py
"""

import sys
import os
from pathlib import Path

# Force UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

RESULTS = []

def check(name: str, fn):
    """Run a test function and record pass/fail."""
    try:
        result = fn()
        RESULTS.append((name, True, str(result)[:80] if result else "OK"))
        console.print(f"  [bold green]✓[/bold green] {name}")
        return result
    except Exception as e:
        RESULTS.append((name, False, str(e)[:100]))
        console.print(f"  [bold red]✗[/bold red] {name}: [dim red]{e}[/dim red]")
        return None


def main():
    console.print(Panel.fit(
        "[bold cyan]🧪 AI Content Bot — Module Test[/bold cyan]\n"
        "[dim]Fast validation (no video rendering)[/dim]",
        border_style="cyan"
    ))

    # ── 1. Import check ──────────────────────────────────────────────────────
    console.print("\n[bold]Step 1: Import Check[/bold]")

    import_ok = check("config import", lambda: __import__("config"))
    check("trend_research import", lambda: __import__("modules.trend_research", fromlist=["run_trend_research"]))
    check("script_generator import", lambda: __import__("modules.script_generator", fromlist=["run_script_generation"]))
    check("voice_generator import", lambda: __import__("modules.voice_generator", fromlist=["run_voice_generation"]))
    check("metadata_generator import", lambda: __import__("modules.metadata_generator", fromlist=["run_metadata_generation"]))
    check("storage_manager import", lambda: __import__("modules.storage_manager", fromlist=["run_storage"]))
    check("analytics_tracker import", lambda: __import__("modules.analytics_tracker", fromlist=["print_dashboard"]))

    # ── 2. Config validation ──────────────────────────────────────────────────
    console.print("\n[bold]Step 2: Config & API Keys[/bold]")
    import config

    def check_config():
        warnings = config.validate_config()
        if warnings:
            for w in warnings:
                console.print(f"    [yellow]⚠ {w}[/yellow]")
        return f"Gemini={'SET' if config.GEMINI_API_KEY else 'MISSING'}, Pexels={'SET' if config.PEXELS_API_KEY else 'MISSING'}"

    check("API key check", check_config)

    if not config.GEMINI_API_KEY:
        console.print("[bold red]\n❌ GEMINI_API_KEY is missing. Cannot proceed.[/bold red]")
        return

    # ── 3. Script Generation ──────────────────────────────────────────────────
    console.print("\n[bold]Step 3: Script Generation (Gemini)[/bold]")

    from modules.script_generator import run_script_generation
    test_trend = {
        "topic": "artificial intelligence replacing jobs",
        "hooks": [
            "99% of people don't know this about AI...",
            "AI is about to change everything about work.",
        ]
    }

    script_data = check("script generation", lambda: run_script_generation(test_trend))

    # ── 4. Voice Generation ───────────────────────────────────────────────────
    console.print("\n[bold]Step 4: Voice Generation (Edge TTS)[/bold]")

    voice_data = None
    if script_data:
        from modules.voice_generator import run_voice_generation
        voice_data = check("voice generation", lambda: run_voice_generation(script_data))

    # ── 5. Metadata Generation ────────────────────────────────────────────────
    console.print("\n[bold]Step 5: Metadata Generation (Gemini)[/bold]")

    if script_data:
        from modules.metadata_generator import run_metadata_generation
        check("metadata generation", lambda: run_metadata_generation(script_data).get("metadata", {}).get("best_title", ""))

    # ── 6. Skip video assembly (too slow for quick test) ──────────────────────
    console.print("\n[bold]Step 6: Video Assembly[/bold]")
    console.print("  [dim yellow]⏭ Skipped (use 'python run.py --dry-run' to test full video render)[/dim yellow]")
    RESULTS.append(("video assembly", True, "Skipped (run 'python run.py --dry-run')"))

    # ── Summary ───────────────────────────────────────────────────────────────
    console.print()
    table = Table(title="[bold]Test Results[/bold]", show_lines=True)
    table.add_column("Test", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Info", style="dim")

    passed = 0
    for name, ok, info in RESULTS:
        status = "[bold green]✓ PASS[/bold green]" if ok else "[bold red]✗ FAIL[/bold red]"
        table.add_row(name, status, info)
        if ok:
            passed += 1

    console.print(table)

    total = len(RESULTS)
    color = "green" if passed == total else "yellow"
    console.print(f"\n[bold {color}]{passed}/{total} tests passed[/bold {color}]")

    if passed == total:
        console.print("\n[bold green]✅ All checks passed! Run 'python run.py --dry-run' for a full video render test.[/bold green]")
    else:
        console.print("\n[bold yellow]⚠ Some checks failed. Fix the errors above, then re-run.[/bold yellow]")


if __name__ == "__main__":
    main()
