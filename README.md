# Islamic Animation Studio — 100% Free Cloud & Standalone Automation

Runs **100% free in the cloud via GitHub Actions** every day at **6:40 PM → 7:00 PM IST sharp**—even when your PC is completely turned OFF and without opening Antigravity.

## Cloud Automation Setup (PC Can Be 100% Turned Off)
1. **Create a private GitHub repository** and push this folder (`git init`, `git add .`, `git commit -m "init"`, `git push`).
   *(Note: `.gitignore` keeps `.env`, `client_secrets.json`, `youtube_token.json`, and large temp videos out of Git.)*
2. **Do the 1-time YouTube OAuth on your PC once** (so `@TheIslamicAncients` stays authorized forever):
   - In Google Cloud Console (free), enable **YouTube Data API v3** → create a **Desktop app** OAuth Client ID → save as `config/client_secrets.json`.
   - Run once:
     ```powershell
     python scripts/youtube_upload.py --auth
     ```
     Sign in as `banskull.op@gmail.com` → `@TheIslamicAncients` (creates `config/youtube_token.json`).
3. **Add GitHub Repository Secrets** (`Repo → Settings → Secrets and variables → Actions`):
   - `GEMINI_API_KEY` (free at `aistudio.google.com/apikey`) **or** `GROQ_API_KEY` (free at `console.groq.com/keys`)
   - `YOUTUBE_CLIENT_SECRETS_JSON` — paste the full contents of `config/client_secrets.json`
   - `YOUTUBE_TOKEN_JSON` — paste the full contents of `config/youtube_token.json`
   - *(Optional)* `ELEVENLABS_API_KEY` — if omitted or out of free credits, falls back to **unlimited free `edge-tts` + warm EQ**.

Once pushed with those secrets, [.github/workflows/daily_video.yml](.github/workflows/daily_video.yml) runs automatically in GitHub's cloud every day at **13:10 UTC (6:40 PM IST)**, renders the video, and publishes **Public** to `@TheIslamicAncients` at **7:00 PM IST sharp**—with zero PC power or Antigravity needed. You can also test-trigger it anytime from GitHub → **Actions → Daily Islamic Animation Video → Run workflow**.
