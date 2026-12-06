"""Assemble verified video batches, burn Devanagari captions, and mux final audio (VO + SFX only)."""

import argparse
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = ROOT_DIR / "project"
BATCHES_DIR = PROJECT_DIR / "batches"
OUTPUT_DIR = ROOT_DIR / "output"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=str, default=str(OUTPUT_DIR / "Ashab_ul_Ukhdood_16x9.mp4"))
    args = parser.parse_args()
    final_mp4 = Path(args.out)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    concat_file = BATCHES_DIR / "concat.txt"
    batch_files = [BATCHES_DIR / f"batch_{i}.mp4" for i in (1, 2, 3)]
    for bf in batch_files:
        if not bf.exists():
            raise FileNotFoundError(f"Missing batch file: {bf}")

    concat_file.write_text(
        "".join(f"file '{bf.resolve().as_posix()}'\n" for bf in batch_files),
        encoding="utf-8",
    )

    merged_raw = PROJECT_DIR / "merged_silent.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(merged_raw)],
        check=True,
    )

    # Burn Devanagari captions via libass and mux final_audio.wav (NO BGM)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(merged_raw),
            "-i", str(PROJECT_DIR / "final_audio.wav"),
            "-vf", "ass=captions.ass",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest", "-movflags", "+faststart",
            str(final_mp4),
        ],
        cwd=str(PROJECT_DIR),
        check=True,
    )
    print(f"Final MP4 rendered: {final_mp4}")


if __name__ == "__main__":
    main()
