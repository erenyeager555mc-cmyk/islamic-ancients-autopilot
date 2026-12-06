"""Synthesize non-musical story-aligned SFX and mix with original voiceover (NO BGM)."""

import json
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = ROOT_DIR / "project"
TIMINGS_PATH = PROJECT_DIR / "timings.json"
VOICE_WAV = PROJECT_DIR / "voiceover.wav"
SFX_WAV = PROJECT_DIR / "sfx_mix.wav"
FINAL_AUDIO_WAV = PROJECT_DIR / "final_audio.wav"

SR = 24000


def lowpass(samples: list[float], alpha: float) -> list[float]:
    out = [0.0] * len(samples)
    prev = 0.0
    for i, x in enumerate(samples):
        prev = prev + alpha * (x - prev)
        out[i] = prev
    return out


def add_buffer(mix: list[float], start_s: float, buf: list[float], gain: float = 1.0):
    idx0 = int(start_s * SR)
    n = len(mix)
    for i, val in enumerate(buf):
        j = idx0 + i
        if 0 <= j < n:
            mix[j] += val * gain


def make_wind(dur_s: float, strength: float = 0.08) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(42)
    noise = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    lp = lowpass(noise, 0.035)
    out = []
    for i, x in enumerate(lp):
        t = i / SR
        swell = 0.6 + 0.4 * math.sin(2 * math.pi * 0.17 * t)
        env = min(1.0, t / 0.8) * min(1.0, (dur_s - t) / 0.8)
        out.append(x * strength * swell * max(0.0, env))
    return out


def make_fire_crackle(dur_s: float, strength: float = 0.14) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(108)
    rumble = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.06)
    pops = [0.0] * n
    for _ in range(int(dur_s * 18)):
        pos = rng.randint(0, max(0, n - 400))
        amp = rng.uniform(0.15, 0.55)
        for k in range(min(300, n - pos)):
            pops[pos + k] += amp * math.exp(-k / 45.0) * rng.uniform(-1.0, 1.0)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.6) * min(1.0, (dur_s - t) / 0.6)
        out.append((rumble[i] * 0.7 + pops[i] * 0.35) * strength * max(0.0, env))
    return out


def make_ocean_waves(dur_s: float, strength: float = 0.15) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(77)
    raw = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.05)
    out = []
    for i, x in enumerate(raw):
        t = i / SR
        wave_env = 0.35 + 0.65 * (0.5 - 0.5 * math.cos(2 * math.pi * 0.32 * t))
        fade = min(1.0, t / 0.8) * min(1.0, (dur_s - t) / 0.8)
        out.append(x * strength * wave_env * max(0.0, fade))
    return out


def make_whoosh(dur_s: float = 0.7, strength: float = 0.14) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(19)
    raw = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.12)
    out = []
    for i, x in enumerate(raw):
        u = i / max(1, n - 1)
        env = math.sin(math.pi * u) ** 1.5
        out.append(x * strength * env)
    return out


def make_thud(dur_s: float = 0.55, freq: float = 75.0, strength: float = 0.28) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(55)
    noise = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.08)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 7.5)
        f = freq * (1.0 - 0.45 * min(1.0, t / 0.25))
        body = math.sin(2 * math.pi * f * t)
        out.append((body * 0.75 + noise[i] * 0.35) * strength * env)
    return out


def make_rumble(dur_s: float = 4.0, strength: float = 0.22) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(303)
    raw = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.025)
    out = []
    for i, x in enumerate(raw):
        t = i / SR
        env = min(1.0, t / 0.4) * min(1.0, (dur_s - t) / 0.8)
        out.append(x * strength * max(0.0, env))
    return out


def make_crowd_murmur(dur_s: float = 6.0, strength: float = 0.11) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(909)
    raw = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.09)
    out = []
    for i, x in enumerate(raw):
        t = i / SR
        env = min(1.0, t / 0.6) * min(1.0, (dur_s - t) / 1.0)
        mod = 0.7 + 0.3 * math.sin(2 * math.pi * 1.1 * t)
        out.append(x * strength * mod * max(0.0, env))
    return out


def make_arrow_twang(dur_s: float = 0.45, strength: float = 0.22) -> list[float]:
    n = int(dur_s * SR)
    rng = random.Random(12)
    whoosh = lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.25)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 10.0)
        # Mechanical bowstring snap (damped burst, non-musical)
        snap = math.sin(2 * math.pi * (210.0 - 90.0 * t) * t) * math.exp(-t * 22.0)
        out.append((snap * 0.55 + whoosh[i] * 0.55) * strength * env)
    return out


