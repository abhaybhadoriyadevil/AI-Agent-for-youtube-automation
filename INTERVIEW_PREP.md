# 🎤 Interview Preparation: AI Content Automation System

This document provides a detailed breakdown of the project's workflow, technical architecture, and potential interview questions to help you showcase your expertise.

---

## 🔄 Project Workflow: The 9-Step Pipeline

The system is designed as a modular, asynchronous pipeline that transforms a trending topic into a fully edited video with zero manual intervention.

1.  **Trend Research**: Scrapes Reddit (top subreddits) and YouTube (trending tags) to identify high-engagement topics.
2.  **Script Generation**: Uses **Google Gemini AI** to write a viral-style script (hook, body, call-to-action) tailored for the identified topic.
3.  **Scene Structure**: The script is parsed into logical scenes, and keywords are extracted for visual asset fetching.
4.  **Voice Generation**: Uses **Microsoft Edge TTS** (Neural) to generate high-quality, human-like narration.
5.  **Visual Asset Fetching**: Queries **Pexels** and **Pixabay** APIs to download CC0-licensed stock footage matching the scene keywords.
6.  **Video Assembly**: Uses **MoviePy** to layer the voiceover, background music, stock clips, and auto-generated subtitles into a 9:16 vertical video.
7.  **Metadata Generation**: Gemini AI generates SEO-optimized titles, descriptions, and hashtags.
8.  **Automated Upload**: Uses the **YouTube Data API v3** to upload the video as a "Short" and (optionally) syncs it to Instagram.
9.  **Analytics & Cleanup**: Tracks video performance and automatically cleans up temporary files to save disk space.

---

## ❓ Potential Interview Questions & Answers

### 1. Technical Architecture
**Q: Why did you choose a modular architecture for this project?**
**A:** Modularity allows for easier debugging and scalability. For example, if I wanted to switch from Gemini to GPT-4, I only need to modify `script_generator.py` without touching the video editing or uploading logic. It also makes the system more robust, as individual steps can be tested in isolation.

**Q: How do you handle API rate limits and quotas (e.g., YouTube's 10,000 unit limit)?**
**A:** I implemented a quota-aware logic. Since a YouTube upload costs ~1,600 units, the system is configured to limit daily uploads. I also use caching for scripts and assets to avoid redundant API calls if a previous run failed or was interrupted.

---

### 2. Problem Solving
**Q: What was the biggest challenge you faced during development?**
**A:** Handling the "Quota Exhausted" errors from the Gemini API was a major hurdle. I solved this by implementing a **robust fallback mechanism** that uses cached scripts from previous successful runs, ensuring the pipeline continues to function even when the API is down.

**Q: How do you ensure the video quality and relevance of stock footage?**
**A:** I use Gemini to extract specific "visual keywords" from each scene. These keywords are used to query multiple APIs (Pexels, Pixabay). If one API fails to return a relevant clip, the system falls back to the next, ensuring we always have high-quality visuals.

---

### 3. Scaling & Future Scope
**Q: How would you scale this to manage 100+ YouTube channels?**
**A:** I would move the local file storage to a cloud solution like AWS S3 and replace the local Python scheduler with a distributed task queue like **Celery** with **Redis**. This would allow multiple "workers" to generate and upload videos in parallel.

**Q: How do you track the success of the generated content?**
**A:** I built an `analytics_tracker.py` module that uses the YouTube API to fetch views, likes, and comments. This data is stored in `sessions.json`, allowing the system to eventually "learn" which topics perform best and prioritize them in future research cycles.

---

## 🛠 Tech Stack
- **Language**: Python 3.10+
- **AI/LLM**: Google Gemini API
- **Video Editing**: MoviePy, FFmpeg
- **APIs**: YouTube Data v3, Reddit PRAW, Pexels, Pixabay
- **TTS**: Microsoft Edge TTS
- **Automation**: Playwright (for trend research), Python-Schedule
