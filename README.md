
---

## 📖 Table of Contents
- [🤖 Project Overview](#-project-overview)
- [📈 The Process](#-the-process)
- [🎤 Interview Ready](#-interview-ready)
- [⚡ Quick Start](#-quick-start)
- [🚀 Running the Bot](#-running-the-bot)
- [⚙️ Configuration Reference](#️-configuration-reference)

---

## 🤖 Project Overview
This is a fully autonomous short-form video pipeline that researches trends, writes scripts, generates AI voiceover, assembles vertical videos, and posts daily to **YouTube Shorts** — using only free and open-source tools.

---

## 📈 The Process
The bot follows a systematic 9-step automation workflow:
1. **Trend Research**: Scraping Reddit and YouTube for viral topics.
2. **Script Generation**: Creating high-engagement scripts using Gemini AI.
3. **Voice Synthesis**: Generating neural audio with Edge TTS.
4. **Visual Fetching**: Automated clip downloads from Pexels/Pixabay.
5. **Editing**: Multi-layer video assembly via MoviePy.
6. **SEO Optimization**: Generating titles/tags for maximum reach.
7. **Cloud Integration**: (Optional) Backing up to Google Drive.
8. **Automated Upload**: Hands-free posting to YouTube.
9. **Analytics Tracking**: Monitoring performance and views.

---

## 🎤 Interview Ready
Planning to showcase this project in an interview? We've got you covered! 
Check out the [**Interviewer Preparation Guide**](file:///c:/Users/abhay/OneDrive/Desktop/ai automation/INTERVIEW_PREP.md) for a deep dive into:
- System Architecture
- Technical Challenges & Solutions
- Potential Q&A
- Future Scalability Plans

---

## 🗂 Project Structure

```
ai automation/
├── run.py                    # Main pipeline orchestrator
├── scheduler.py              # Daily job scheduler
├── config.py                 # Configuration manager
├── requirements.txt          # Python dependencies
├── .env.example              # API key template
├── client_secret.json        # YouTube OAuth2 (you add this)
├── modules/
│   ├── trend_research.py     # Step 1: Reddit + YouTube trends
│   ├── script_generator.py   # Step 2: Gemini AI scriptwriting
│   ├── voice_generator.py    # Step 4: Edge TTS narration
│   ├── video_creator.py      # Step 5: Stock video + assembly
│   ├── metadata_generator.py # Step 6: SEO titles + hashtags
│   ├── storage_manager.py    # Step 7: Save + Google Drive
│   ├── youtube_uploader.py   # Step 8: YouTube API upload
│   └── analytics_tracker.py  # Step 9: Performance + hooks
├── assets/
│   ├── music/                # Add royalty-free .mp3 files here
│   └── fonts/                # Add Roboto-Bold.ttf here
└── output/                   # Auto-created: scripts, voice, videos
```

---

## ⚡ Quick Start

### 1. Install Dependencies

```powershell
cd "c:\Users\abhay\OneDrive\Desktop\ai automation"
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure API Keys

```powershell
copy .env.example .env
notepad .env
```

Fill in your API keys (each is free):

| Key | Where to Get |
|-----|-------------|
| `GEMINI_API_KEY` | [aistudio.google.com](https://aistudio.google.com/app/apikey) |
| `PEXELS_API_KEY` | [pexels.com/api](https://www.pexels.com/api/) |
| `PIXABAY_API_KEY` | [pixabay.com/api/docs](https://pixabay.com/api/docs/) |
| `REDDIT_CLIENT_ID` + `SECRET` | [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps) → "script" app |

### 3. YouTube OAuth2 Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project → Enable **YouTube Data API v3**
3. Create **OAuth 2.0 Desktop** credentials
4. Download as `client_secret.json` → place in project root
5. First run will open a browser for authorization (one-time)

### 4. Add Background Music (Optional)

Download 2–3 royalty-free tracks from [pixabay.com/music](https://pixabay.com/music/) and place them in `assets/music/` as `.mp3` files.

### 5. Verify Config

```powershell
python config.py
```

---

## 🚀 Running the Bot

### Full Pipeline (research → create → upload)
```powershell
python run.py
```

### Dry Run (no uploads, for testing)
```powershell
python run.py --dry-run
```

### View Analytics Dashboard
```powershell
python run.py --dashboard
```

### Update Analytics for All Videos
```powershell
python run.py --analytics
```

### Run Daily Scheduler (runs at configured time every day)
```powershell
python scheduler.py
```

### Start Scheduler + Run Immediately
```powershell
python scheduler.py --now
```

---

## 🔍 Test Individual Modules

```powershell
# 1. Trend Research
python modules/trend_research.py

# 2. Script Generator
python modules/script_generator.py

# 3. Voice Generator
python modules/voice_generator.py

# 4. Metadata Generator
python modules/metadata_generator.py

# 5. YouTube connection test
python modules/youtube_uploader.py

# 6. Storage log viewer
python modules/storage_manager.py

# 7. Full analytics
python modules/analytics_tracker.py
```

---

## ⚙️ Configuration Reference (`.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `TTS_VOICE` | `en-US-GuyNeural` | Edge TTS voice |
| `TTS_RATE` | `+10%` | Speech rate |
| `SCHEDULE_HOUR` | `9` | Daily post hour (IST) |
| `YOUTUBE_PRIVACY` | `public` | `public` / `unlisted` / `private` |
| `ENABLE_GDRIVE_BACKUP` | `false` | Upload to Google Drive |
| `NICHE_TOPICS` | AI, tech, money... | Comma-separated content niches |

---

## 🛡️ Best Practices

- **Copyright**: All stock videos from Pexels/Pixabay are CC0 licensed. Voice is generated. Scripts are original.
- **YouTube Quota**: Free tier = 10,000 units/day. Each upload uses ~1,600 units. That's 6 uploads/day max.
- **Quality**: Run `--dry-run` first to verify video quality before enabling uploads.
- **Rate Limits**: Pexels allows 200 requests/hour. Space out runs if needed.

---

## 📊 Output Folder Structure

```
output/
├── scripts/      # script_topic_timestamp.json + .txt
├── voice/        # voice_topic_timestamp.mp3 + .srt subtitles
├── videos/       # video_topic_timestamp.mp4 (final 9:16 video)
├── metadata/     # meta_topic_timestamp.json (titles, hashtags)
├── analytics/    # analytics.json + hook_report_date.txt
└── sessions.json # Master log of all runs + performance data
```

---

## 🧠 The 9-Step Pipeline

```
Trend Research → Script (Gemini) → Scene Structure →
Voice (Edge TTS) → Video Assembly (MoviePy) → Metadata (Gemini) →
Save Locally → Upload (YouTube API) → Analytics Loop
```
