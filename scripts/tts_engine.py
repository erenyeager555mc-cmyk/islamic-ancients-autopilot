"""Standalone TTS engine: uses ElevenLabs Adam API if credits available, else free unlimited edge-tts + warm EQ."""

import os
import subprocess
import sys
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from env_loader import load_env
import align_audio
import generate_tts

PROJECT_DIR = ROOT_DIR / "project"
SCRIPT_PATH = PROJECT_DIR / "script.txt"
MP3_PATH = PROJECT_DIR / "voiceover.mp3"
WAV_PATH = PROJECT_DIR / "voiceover.wav"


def try_elevenlabs(text: str, api_key: str, voice_id: str) -> bool:
    """Try ElevenLabs REST API (returns False cleanly if quota insufficient or network fails)."""
    headers = {"xi-api-key": api_key, "Content-Type": "application/json"}
    sub = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": api_key}, timeout=15)
    if not sub.ok:
        print(f"ElevenLabs subscription check failed ({sub.status_code}); falling back to free edge-tts.")
        return False
    info = sub.json()
    remaining = int(info.get("character_limit", 0)) - int(info.get("character_count", 0))
    if remaining < len(text):
        print(f"ElevenLabs credits low ({remaining} < {len(text)}); falling back to free edge-tts.")
        return False

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.50, "similarity_boost": 0.75},
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=180)
    if not resp.ok:
        print(f"ElevenLabs TTS failed ({resp.status_code}); falling back to free edge-tts.")
        return False

    MP3_PATH.write_bytes(resp.content)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(MP3_PATH), "-ar", "44100", "-ac", "1", str(WAV_PATH)],
        check=True,
        capture_output=True,
    )
    align_audio.main()
    return True


def run_tts():
    load_env(ROOT_DIR)
    text = SCRIPT_PATH.read_text(encoding="utf-8").strip()
    el_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()

    if el_key and try_elevenlabs(text, el_key, voice_id):
        print("Voiceover generated via ElevenLabs Adam API.")
        return

    print("Generating 100% free voiceover via edge-tts + warm documentary EQ...")
    import asyncio
    asyncio.run(generate_tts.main())

    # Apply subtle warm bass documentary EQ to voiceover.wav and re-align sentence map
    raw_wav = PROJECT_DIR / "voiceover_raw.wav"
    WAV_PATH.replace(raw_wav)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_wav),
            "-af", "equalizer=f=120:width_type=h:width=100:g=4,equalizer=f=3200:width_type=h:width=800:g=-2",
            "-ar", "44100", "-ac", "1", str(WAV_PATH),
        ],
        check=True,
        capture_output=True,
    )
    raw_wav.unlink(missing_ok=True)
    align_audio.main()


if __name__ == "__main__":
    run_tts()
