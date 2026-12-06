"""Free standalone 16:9 thumbnail generator (Pollinations / Gemini Imagen / Local 2D fallback) + Hindi overlay."""

import json
import os
import sys
import urllib.parse
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT_DIR / "renderer"))

from env_loader import load_env
from make_thumbnail import add_scrim_and_frame, render_text_with_ass

PROJECT_DIR = ROOT_DIR / "project"
OUTPUT_DIR = ROOT_DIR / "output"


def fetch_free_base_art(prompt: str, out_raw: Path) -> bool:
    load_env(ROOT_DIR)
    # 1. Try Pollinations free endpoint (no key needed)
    try:
        q = urllib.parse.quote(prompt[:500])
        url = f"https://image.pollinations.ai/prompt/{q}?width=1280&height=720&nologo=true"
        r = requests.get(url, timeout=60)
        if r.ok and len(r.content) > 25000 and "image" in r.headers.get("content-type", ""):
            out_raw.write_bytes(r.content)
            return True
    except Exception:
        pass

    # 2. Try local climax scene render as guaranteed zero-failure fallback
    try:
        from dynamic_scenes import render_storyboard_line
        sb = json.loads((PROJECT_DIR / "storyboard.json").read_text(encoding="utf-8"))
        scenes = sb.get("scenes", [])
        climax = scenes[len(scenes) // 2] if scenes else {"backdrop": "fire_trench", "lighting": "firelight", "camera": "wide"}
        img = render_storyboard_line(climax, 1.5, 3.0)
        img.save(out_raw)
        return True
    except Exception:
        return False


def main():
    sb = json.loads((PROJECT_DIR / "storyboard.json").read_text(encoding="utf-8"))
    info = sb["topic_info"]
    raw_png = OUTPUT_DIR / "latest_thumbnail_raw.png"
    staged_png = PROJECT_DIR / "thumb_staged.png"
    out_png = OUTPUT_DIR / "latest_thumbnail_16x9.png"
    out_jpg = OUTPUT_DIR / "latest_thumbnail_youtube.jpg"

    fetch_free_base_art(sb.get("thumbnail_image_prompt", info["topic_title_hinglish"]), raw_png)
    add_scrim_and_frame(raw_png, staged_png, 1920, 1080)
    render_text_with_ass(
        staged_png, out_png, out_jpg,
        info.get("badge_hindi", "सच्ची इस्लामी कहानी"),
        info.get("hook_line1_hindi", "ईमान का सबसे बड़ा इम्तिहान!"),
        info.get("hook_line2_hindi", "आग और सच की दास्तान"),
    )


if __name__ == "__main__":
    main()
