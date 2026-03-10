"""
scheduler.py — Daily Automated Job Scheduler
Uses APScheduler to run the full content pipeline at a configured time daily.
Usage:
    python scheduler.py          # Start the scheduler (runs indefinitely)
    python scheduler.py --now    # Run the pipeline immediately, then schedule
"""

import argparse
import sys
import logging
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from rich.console import Console
from rich.panel import Panel

sys.path.insert(0, str(Path(__file__).parent))
import config
from run import run_pipeline

# Setup logging
log_file = config.VIDEOS_DIR.parent / "scheduler.log"
logging.basicConfig(
    filename=str(log_file),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

console = Console()


def scheduled_job():
    """The daily job that runs the full content pipeline."""
    logging.info("Scheduler triggered")
    try:
        result = run_pipeline(dry_run=False)
        if result.get("error"):
            console.print(f"[red]Job completed with error: {result['error']}[/red]")
            logging.error(f"Job failed: {result['error']}")
        else:
            console.print(f"[green]✓ Scheduled job completed successfully![/green]")
            logging.info("Job completed successfully")
    except Exception as e:
        console.print(f"[bold red]Scheduler job crashed: {e}[/bold red]")
        logging.critical(f"Scheduler crash: {e}", exc_info=True)


def main():
    parser = argparse.ArgumentParser(description="AI Content Bot Scheduler")
    parser.add_argument("--now", action="store_true", help="Run pipeline immediately, then continue scheduling")
    parser.add_argument("--dry-run", action="store_true", help="Run in dry-run mode (no uploads)")
    args = parser.parse_args()

    scheduler = BlockingScheduler(timezone="Asia/Kolkata")

    # Schedule daily at configured time
    trigger = CronTrigger(
        hour=config.SCHEDULE_HOUR,
        minute=config.SCHEDULE_MINUTE,
        timezone="Asia/Kolkata"
    )
    scheduler.add_job(
        scheduled_job,
        trigger=trigger,
        id="daily_content_job",
        name="Daily Content Production",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600 # Run if PC wakes up within an hour of scheduled time
    )

    # Show next run info
    next_run = None
    try:
        jobs = scheduler.get_jobs()
        if jobs:
            # APScheduler 3.x uses .next_run_time
            next_run = getattr(jobs[0], 'next_run_time', None)
            if not next_run and hasattr(jobs[0], '_get_run_times'):
                # Fallback for newer alpha versions/specific configs
                run_times = jobs[0]._get_run_times(datetime.now(scheduler.timezone))
                next_run = run_times[0] if run_times else None
    except Exception:
        next_run = None

    console.print(Panel.fit(
        f"[bold cyan]🤖 AI Content Bot Scheduler[/bold cyan]\n\n"
        f"[cyan]Daily post time:[/cyan] {config.SCHEDULE_HOUR:02d}:{config.SCHEDULE_MINUTE:02d} IST\n"
        f"[cyan]Next run:[/cyan]       {next_run.strftime('%Y-%m-%d %H:%M') if next_run else 'Pending...'}\n\n"
        f"[dim]Press Ctrl+C to stop the scheduler[/dim]",
        border_style="cyan"
    ))

    # Optionally run immediately
    if args.now:
        console.print("[yellow]Running pipeline immediately (--now flag)...[/yellow]\n")
        run_pipeline(dry_run=args.dry_run)

    try:
        scheduler.start()
    except KeyboardInterrupt:
        console.print("\n[yellow]Scheduler stopped by user.[/yellow]")
        scheduler.shutdown()


if __name__ == "__main__":
    main()
