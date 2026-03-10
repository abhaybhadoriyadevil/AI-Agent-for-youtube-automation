
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import config
from modules.youtube_uploader import run_youtube_upload


video_path = "output/videos/video_life_hacks_20260227_100803.mp4"

pipeline_data = {
    "video_path": video_path,
    "metadata": {
        "title": "Make Money While You Sleep 💰 | Passive Income Secret",
        "description": "Stop trading your time for pennies. Learn the secret of the wealthy and build systems that work for you 24/7. Follow for the daily blueprint on financial freedom! #passiveincome #wealth #success",
        "tags": ["passiveincome", "financialfreedom", "wealth", "entrepreneur", "success"],
        "hashtags": "#passiveincome #wealth #success #entrepreneur #financialfreedom"
    },
    "script": {
        "full_script": "Make Money While You Sleep...",
    }
}

print(f"🚀 Starting FINAL UPLOAD for: {video_path}")

try:
    print("\n[1/1] Uploading to YouTube...")
    run_youtube_upload(pipeline_data)
    print("✓ YouTube Done!")
except Exception as e:
    print(f"✗ YouTube Error: {e}")


print("\n✨ ALL DONE! Check your channels.")
