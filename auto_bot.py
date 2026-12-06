"""100% Free Standalone Automation (supports both direct YouTube API and GitHub Release + RSS -> Zapier)."""

import argparse
import datetime
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from env_loader import load_env


def wait_until_hhmm(target_hhmm: str):
    """Wait cleanly until today's target HH:MM local time (e.g. 19:00) before publishing."""
    hh, mm = map(int, target_hhmm.split(":"))
    now = datetime.datetime.now()
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if now >= target:
        return
    secs = (target - now).total_seconds()
    print(f"Video ready! Waiting {secs:.0f}s until {target_hhmm} sharp...", flush=True)
    time.sleep(secs)


def run(cmd: list[str]):
    print(">>", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def main():
    load_env(ROOT)
    parser = argparse.ArgumentParser(description="100% Free Standalone Islamic Animation Auto-Bot")
    parser.add_argument("--minutes", type=int, default=6, help="Target video duration in minutes")
    parser.add_argument("--workers", type=int, default=min(6, max(2, (os.cpu_count() or 4) - 2)))
    parser.add_argument("--no-upload", action="store_true", help="Render video & thumbnail without uploading")
    parser.add_argument("--publish-rss", action="store_true", help="Publish to GitHub Release + feed.xml for Zapier RSS->YouTube")
    parser.add_argument("--skip-script", action="store_true", help="Reuse existing project/script.txt and storyboard.json")
    parser.add_argument("--wait-until", type=str, default=None, help="Wait until HH:MM local time (e.g. 19:00) before publishing")
    args = parser.parse_args()

    py = sys.executable
    out_mp4 = ROOT / "output" / "latest_16x9.mp4"
    out_thumb = ROOT / "output" / "latest_thumbnail_youtube.jpg"

    # 1. Source Check (Quran + 4 Famous Hadith Books) + Non-Prophet Script + Per-Line Storyboard
    if not args.skip_script:
        run([py, "-c", f"import sys; sys.path.insert(0, r'{ROOT / 'scripts'}'); from source_research import generate_verified_package; generate_verified_package({args.minutes})"])

    # 2. Voiceover (ElevenLabs free API if key+quota, else unlimited free edge-tts + warm EQ) + Align
    run([py, str(ROOT / "scripts" / "tts_engine.py")])

    # 3. Non-Musical SFX Mix
    run([py, str(ROOT / "scripts" / "generate_sfx.py")])

    # 4. Per-Line Deep 2D Cutout Animation Render (3 parallel batches)
    for b in (1, 2, 3):
        run([py, str(ROOT / "renderer" / "render_batches.py"), "--storyboard", "--batch", str(b), "--workers", str(args.workers)])

    # 5. Burn Devanagari Captions + Mux Audio
    run([py, str(ROOT / "scripts" / "assemble_final.py"), "--out", str(out_mp4)])

    # 6. Generate 16:9 Thumbnail + Hindi Hook Text
    run([py, str(ROOT / "scripts" / "auto_thumbnail.py")])

    # 7. Publish (either via GitHub Release + feed.xml for Zapier RSS, or direct YouTube API)
    if args.publish_rss:
        if args.wait_until:
            wait_until_hhmm(args.wait_until)
        run([py, str(ROOT / "scripts" / "publish_rss.py")])
    elif not args.no_upload:
        if args.wait_until:
            wait_until_hhmm(args.wait_until)
        run([py, str(ROOT / "scripts" / "youtube_upload.py"), "--video", str(out_mp4), "--thumb", str(out_thumb)])

    print("\n=== ALL DONE ===")
    print("Video:", out_mp4)
    print("Thumbnail:", out_thumb)


if __name__ == "__main__":
    main()
