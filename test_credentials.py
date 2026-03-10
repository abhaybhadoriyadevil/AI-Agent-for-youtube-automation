"""
test_credentials.py — Diagnostic tool to verify live credentials for all platforms.
Usage: python test_credentials.py
"""

import os
import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import config
from google import genai

console = Console()

async def test_gemini():
    console.print("[bold cyan]Testing Gemini API...[/bold cyan]")
    if not config.GEMINI_API_KEY:
        return False, "GEMINI_API_KEY not found in .env"
    try:
        client = genai.Client(api_key=config.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents="Say 'Connection Successful'"
        )
        return True, response.text.strip()
    except Exception as e:
        return False, str(e)



async def test_youtube():
    console.print("[bold cyan]Testing YouTube OAuth...[/bold cyan]")
    client_secrets = Path("client_secret.json")
    if not client_secrets.exists():
        return False, "client_secrets.json missing (required for YouTube)"
    
    # Check for existing token
    token_file = config.YOUTUBE_TOKEN_FILE
    if token_file.exists():
        return True, f"OAuth token found ({token_file.name})"
    else:
        return False, f"No OAuth token found. Run youtube_uploader.py manually once to authorize."

async def main():
    console.print(Panel("[bold yellow]Platform Credential Diagnostic Tool[/bold yellow]"))
    
    results = Table(title="Credential Status")
    results.add_column("Platform", style="cyan")
    results.add_column("Status", style="bold")
    results.add_column("Details", style="dim")

    # Gemini
    success, msg = await test_gemini()
    results.add_row("Gemini AI", "[green]PASS[/green]" if success else "[red]FAIL[/red]", msg[:100])

    # YouTube
    success, msg = await test_youtube()
    results.add_row("YouTube", "[green]PASS[/green]" if success else "[red]FAIL[/red]", msg[:100])

    console.print(results)
    
    if any("FAIL" in str(r) for r in results.columns[1].cells):
        console.print("\n[bold red]✖ Some diagnostics failed. Please check your .env and credential files.[/bold red]")
    else:
        console.print("\n[bold green]✔ All systems go! You are ready for live uploads.[/bold green]")

if __name__ == "__main__":
    asyncio.run(main())
