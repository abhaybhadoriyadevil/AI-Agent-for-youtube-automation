"""
modules/trend_research.py — Step 1: Trend Research
Fetches trending topics using Gemini AI suggestions + YouTube trending feed.
No Reddit or PRAW required.
"""

import json
import random
import re
import sys
from datetime import datetime

from rich.console import Console

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent))
import config

console = Console()


def _clean_title(title: str) -> str:
    """Remove special chars, trim whitespace."""
    return re.sub(r"[^\w\s,'-]", "", title).strip()


def fetch_youtube_trends() -> list[dict]:
    """Try to fetch YouTube trending titles using yt-dlp."""
    try:
        import yt_dlp
        ydl_opts = {
            "quiet": True,
            "skip_download": True,
            "extract_flat": True,
            "playlist_items": "1-10",
            "socket_timeout": 5, # Low timeout to avoid hangs
        }
        # Multiple URL attempts for YouTube trending
        trend_urls = [
            "https://www.youtube.com/feed/trending?bp=4gINGgt5dGRfdHJlbmRpbmc%3D",
            "https://www.youtube.com/playlist?list=PLbpi6ZahtOH6Ar_3GPy3workdC5vNk-aS",  # Popular on YouTube
        ]
        results = []
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            for url in trend_urls:
                try:
                    info = ydl.extract_info(url, download=False)
                    if info and "entries" in info:
                        for entry in (info["entries"] or []):
                            if entry and entry.get("title"):
                                results.append({
                                    "source": "youtube_trending",
                                    "title": _clean_title(entry.get("title", "")),
                                    "views": entry.get("view_count", 0),
                                })
                        if results:
                            break  # Stop if first URL worked
                except Exception:
                    continue

        if results:
            console.print(f"[green]✓ Fetched {len(results)} YouTube trends[/green]")
        else:
            console.print("[dim yellow]  YouTube trending not available — using Gemini suggestions[/dim yellow]")
        return results[:15]
    except Exception as e:
        console.print(f"[dim yellow]  YouTube trend fetch skipped: {e}[/dim yellow]")
        return []


def get_gemini_topic_suggestions(niche_topics: list[str], past_topics: list[str] = None) -> list[dict]:
    """Use Gemini to generate trending viral topic ideas based on configured niches, avoiding past topics."""
    if not config.GEMINI_API_KEY:
        return []
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=config.GEMINI_API_KEY)

        niches = ", ".join(niche_topics[:6])
        past_topics_str = ""
        if past_topics:
            past_topics_str = f"CRITICAL: Do NOT suggest any of these previously covered topics: {', '.join(past_topics[:20])}\n"

        prompt = f"""You are a viral content strategist. Generate 8 highly specific, trending topic ideas for short-form video content (YouTube Shorts) in these niches: {niches}.

{past_topics_str}Each topic should be:
- Specific and timely (not generic)
- Curiosity-inducing, shocking, or emotionally compelling
- 5–12 words long

OUTPUT FORMAT (strict JSON array only, no markdown):
[
  {{"title": "topic idea 1", "niche": "niche it belongs to"}},
  {{"title": "topic idea 2", "niche": "niche it belongs to"}}
]"""

        response = client.models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.9,
                max_output_tokens=512,
                response_mime_type="application/json",
            )
        )
        raw = response.text.strip().lstrip("```json").rstrip("```").strip()
        topics = json.loads(raw)
        results = [
            {"source": "gemini_suggestions", "title": t.get("title", ""), "score": 1000}
            for t in (topics if isinstance(topics, list) else [])
            if t.get("title")
        ]
        console.print(f"[green]✓ Gemini suggested {len(results)} viral topics[/green]")
        return results
    except Exception as e:
        console.print(f"[dim yellow]  Gemini topic suggestion skipped: {e}[/dim yellow]")
        return []


def extract_hooks_from_trends(trends: list[dict]) -> list[str]:
    """Extract viral hook patterns from trending titles."""
    hooks = []
    patterns = [
        r"^\d+\s+\w+",
        r"Why .+",
        r"How .+",
        r".+\?\s*$",
        r"The truth about .+",
        r"Nobody talks about .+",
        r"This .+ will change .+",
    ]
    for trend in trends:
        title = trend.get("title", "")
        for pat in patterns:
            if re.search(pat, title, re.IGNORECASE):
                hooks.append(title)
                break
    return list(set(hooks))


