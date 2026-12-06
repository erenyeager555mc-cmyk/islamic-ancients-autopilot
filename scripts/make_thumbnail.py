"""Add YouTube thumbnail elements (dark scrim, top badge, bold Devanagari hook text, rim glow)."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
PROJECT_DIR = ROOT_DIR / "project"


def add_scrim_and_frame(src_path: Path, staged_png: Path, w: int = 1920, h: int = 1080):
    im = Image.open(src_path).convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)

    # 1. Subtle bottom & top dark gradient scrims for high text contrast
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scrim)
    for y in range(int(h * 0.58), h):
        u = max(0.0, min(1.0, (y - h * 0.58) / (h * 0.42)))
        alpha = int(195 * (u ** 1.35))
        draw.line([(0, y), (w, y)], fill=(8, 5, 4, alpha))
    for y in range(0, int(h * 0.18)):
        u = max(0.0, min(1.0, 1.0 - (y / (h * 0.18))))
        alpha = int(135 * (u ** 1.4))
        draw.line([(0, y), (w, y)], fill=(8, 5, 4, alpha))
    im = Image.alpha_composite(im, scrim)

    # 2. Top-center crimson & gold pill badge container (text rendered cleanly via libass)
    badge = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    bw, bh = 540, 74
    bx0, by0 = (w - bw) // 2, 34
    bd.rounded_rectangle(
        (bx0, by0, bx0 + bw, by0 + bh),
        radius=16,
        fill=(148, 20, 20, 232),
        outline=(245, 198, 86, 255),
        width=4,
    )
    # Subtle golden inner frame border around thumbnail
    bd.rectangle((10, 10, w - 10, h - 10), outline=(232, 180, 76, 175), width=6)
    im = Image.alpha_composite(im, badge)

    im.convert("RGB").save(staged_png, quality=98)


def render_text_with_ass(staged_png: Path, out_png: Path, out_jpg: Path, badge_text: str, line1: str, line2: str):
    font_name = "Nirmala UI" if sys.platform == "win32" else "Noto Sans Devanagari"
    ass_path = PROJECT_DIR / "thumbnail_text.ass"
    ass_content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Badge,{font_name},46,&H00F4E8D4,&H000000FF,&H00120806,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,8,40,40,46,1
Style: HookTop,{font_name},114,&H0048D2FF,&H000000FF,&H00080504,&HC8000000,-1,0,0,0,100,100,0,0,1,9,5,2,60,60,165,1
Style: HookBot,{font_name},94,&H00FFFFFF,&H000000FF,&H000A0504,&HC8000000,-1,0,0,0,100,100,0,0,1,8,5,2,60,60,52,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:02.00,Badge,,0,0,0,,{badge_text}
Dialogue: 0,0:00:00.00,0:00:02.00,HookTop,,0,0,0,,{line1}
Dialogue: 0,0:00:00.00,0:00:02.00,HookBot,,0,0,0,,{line2}
"""
    ass_path.write_text(ass_content, encoding="utf-8")

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(staged_png),
            "-vf", "ass=thumbnail_text.ass",
            "-frames:v", "1",
            "-update", "1",
            str(out_png),
        ],
        cwd=str(PROJECT_DIR),
        check=True,
        capture_output=True,
    )

    # Export YouTube-ready 1280x720 JPG under 2 MB
    im_final = Image.open(out_png).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    im_final.save(out_jpg, quality=94)
    print(f"Saved HD PNG: {out_png} ({os.path.getsize(out_png)} bytes)")
    print(f"Saved YouTube JPG: {out_jpg} ({os.path.getsize(out_jpg)} bytes)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", type=str, default=str(OUTPUT_DIR / "Ashab_ul_Ukhdood_thumbnail_raw.png"))
    parser.add_argument("--badge", type=str, default="असहाब-उल-उख़दूद")
    parser.add_argument("--line1", type=str, default="मौत से भी न डरा!")
    parser.add_argument("--line2", type=str, default="आग की खाइयों का सच्चा वाकया")
    args = parser.parse_args()

    raw_backup = OUTPUT_DIR / "Ashab_ul_Ukhdood_thumbnail_raw.png"
    orig_png = OUTPUT_DIR / "Ashab_ul_Ukhdood_thumbnail_16x9.png"
    if not raw_backup.exists() and orig_png.exists():
        raw_backup.write_bytes(orig_png.read_bytes())

    src = Path(args.src)
    staged = PROJECT_DIR / "thumb_staged.png"
    out_jpg = OUTPUT_DIR / "Ashab_ul_Ukhdood_thumbnail_youtube.jpg"

    add_scrim_and_frame(src, staged, 1920, 1080)
    render_text_with_ass(staged, orig_png, out_jpg, args.badge, args.line1, args.line2)


if __name__ == "__main__":
    main()
