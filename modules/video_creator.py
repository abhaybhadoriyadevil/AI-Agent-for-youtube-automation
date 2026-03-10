"""
modules/video_creator.py — Step 5: Video Creation
Fetches stock videos from Pexels/Pixabay and assembles final vertical video
with voice narration, subtitles, and background music using MoviePy.
"""

import os
import random
import re
import sys
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from moviepy import (
    AudioFileClip,
    ColorClip,
    CompositeAudioClip,
    CompositeVideoClip,
    ImageClip,
    TextClip,
    VideoFileClip,
    concatenate_videoclips,
    concatenate_audioclips,
)
from moviepy.video.fx import CrossFadeIn, Resize

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

sys.path.insert(0, str(Path(__file__).parent.parent))
import config

console = Console()

# ─── Stock Video Fetching ──────────────────────────────────────────────────────

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    reraise=False
)
def fetch_pexels_video(keywords: list[str], duration_target: int = 5) -> Optional[str]:
    """Download a stock video from Pexels API matching the keywords."""
    if not config.PEXELS_API_KEY:
        return None
    query = " ".join(keywords[:2])
    url = "https://api.pexels.com/videos/search"
    headers = {"Authorization": config.PEXELS_API_KEY}
    params = {"query": query, "orientation": "portrait", "size": "medium", "per_page": 15}
    try:
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        videos = resp.json().get("videos", [])
        if not videos:
            # Fallback: remove orientation constraint if nothing found
            params.pop("orientation")
            resp = requests.get(url, headers=headers, params=params, timeout=15)
            videos = resp.json().get("videos", [])
            if not videos:
                return None
        # Pick a video close to target duration
        filtered = [v for v in videos if abs(v.get("duration", 0) - duration_target) < 10]
        video = filtered[0] if filtered else videos[0]
        # Get best quality video file (HD preferred)
        files = sorted(video.get("video_files", []),
                       key=lambda f: f.get("width", 0), reverse=True)
        portrait_files = [f for f in files if f.get("width", 0) <= 1920]
        if not portrait_files:
            portrait_files = files
        download_url = portrait_files[0]["link"]
        # Download to temp dir
        local_path = config.VIDEOS_DIR / f"stock_{random.randint(1000,9999)}.mp4"
        r = requests.get(download_url, stream=True, timeout=60)
        with open(local_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
        console.print(f"[dim]  Downloaded Pexels video: {local_path.name}[/dim]")
        return str(local_path)
    except Exception as e:
        console.print(f"[dim red]  Pexels error for '{query}': {e}[/dim red]")
        return None


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    reraise=False
)
def fetch_pixabay_video(keywords: list[str]) -> Optional[str]:
    """Fallback: download stock video from Pixabay API."""
    if not config.PIXABAY_API_KEY:
        return None
    query = "+".join(keywords[:2])
    url = "https://pixabay.com/api/videos/"
    params = {
        "key": config.PIXABAY_API_KEY,
        "q": query,
        "video_type": "film",
        "orientation": "vertical",
        "per_page": 10,
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        if not hits:
            return None
        # Prefer medium quality
        video = hits[0]
        videos_dict = video.get("videos", {})
        medium = videos_dict.get("medium", {})
        download_url = medium.get("url") or videos_dict.get("small", {}).get("url")
        if not download_url:
            return None
        local_path = config.VIDEOS_DIR / f"stock_px_{random.randint(1000,9999)}.mp4"
        r = requests.get(download_url, stream=True, timeout=60)
        with open(local_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
        console.print(f"[dim]  Downloaded Pixabay video: {local_path.name}[/dim]")
        return str(local_path)
    except Exception as e:
        console.print(f"[dim red]  Pixabay error for '{query}': {e}[/dim red]")
        return None


def create_colored_background(duration: float, color: tuple = (10, 10, 30)) -> VideoFileClip:
    """Create a solid color background as fallback when no stock video found."""
    return ColorClip(
        size=(config.VIDEO_WIDTH, config.VIDEO_HEIGHT),
        color=color,
        duration=duration
    )


# ─── Video Processing ──────────────────────────────────────────────────────────

def apply_dynamic_zoom(clip: VideoFileClip, zoom_ratio: float = 0.04) -> VideoFileClip:
    """Apply a subtle zoom-in effect to the clip over its duration."""
    w, h = clip.size
    def zoom(t):
        # Linearly increase zoom percentage from 1.0 to 1.0 + zoom_ratio
        return 1.0 + (zoom_ratio * (t / clip.duration))
        
    return clip.with_effects([Resize(zoom)])


def crop_to_vertical(clip: VideoFileClip) -> VideoFileClip:
    """Crop and resize clip to 9:16 vertical format (1080x1920).
    If clip is horizontal, scales to fill width and applies blur padding or crops height.
    """
    target_w, target_h = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    curr_w, curr_h = clip.size
    
    # Check if clip is strongly horizontal (aspect ratio > 1.2)
    is_horizontal = (curr_w / curr_h) > 1.2
    
    if is_horizontal:
        # Scale to fill width, then blurred background or aggressive crop
        scale = target_w / curr_w
        new_w = target_w
        new_h = int(curr_h * scale)
        clip = clip.resized(width=new_w, height=new_h)
        
        # Create blurred background from the same clip
        bg = clip.resized(height=target_h).with_effects([Resize(height=target_h)])
        # In MoviePy 2.0, cropping can be used for the center
        # For simplicity, we just crop the height if it fits, else we composite
        # But for vertical, we usually want to FILL the screen.
        # Let's scale to fill HEIGHT as default, then crop sides.
        scale_h = target_h / curr_h
        new_w_h = int(curr_w * scale_h)
        clip_h = clip.resized(height=target_h)
        
        # Center crop the wide clip
        x_center = new_w_h // 2
        return clip_h.cropped(
            x1=max(0, x_center - target_w // 2),
            y1=0,
            x2=min(new_w_h, x_center + target_w // 2),
            y2=target_h
        )
    else:
        # Already vertical or square-ish, standard fill-height and crop-width
        scale = target_h / curr_h
        new_w = int(curr_w * scale)
        new_h = target_h
        clip = clip.resized(height=new_h)
        
        x_center = new_w // 2
        return clip.cropped(
            x1=max(0, x_center - target_w // 2),
            y1=0,
            x2=min(new_w, x_center + target_w // 2),
            y2=target_h
        )


def make_subtitle_clip(text: str, duration: float, start_time: float,
                         fontsize: int = 70) -> CompositeVideoClip:
    """Create a styled subtitle text overlay with a dark background for readability."""
    wrapped = "\n".join(textwrap.wrap(text.upper(), width=18))
    font_path = config.SUBTITLE_FONT
    if not Path(font_path).exists():
        font_path = "Arial-Bold"

    try:
        txt = TextClip(
            text=wrapped,
            font_size=fontsize,
            font=font_path,
            color="yellow", # Viral subtitle color
            stroke_color="black",
            stroke_width=2,
            method="caption",
            size=(config.VIDEO_WIDTH - 150, None),
            text_align="center",
        )
    except Exception:
        txt = TextClip(
            text=wrapped,
            font_size=fontsize,
            color="yellow",
            stroke_color="black",
            stroke_width=2,
            method="caption",
            size=(config.VIDEO_WIDTH - 150, None),
            text_align="center",
        )

    # Create a semi-transparent background for the text
    bg_w = txt.size[0] + 40
    bg_h = txt.size[1] + 20
    bg = ColorClip(size=(bg_w, bg_h), color=(0, 0, 0), duration=duration).with_opacity(0.4)
    
    # Composite text over background
    combined = CompositeVideoClip([bg, txt.with_position("center")])
    combined = combined.with_position(("center", config.VIDEO_HEIGHT - txt.size[1] - 250))
    combined = combined.with_duration(duration).with_start(start_time)
    
    # Add pop-in effect
    combined = combined.with_effects([CrossFadeIn(0.1)])
    
    return combined


def make_branding_overlay(duration: float) -> TextClip:
    """Create a watermark overlay with the social handle."""
    if not config.WATERMARK_TEXT:
        return None
    try:
        wm = TextClip(
            text=config.WATERMARK_TEXT,
            font_size=35,
            color="white",
            method="label",
        ).with_opacity(0.5)
        wm = wm.with_position(("center", 100)).with_duration(duration)
        return wm
    except Exception:
        return None


def get_background_music() -> Optional[AudioFileClip]:
    """Load or download royalty-free background music."""
    music_files = list(config.MUSIC_DIR.glob("*.mp3")) + list(config.MUSIC_DIR.glob("*.wav"))
    
    # If no music, try fetching from API
    if not music_files:
        console.print("[dim yellow]  Local music library empty, attempting to fetch from Pixabay...[/dim yellow]")
        from modules.asset_fetcher import download_pixabay_music
        new_track = download_pixabay_music()
        if new_track:
            music_files = [Path(new_track)]

    if not music_files:
        console.print("[dim yellow]  No background music available — skipping[/dim yellow]")
        return None
        
    chosen = random.choice(music_files)
    try:
        music = AudioFileClip(str(chosen))
        console.print(f"[dim]  Background music: {chosen.name}[/dim]")
        return music
    except Exception as e:
        console.print(f"[dim red]  Music load error: {e}[/dim red]")
        return None


# ─── Main Assembler ────────────────────────────────────────────────────────────

def assemble_video(script_data: dict, voice_data: dict) -> str:
    """
    Main function: fetch stock clips per scene, assemble full video.
    Returns path to final output video.
    """
    console.print(f"\n[bold cyan]🎬 Step 5: Assembling Video[/bold cyan]")

    scenes = script_data.get("scenes", [])
    audio_path = voice_data.get("audio_path")
    audio_duration = voice_data.get("duration_estimate_s", 40)

    if not scenes:
        raise ValueError("No scenes found in script_data")

    # Calculate per-scene duration
    total_declared = sum(s.get("duration_seconds", 5) for s in scenes)
    duration_scale = audio_duration / total_declared if total_declared > 0 else 1.0

    scene_clips = []
    subtitle_clips = []
    current_time = 0.0
    downloaded_paths = []

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  transient=True, console=console) as progress:
        task = progress.add_task("Fetching stock videos...", total=len(scenes))

        for scene in scenes:
            scene_duration = scene.get("duration_seconds", 5) * duration_scale
            keywords = scene.get("stock_keywords", ["technology", "future"])
            subtitle = scene.get("subtitle_text", scene.get("narration", "")[:50])

            # Try Pexels → Pixabay → color fallback
            stock_path = fetch_pexels_video(keywords, int(scene_duration))
            if not stock_path:
                stock_path = fetch_pixabay_video(keywords)

            if stock_path:
                downloaded_paths.append(stock_path)
                try:
                    clip = VideoFileClip(stock_path, audio=False)
                    clip = crop_to_vertical(clip)
                    # Loop or trim to scene duration
                    if clip.duration < scene_duration:
                        loops = int(scene_duration / clip.duration) + 1
                        clip = concatenate_videoclips([clip] * loops).subclipped(0, scene_duration)
                    else:
                        clip = clip.subclipped(0, scene_duration)
                    
                    # Apply dynamic zoom to make clips feel "premium"
                    clip = apply_dynamic_zoom(clip)
                    
                except Exception as e:
                    console.print(f"[dim red]  Clip load error, using fallback: {e}[/dim red]")
                    clip = create_colored_background(scene_duration)
            else:
                clip = create_colored_background(scene_duration)

            clip = clip.with_fps(config.VIDEO_FPS)
            
            # Apply crossfade if transitions are enabled
            if config.ENABLE_TRANSITIONS and len(scene_clips) > 0:
                clip = clip.with_effects([CrossFadeIn(config.CROSSFADE_DURATION)])
                
            scene_clips.append(clip)

            # Create subtitle overlay
            if subtitle:
                sub_clip = make_subtitle_clip(subtitle, scene_duration, current_time)
                subtitle_clips.append(sub_clip)

            current_time += scene_duration
            progress.advance(task)

    # ── Concatenate scenes ──────────────────────────────────────────────────
    console.print("[dim]  Concatenating scenes...[/dim]")
    padding = -config.CROSSFADE_DURATION if config.ENABLE_TRANSITIONS else 0
    base_video = concatenate_videoclips(scene_clips, method="compose", padding=padding)

    # ── Add overlays (subtitles & watermark) ────────────────────────────────
    all_layers = [base_video]
    
    if subtitle_clips:
        all_layers.extend(subtitle_clips)
        
    branding = make_branding_overlay(base_video.duration)
    if branding:
        all_layers.append(branding)
        
    final_video = CompositeVideoClip(all_layers, size=(config.VIDEO_WIDTH, config.VIDEO_HEIGHT))

    # ── Add voice narration ─────────────────────────────────────────────────
    if audio_path and Path(audio_path).exists():
        voice_audio = AudioFileClip(audio_path)
        # Trim voice to video duration
        if voice_audio.duration > final_video.duration:
            voice_audio = voice_audio.subclipped(0, final_video.duration)

        # Mix with background music (low volume)
        bg_music = get_background_music()
        if bg_music:
            # Loop or trim music
            if bg_music.duration < final_video.duration:
                loops = int(final_video.duration / bg_music.duration) + 1
                bg_music = concatenate_audioclips([bg_music] * loops)
            bg_music = bg_music.subclipped(0, final_video.duration).with_volume_scaled(0.12)
            mixed_audio = CompositeAudioClip([voice_audio, bg_music])
        else:
            mixed_audio = voice_audio

        final_video = final_video.with_audio(mixed_audio)

    # ── Export ──────────────────────────────────────────────────────────────
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    topic = script_data.get("_topic", "video")
    safe_topic = "".join(c if c.isalnum() else "_" for c in topic[:25])
    output_path = config.VIDEOS_DIR / f"video_{safe_topic}_{timestamp}.mp4"

    console.print(f"[dim]  Rendering final video → {output_path.name}[/dim]")
    final_video.write_videofile(
        str(output_path),
        fps=config.VIDEO_FPS,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(config.VIDEOS_DIR / "temp_audio.m4a"),
        remove_temp=True,
        logger=None,
    )

    # Clean up scene clips
    for clip in scene_clips:
        try:
            clip.close()
        except Exception:
            pass

    # Clean up downloaded stock clips
    for path in downloaded_paths:
        try:
            os.remove(path)
        except Exception:
            pass

    console.print(f"[bold green]✓ Video ready:[/bold green] {output_path.name}")
    return str(output_path)


def run_video_creation(script_data: dict, voice_data: dict) -> dict:
    """Main entry point. Returns merged dict with video_path added."""
    video_path = assemble_video(script_data, voice_data)
    return {**script_data, **voice_data, "video_path": video_path}


if __name__ == "__main__":
    # Standalone test (requires valid script and voice data)
    test_script = {
        "_topic": "artificial_intelligence",
        "scenes": [
            {
                "scene_number": 1,
                "duration_seconds": 5,
                "narration": "AI is replacing jobs faster than ever.",
                "subtitle_text": "AI is replacing jobs",
                "stock_keywords": ["artificial intelligence", "technology", "futuristic"],
            },
            {
                "scene_number": 2,
                "duration_seconds": 8,
                "narration": "But here's the secret no one tells you.",
                "subtitle_text": "The secret they hide from you",
                "stock_keywords": ["digital data", "computer screen", "coding"],
            },
        ]
    }
    test_voice = {
        "audio_path": "",  # set to a valid .mp3 path for full test
        "duration_estimate_s": 13,
    }
    console.print("[yellow]Note: Full test requires valid audio file and API keys.[/yellow]")