def pick_topic(trends: list[dict], past_topics: list[str]) -> dict:
    """Pick the best topic from trends, preferring niche-matching ones and avoiding past topics."""
    niche_kws = [kw.lower() for niche in config.NICHE_TOPICS for kw in niche.split()]
    past_kws = set([kw.lower() for pt in past_topics for kw in pt.split() if len(kw) > 3])
    
    scored = []
    for t in trends:
        title_lower = t.get("title", "").lower()
        
        # Check if it's too similar to a past topic
        is_duplicate = False
        for pt in past_topics:
            if pt.lower() in title_lower or title_lower in pt.lower():
                is_duplicate = True
                break
        
        if is_duplicate:
            continue
            
        base_score = t.get("score", t.get("views", 0))
        niche_match = sum(1 for kw in niche_kws if kw in title_lower)
        
        # Penalize if it shares too many main keywords with past topics
        overlap_penalty = sum(1 for kw in title_lower.split() if kw in past_kws and len(kw) > 3) * 100
        
        scored.append((t, base_score + (niche_match * 500) - overlap_penalty))
        
    scored.sort(key=lambda x: x[1], reverse=True)
    if scored:
        return scored[0][0]
        
    # Fallback to a random niche if all trends are filtered out
    available_niches = [n for n in config.NICHE_TOPICS if n not in past_topics]
    fallback_niche = random.choice(available_niches) if available_niches else random.choice(config.NICHE_TOPICS)
    return {"source": "fallback", "title": fallback_niche, "score": 0}


def run_trend_research() -> dict:
    """
    Main entry point. Returns:
    {
        "topic": str,
        "hooks": [str, ...],
        "raw_trends": [...],
        "timestamp": str
    }
    """
    from modules.storage_manager import get_past_topics
    
    console.print("\n[bold cyan]🔍 Step 1: Trend Research[/bold cyan]")
    console.print("[dim]  Sources: Gemini AI Suggestions + YouTube Trending[/dim]")

    past_topics = get_past_topics()
    if past_topics:
        console.print(f"[dim]  Avoiding {len(past_topics)} previously covered topics[/dim]")

    # Gemini first (most relevant), YouTube second
    gemini_topics = get_gemini_topic_suggestions(config.NICHE_TOPICS, past_topics=past_topics)
    youtube_trends = fetch_youtube_trends()
    all_trends = gemini_topics + youtube_trends

    if not all_trends:
        console.print("[yellow]No trends fetched — using built-in niche fallback[/yellow]")
        available_niches = [n for n in config.NICHE_TOPICS if n not in past_topics]
        topic = random.choice(available_niches) if available_niches else random.choice(config.NICHE_TOPICS)
        hooks = [p.format(topic=topic) for p in random.sample(config.HOOK_PATTERNS, 3)]
        return {
            "topic": topic,
            "hooks": hooks,
            "raw_trends": [],
            "timestamp": datetime.now().isoformat(),
        }

    chosen = pick_topic(all_trends, past_topics=past_topics)
    hooks = extract_hooks_from_trends(all_trends)
    template_hooks = [p.format(topic=chosen["title"]) for p in random.sample(config.HOOK_PATTERNS, 3)]
    all_hooks = list(set(hooks + template_hooks))[:10]

    console.print(f"[bold green]✓ Topic Selected:[/bold green] {chosen['title']}")
    console.print(f"[dim]Source: {chosen.get('source', 'unknown')} | Hooks: {len(all_hooks)}[/dim]")

    return {
        "topic": chosen["title"],
        "hooks": all_hooks,
        "raw_trends": all_trends[:10],
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    result = run_trend_research()
    console.print("\n[bold]Topic:[/bold]", result["topic"])
    console.print("[bold]Hooks:[/bold]")
    for h in result["hooks"][:3]:
        console.print(f"  - {h}")