def write_wav(path: Path, samples: list[float]):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray()
        for s in samples:
            v = max(-0.95, min(0.95, s))
            buf.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(bytes(buf))


def main():
    timings = json.loads(TIMINGS_PATH.read_text(encoding="utf-8"))
    total_s = timings["total_seconds"]
    paras = timings["paragraphs"]
    sb_path = PROJECT_DIR / "storyboard.json"

    mix = [0.0] * int(total_s * SR)

    # Ambient desert night wind bed (purely atmospheric wind, zero music)
    add_buffer(mix, 0.0, make_wind(total_s, strength=0.055))

    if sb_path.exists() and timings.get("sentences"):
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        sents = timings["sentences"]
        for i, sc in enumerate(sb.get("scenes", [])):
            if i >= len(sents):
                break
            t_s = sents[i]["start_ms"] / 1000.0
            d_s = max(0.5, sents[i]["duration_ms"] / 1000.0)
            sfx = sc.get("sfx", "wind")
            if i > 0:
                add_buffer(mix, max(0.0, t_s - 0.15), make_whoosh(0.55, 0.08))
            if sfx == "fire":
                add_buffer(mix, t_s, make_fire_crackle(d_s, 0.14))
            elif sfx == "rumble":
                add_buffer(mix, t_s, make_rumble(min(4.0, d_s), 0.18))
            elif sfx == "waves":
                add_buffer(mix, t_s, make_ocean_waves(d_s, 0.15))
            elif sfx == "thud":
                add_buffer(mix, t_s + d_s * 0.45, make_thud(0.55, 70.0, 0.28))
            elif sfx == "arrow":
                add_buffer(mix, t_s + d_s * 0.35, make_arrow_twang(0.45, 0.24))
            elif sfx == "crowd":
                add_buffer(mix, t_s, make_crowd_murmur(min(6.0, d_s), 0.11))
    else:
        # Subtle scene transition whooshes
        for p in paras[1:]:
            add_buffer(mix, max(0.0, p["start_ms"] / 1000.0 - 0.25), make_whoosh(0.65, 0.09))

        add_buffer(mix, 18.0, make_fire_crackle(18.0, 0.09))
        add_buffer(mix, paras[2]["start_ms"] / 1000.0, make_wind(paras[2]["duration_ms"] / 1000.0, 0.06))
        p3_s = paras[3]["start_ms"] / 1000.0
        p3_d = paras[3]["duration_ms"] / 1000.0
        add_buffer(mix, p3_s + p3_d * 0.2, make_rumble(2.2, 0.14))
        add_buffer(mix, p3_s + p3_d * 0.78, make_thud(0.6, 68.0, 0.30))
        add_buffer(mix, paras[6]["start_ms"] / 1000.0 + 5.0, make_whoosh(1.4, 0.11))
        p9_s = paras[9]["start_ms"] / 1000.0
        p9_d = paras[9]["duration_ms"] / 1000.0
        add_buffer(mix, p9_s + p9_d * 0.18, make_rumble(5.0, 0.22))
        add_buffer(mix, p9_s + p9_d * 0.45, make_ocean_waves(p9_d * 0.45, 0.16))
        p10_s = paras[10]["start_ms"] / 1000.0
        p10_d = paras[10]["duration_ms"] / 1000.0
        add_buffer(mix, p10_s + p10_d * 0.34, make_arrow_twang(0.5, 0.25))
        add_buffer(mix, p10_s + p10_d * 0.48, make_crowd_murmur(8.0, 0.12))
        add_buffer(mix, paras[11]["start_ms"] / 1000.0, make_fire_crackle(paras[12]["end_ms"] / 1000.0 - paras[11]["start_ms"] / 1000.0 + 2.0, 0.16))
        add_buffer(mix, paras[13]["start_ms"] / 1000.0, make_fire_crackle(paras[13]["duration_ms"] / 1000.0, 0.08))

    write_wav(SFX_WAV, mix)

    # Mix original untouched voiceover + non-musical SFX (voice stays 100%, SFX gently underneath)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(VOICE_WAV),
            "-i", str(SFX_WAV),
            "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.55[s];[v][s]amix=inputs=2:duration=first:normalize=0[out]",
            "-map", "[out]", "-ar", "48000", "-ac", "2",
            str(FINAL_AUDIO_WAV),
        ],
        check=True,
        capture_output=True,
    )
    print(f"Generated non-musical SFX and mixed final audio: {FINAL_AUDIO_WAV}")


if __name__ == "__main__":
    main()
