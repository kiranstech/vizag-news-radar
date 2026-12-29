# Vizag 30-Min News & Media Radar Agent

An autonomous AI agent that monitors **Visakhapatnam (Vizag)** news, source photos, video clips, and publicly indexed Instagram/X posts **every 30 minutes** — built for running an Instagram Vizag updates page from mobile.

## What it collects
- **News sites (English & Telugu):** *The Hindu* (Visakhapatnam & AP, with HD photos), *Deccan Chronicle*, *TV9 Telugu*, *NTV Telugu*, *Yo! Vizag*, Google News EN & Telugu RSS.
- **Source Videos:** YouTube Visakhapatnam/Vizag news clips & thumbnails.
- **Social Media (compliant, no login scraping):**
  - Publicly indexed **Instagram** & **X** posts mentioning Vizag.
  - Optional **official Meta Instagram Graph API** support for hashtag recent media when you add `IG_ACCESS_TOKEN` and `IG_USER_ID`.

## Run locally
```bash
python3 agent.py
```
Outputs:
- `data/updates.json` — deduplicated rolling feed (last 72 hours)
- `data/seen.json` — deduplication state
- `docs/index.html` — mobile-first live dashboard (dark/light mode, filters, copyable IG captions)

## Automate every 30 minutes (Free via GitHub Actions)
1. Push this folder to a GitHub repository.
2. Go to **Settings → Pages** and set Source to **Deploy from a branch → `main` / `/docs`**.
3. The included `.github/workflows/vizag-radar.yml` runs every 30 minutes (`*/30 * * * *`) and auto-updates your mobile dashboard.
4. *(Optional)* Add secrets under **Settings → Secrets and variables → Actions**:
   - `GEMINI_API_KEY` — enables Gemini AI Telugu→English summaries, virality scoring, and punchy Instagram hooks/captions.
   - `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` — pushes instant mobile alerts with photos/thumbnails & source links.
   - `IG_ACCESS_TOKEN` & `IG_USER_ID` — connects the official Meta Instagram Graph API for direct hashtag monitoring.

> **Note:** Always verify facts and credit original creators/reporters before reposting photos or videos on Instagram.
