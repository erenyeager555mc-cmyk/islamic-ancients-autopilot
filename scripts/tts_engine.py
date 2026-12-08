"""Standalone TTS engine: ElevenLabs (if key+quota) -> Gemini 3.8 Studio TTS -> non-Madhur fallback."""

import base64
import os
import re
import subprocess
import sys
import time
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
CHUNKS_DIR = PROJECT_DIR / "gemini_tts_chunks"

GEMINI_TTS_MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
GEMINI_STYLE = (
    "deep, calm, authoritative male Hindi historical documentary narrator with grave "
    "storytelling gravity, clear Devanagari and Urdu pronunciation, measured cinematic pauses"
)


def try_elevenlabs(text: str, api_key: str, voice_id: str) -> bool:
    """Try ElevenLabs REST API (returns False cleanly if quota insufficient or network fails)."""
    headers = {"xi-api-key": api_key, "Content-Type": "application/json"}
    sub = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": api_key}, timeout=15)
    if not sub.ok:
        print(f"ElevenLabs subscription check failed ({sub.status_code}); trying next TTS engine.")
        return False
    info = sub.json()
    remaining = int(info.get("character_limit", 0)) - int(info.get("character_count", 0))
    if remaining < len(text):
        print(f"ElevenLabs credits low ({remaining} < {len(text)}); trying next TTS engine.")
        return False

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.50, "similarity_boost": 0.75},
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=180)
    if not resp.ok:
        print(f"ElevenLabs TTS failed ({resp.status_code}); trying next TTS engine.")
        return False

    MP3_PATH.write_bytes(resp.content)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(MP3_PATH), "-ar", "44100", "-ac", "1", str(WAV_PATH)],
        check=True,
        capture_output=True,
    )
    align_audio.main()
    return True


def _chunk_paragraphs(text: str, max_chars: int = 1800) -> list[str]:
    """Group paragraphs into balanced ~1800-char chunks (~2 min each) to stay under RPM and output token caps."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for p in paragraphs:
        if cur and cur_len + len(p) + 2 > max_chars:
            chunks.append("\n\n".join(cur))
            cur = [p]
            cur_len = len(p)
        else:
            cur.append(p)
            cur_len += len(p) + 2
    if cur:
        chunks.append("\n\n".join(cur))
    return chunks


def _synth_gemini_chunk(client, chunk_text: str, voice: str) -> bytes:
    """Synthesize one text chunk into WAV bytes across Gemini TTS fallback models."""
    last_err: Exception | None = None
    for model_name in GEMINI_TTS_MODELS:
        for attempt in range(3):
            try:
                inter = client.interactions.create(
                    model=model_name,
                    input=[
                        {
                            "type": "user_input",
                            "content": [
                                {
                                    "type": "text",
                                    "text": chunk_text,
                                    "annotations": [{"type": "speech_metadata", "style": GEMINI_STYLE}],
                                }
                            ],
                        }
                    ],
                    response_format={"type": "audio"},
                    generation_config={"speech_config": [{"voice": voice}]},
                )
                wav_bytes = base64.b64decode(inter.output_audio.data)
                if not wav_bytes.startswith(b"RIFF") or len(wav_bytes) < 2000:
                    raise RuntimeError(f"Unexpected WAV payload from {model_name} ({len(wav_bytes)} bytes)")
                return wav_bytes
            except Exception as exc:
                last_err = exc
                print(f"Gemini TTS {model_name} attempt {attempt + 1} failed: {exc}", flush=True)
                time.sleep(4 * (attempt + 1))
    raise RuntimeError(f"All Gemini TTS models failed: {last_err}")


def try_gemini_tts(text: str, api_key: str, voice: str = "Charon") -> bool:
    """Synthesize deep studio Hindi narration via Gemini 3.8 Flash TTS using GEMINI_API_KEY."""
    try:
        from google import genai
    except Exception as exc:
        print(f"google-genai SDK unavailable ({exc}); cannot use Gemini TTS.")
        return False

    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in CHUNKS_DIR.glob("*.wav"):
        old.unlink(missing_ok=True)

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    chunks = _chunk_paragraphs(text)
    print(f"Generating studio voiceover via Gemini TTS (voice={voice}, chunks={len(chunks)})...", flush=True)

    silence_wav = CHUNKS_DIR / "gap.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.55", "-acodec", "pcm_s16le", str(silence_wav)],
        check=True,
        capture_output=True,
    )

    concat_parts: list[Path] = []
    try:
        for idx, chunk_text in enumerate(chunks):
            wav_bytes = _synth_gemini_chunk(client, chunk_text, voice)
            raw_chunk = CHUNKS_DIR / f"chunk_{idx:02d}_raw.wav"
            norm_chunk = CHUNKS_DIR / f"chunk_{idx:02d}.wav"
            raw_chunk.write_bytes(wav_bytes)
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(raw_chunk), "-ar", "44100", "-ac", "1", "-acodec", "pcm_s16le", str(norm_chunk)],
                check=True,
                capture_output=True,
            )
            concat_parts.append(norm_chunk)
            if idx + 1 < len(chunks):
                concat_parts.append(silence_wav)
                time.sleep(3)
    except Exception as exc:
        print(f"Gemini TTS synthesis failed cleanly: {exc}", flush=True)
        return False

    concat_txt = CHUNKS_DIR / "concat.txt"
    concat_txt.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in concat_parts), encoding="utf-8")
    merged_wav = CHUNKS_DIR / "merged.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(merged_wav)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(merged_wav),
            "-af", "equalizer=f=110:width_type=h:width=90:g=3,equalizer=f=3200:width_type=h:width=800:g=-1.5",
            "-ar", "44100", "-ac", "1", str(WAV_PATH),
        ],
        check=True,
        capture_output=True,
    )
    align_audio.main()
    return True


def run_tts():
    load_env(ROOT_DIR)
    text = SCRIPT_PATH.read_text(encoding="utf-8").strip()
    el_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    el_voice = os.environ.get("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    gemini_voice = os.environ.get("GEMINI_TTS_VOICE", "Charon").strip()

    if el_key and try_elevenlabs(text, el_key, el_voice):
        print("Voiceover generated via ElevenLabs Adam API.")
        return

    if gemini_key and try_gemini_tts(text, gemini_key, gemini_voice):
        print(f"Voiceover generated via Gemini TTS ({gemini_voice}).")
        return

    print("Both ElevenLabs and Gemini TTS unavailable; using non-Madhur emergency fallback (hi-IN-SwaraNeural)...")
    import asyncio
    asyncio.run(generate_tts.main())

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
