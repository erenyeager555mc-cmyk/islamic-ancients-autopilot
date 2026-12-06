"""Parallel batch-based 1920x1080 30fps renderer (supports both per-line storyboard & default scenes)."""

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from dynamic_scenes import render_storyboard_line
from scenes import H, W, render_scene_frame

PROJECT_DIR = ROOT_DIR / "project"
TIMINGS_PATH = PROJECT_DIR / "timings.json"
STORYBOARD_PATH = PROJECT_DIR / "storyboard.json"
BATCHES_DIR = PROJECT_DIR / "batches"
QC_DIR = PROJECT_DIR / "qc"
FPS = 30
XFADE_S = 0.25

_WORKER_SCENES: list[dict] = []
_WORKER_MODE: str = "paragraph"


def _init_worker(scenes: list[dict], mode: str):
    global _WORKER_SCENES, _WORKER_MODE
    _WORKER_SCENES = scenes
    _WORKER_MODE = mode


def _render_by_spec(sc: dict, local_t: float, dur: float) -> Image.Image:
    if _WORKER_MODE == "storyboard":
        return render_storyboard_line(sc["spec"], local_t, dur)
    return render_scene_frame(sc["scene_id"], local_t, dur)


def _render_frame_bytes(f_idx: int) -> bytes:
    t_s = f_idx / FPS
    scenes = _WORKER_SCENES
    for idx, sc in enumerate(scenes):
        if t_s < sc["end_s"] or idx == len(scenes) - 1:
            local_t = max(0.0, t_s - sc["start_s"])
            img = _render_by_spec(sc, local_t, sc["dur_s"])
            rem = sc["end_s"] - t_s
            if idx + 1 < len(scenes) and 0.0 < rem < XFADE_S:
                alpha = 1.0 - (rem / XFADE_S)
                nxt = scenes[idx + 1]
                nxt_img = _render_by_spec(nxt, 0.0, nxt["dur_s"])
                img = Image.blend(img, nxt_img, alpha)
            return img.tobytes()
    last = scenes[-1]
    return _render_by_spec(last, last["dur_s"], last["dur_s"]).tobytes()


def build_scene_timeline(timings: dict, use_storyboard: bool) -> tuple[list[dict], str]:
    total_s = timings["total_seconds"]
    if use_storyboard and STORYBOARD_PATH.exists() and timings.get("sentences"):
        sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
        sb_scenes = sb.get("scenes", [])
        sents = timings["sentences"]
        scenes = []
        for i, s in enumerate(sents):
            start_s = s["start_ms"] / 1000.0
            end_s = total_s if i == len(sents) - 1 else sents[i + 1]["start_ms"] / 1000.0
            spec = sb_scenes[i] if i < len(sb_scenes) else {"line_index": i}
            scenes.append({
                "scene_id": i,
                "start_s": start_s,
                "end_s": end_s,
                "dur_s": max(0.3, end_s - start_s),
                "spec": spec,
            })
        return scenes, "storyboard"

    paras = timings["paragraphs"]
    scenes = []
    for i, p in enumerate(paras):
        start_s = p["start_ms"] / 1000.0
        end_s = total_s if i == len(paras) - 1 else paras[i + 1]["start_ms"] / 1000.0
        scenes.append({
            "scene_id": i,
            "start_s": start_s,
            "end_s": end_s,
            "dur_s": max(0.5, end_s - start_s),
        })
    return scenes, "paragraph"


def render_qc_frames(scenes: list[dict], mode: str):
    QC_DIR.mkdir(parents=True, exist_ok=True)
    step = max(1, len(scenes) // 15)
    t0 = time.time()
    count = 0
    for sc in scenes[::step]:
        mid_t = sc["dur_s"] * 0.55
        img = render_storyboard_line(sc["spec"], mid_t, sc["dur_s"]) if mode == "storyboard" else render_scene_frame(sc["scene_id"], mid_t, sc["dur_s"])
        img.save(QC_DIR / f"scene_{sc['scene_id']:03d}.png")
        count += 1
    print(f"Saved {count} QC frames ({mode}) to {QC_DIR} in {time.time()-t0:.2f}s")


def render_batch(scenes: list[dict], mode: str, batch_num: int, start_scene: int, end_scene: int, total_s: float, workers: int):
    BATCHES_DIR.mkdir(parents=True, exist_ok=True)
    b_start_s = scenes[start_scene]["start_s"]
    b_end_s = total_s if end_scene >= len(scenes) - 1 else scenes[end_scene + 1]["start_s"]

    start_frame = int(round(b_start_s * FPS))
    end_frame = int(round(b_end_s * FPS))
    n_frames = max(1, end_frame - start_frame)
    out_mp4 = BATCHES_DIR / f"batch_{batch_num}.mp4"

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    t0 = time.time()
    try:
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(scenes, mode)) as pool:
            for i, raw_bytes in enumerate(pool.map(_render_frame_bytes, range(start_frame, end_frame), chunksize=8)):
                proc.stdin.write(raw_bytes)
                if (i + 1) % 300 == 0 or i + 1 == n_frames:
                    dt = time.time() - t0
                    fps_actual = (i + 1) / max(0.01, dt)
                    eta = (n_frames - i - 1) / max(0.01, fps_actual)
                    print(
                        f"  Batch {batch_num}: {i+1}/{n_frames} frames ({100*(i+1)/n_frames:.1f}%) | {fps_actual:.1f} fps | ETA {eta:.1f}s",
                        flush=True,
                    )
    finally:
        if proc.stdin:
            proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed for batch {batch_num} with exit code {ret}")
    print(f"Batch {batch_num} complete -> {out_mp4} ({time.time()-t0:.1f}s)", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--qc-only", action="store_true")
    parser.add_argument("--storyboard", action="store_true", help="Use per-line storyboard.json")
    parser.add_argument("--batch", type=int, choices=[1, 2, 3])
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--workers", type=int, default=min(6, max(2, (os.cpu_count() or 4) - 2)))
    args = parser.parse_args()

    timings = json.loads(TIMINGS_PATH.read_text(encoding="utf-8"))
    scenes, mode = build_scene_timeline(timings, args.storyboard)
    total_s = timings["total_seconds"]

    if args.qc_only:
        render_qc_frames(scenes, mode)
        return

    n = len(scenes)
    t1, t2 = max(1, n // 3), max(2, (2 * n) // 3)
    batches = {1: (0, t1 - 1), 2: (t1, t2 - 1), 3: (t2, n - 1)}
    targets = [args.batch] if args.batch else ([1, 2, 3] if args.all else [])
    if not targets:
        print("Specify --qc-only, --batch N, or --all")
        return

    for b in targets:
        s0, s1 = batches[b]
        render_batch(scenes, mode, b, s0, s1, total_s, args.workers)


if __name__ == "__main__":
    main()
