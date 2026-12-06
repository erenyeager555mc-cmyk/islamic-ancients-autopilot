"""End-to-end reusable automation runner for 16:9 2D Islamic documentary animation."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT_DIR = ROOT / "project"


def run(cmd: list[str]):
    print(">>", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def main():
    parser = argparse.ArgumentParser(description="Automated 2D Documentary Video Pipeline")
    parser.add_argument("--audio", type=str, default=None, help="Path to ElevenLabs / custom MP3 or WAV voiceover")
    parser.add_argument("--skip-tts", action="store_true", help="Use existing project/voiceover.mp3 + timings.json")
    parser.add_argument("--workers", type=int, default=6, help="Parallel frame-render worker count")
    args = parser.parse_args()

    py = sys.executable
    if args.audio:
        src = Path(args.audio)
        dst_mp3 = PROJECT_DIR / "voiceover.mp3"
        dst_wav = PROJECT_DIR / "voiceover.wav"
        if src.suffix.lower() == ".mp3":
            shutil.copy2(src, dst_mp3)
        run(["ffmpeg", "-y", "-i", str(src), "-ar", "44100", "-ac", "1", str(dst_wav)])
        run([py, str(ROOT / "scripts" / "align_audio.py")])
    elif not args.skip_tts:
        run([py, str(ROOT / "scripts" / "generate_tts.py")])

    run([py, str(ROOT / "scripts" / "generate_sfx.py")])
    for b in (1, 2, 3):
        run([py, str(ROOT / "renderer" / "render_batches.py"), "--batch", str(b), "--workers", str(args.workers)])

    run([py, str(ROOT / "scripts" / "assemble_final.py")])
    print("Pipeline complete! Check output/Ashab_ul_Ukhdood_16x9.mp4")


if __name__ == "__main__":
    main()
