"""Generate Hindi documentary voiceover paragraph-by-paragraph with exact timings via edge-tts."""

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path
import edge_tts

ROOT_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = ROOT_DIR / "project"
CHUNKS_DIR = PROJECT_DIR / "tts_chunks"
SCRIPT_PATH = PROJECT_DIR / "script.txt"
AUDIO_PATH = PROJECT_DIR / "voiceover.mp3"
TIMINGS_PATH = PROJECT_DIR / "timings.json"
ASS_PATH = PROJECT_DIR / "captions.ass"

BANNED_VOICES = {"hi-IN-MadhurNeural"}
VOICE = "hi-IN-SwaraNeural"  # Madhur is permanently banned; Gemini TTS (Charon) / ElevenLabs run first in tts_engine.py
RATE = "+0%"
if VOICE in BANNED_VOICES:
    raise ValueError(f"Voice {VOICE} is permanently banned.")

HIGHLIGHT_KEYWORDS = {
    "बादशाह", "ताकत", "ईमान", "तख्त", "अल्लाह", "असहाब-उल-उख़दूद",
    "कुरआन", "सहीह", "मुस्लिम", "जादूगर", "नौजवान", "लड़का", "लड़के",
    "बुज़ुर्ग", "जानवर", "पत्थर", "शिफा", "आँखों", "रोशनी", "रब",
    "ज़ुल्म", "दीन", "पहाड़", "समंदर", "तीर", "शहादत", "खाइयाँ",
    "आग", "अम्मी", "सब्र", "हक", "सूरह", "अल-बुरूज", "अज़ाब", "कुर्बानी",
    "सल्तनत", "आज़माइश", "ताउबा", "तौबा", "हिदायत", "इम्तिहान"
}


def get_audio_duration_ms(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out) * 1000.0


def ms_to_ass(ms: float) -> str:
    total_cs = max(0, int(round(ms / 10.0)))
    cs = total_cs % 100
    s = (total_cs // 100) % 60
    m = (total_cs // 6000) % 60
    h = total_cs // 360000
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def style_caption_text(phrase: str) -> str:
    tokens = phrase.split()
    styled = []
    for tok in tokens:
        clean = re.sub(r"[।,!?\.\—\-]+", "", tok)
        if clean in HIGHLIGHT_KEYWORDS:
            styled.append(r"{\c&H68C4E8&}" + tok + r"{\c&HE8F3F7&}")
        else:
            styled.append(tok)
    line = " ".join(styled)
    if len(tokens) > 7:
        mid = len(tokens) // 2
        line = " ".join(styled[:mid]) + r"\N" + " ".join(styled[mid:])
    return line


def build_captions(word_events: list[dict], total_ms: float) -> tuple[str, list[dict]]:
    """Group word events into crisp 4-8 word cinematic captions."""
    phrases = []
    buf = []
    start_ms = None

    for i, ev in enumerate(word_events):
        w = ev["text"].strip()
        if not w:
            continue
        if start_ms is None:
            start_ms = ev["offset_ms"]
        buf.append(w)
        end_ms = ev["offset_ms"] + ev["duration_ms"]

        is_punct = w.endswith(("।", "?", "!", ",", "—"))
        next_gap = (
            word_events[i + 1]["offset_ms"] - end_ms
            if i + 1 < len(word_events)
            else 500
        )
        if (len(buf) >= 6 and (is_punct or next_gap > 140)) or len(buf) >= 10 or next_gap > 350 or w.endswith(("।", "?", "!")):
            phrases.append({"start_ms": start_ms, "end_ms": end_ms, "text": " ".join(buf)})
            buf = []
            start_ms = None

    if buf and start_ms is not None:
        phrases.append({"start_ms": start_ms, "end_ms": total_ms, "text": " ".join(buf)})

    for i in range(len(phrases)):
        if i + 1 < len(phrases):
            gap = phrases[i + 1]["start_ms"] - phrases[i]["end_ms"]
            phrases[i]["end_ms"] += min(max(gap, 0), 220)
        else:
            phrases[i]["end_ms"] = min(phrases[i]["end_ms"] + 400, total_ms - 50)

    font_name = "Nirmala UI" if sys.platform == "win32" else "Noto Sans Devanagari"
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},52,&H00E8F3F7,&H000000FF,&H30080604,&HC8060504,-1,0,0,0,100,100,0,0,3,24,0,2,120,120,68,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for p in phrases:
        txt = style_caption_text(p["text"])
        lines.append(
            f"Dialogue: 0,{ms_to_ass(p['start_ms'])},{ms_to_ass(p['end_ms'])},Default,,0,0,0,,{{\\fad(90,90)}}{txt}\n"
        )
    return "".join(lines), phrases


async def synth_paragraph(text: str, out_path: Path, retries: int = 4) -> list[dict]:
    last_err = None
    for attempt in range(retries):
        try:
            communicate = edge_tts.Communicate(
                text, VOICE, rate=RATE, boundary="WordBoundary"
            )
            words = []
            audio_bytes = bytearray()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_bytes.extend(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({
                        "text": chunk["text"],
                        "offset_ms": chunk["offset"] / 10000.0,
                        "duration_ms": chunk["duration"] / 10000.0,
                    })
            if not audio_bytes:
                raise RuntimeError("Empty audio received")
            out_path.write_bytes(bytes(audio_bytes))
            return words
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed TTS after {retries} attempts: {last_err}")


async def main():
    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    raw = SCRIPT_PATH.read_text(encoding="utf-8").strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
    print(f"Synthesizing {len(paragraphs)} paragraphs with {VOICE} (rate={RATE})...")

    all_words = []
    paragraph_meta = []
    chunk_wavs = []
    cursor_ms = 0.0
    pause_ms = 320.0

    # Create a 320ms silence wav for clean natural breath pauses
    pause_wav = CHUNKS_DIR / "pause.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "anullsrc=r=24000:cl=mono",
            "-t", f"{pause_ms/1000:.3f}",
            str(pause_wav),
        ],
        check=True,
        capture_output=True,
    )

    for idx, para in enumerate(paragraphs):
        mp3_path = CHUNKS_DIR / f"p_{idx:02d}.mp3"
        wav_path = CHUNKS_DIR / f"p_{idx:02d}.wav"
        words = await synth_paragraph(para, mp3_path)

        # Decode to uniform 24kHz mono WAV so concatenation timing is sample-exact
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3_path), "-ar", "24000", "-ac", "1", str(wav_path)],
            check=True,
            capture_output=True,
        )
        dur_ms = get_audio_duration_ms(wav_path)
        for w in words:
            all_words.append({
                "text": w["text"],
                "offset_ms": round(cursor_ms + w["offset_ms"], 2),
                "duration_ms": round(w["duration_ms"], 2),
                "paragraph": idx,
            })

        paragraph_meta.append({
            "index": idx,
            "start_ms": round(cursor_ms, 2),
            "end_ms": round(cursor_ms + dur_ms, 2),
            "duration_ms": round(dur_ms, 2),
            "text": para,
        })
        chunk_wavs.append(wav_path)
        cursor_ms += dur_ms

        if idx < len(paragraphs) - 1:
            chunk_wavs.append(pause_wav)
            cursor_ms += pause_ms
        print(f"  Paragraph {idx+1}/{len(paragraphs)}: {dur_ms/1000:.2f}s (total {cursor_ms/1000:.2f}s)")

    concat_list = CHUNKS_DIR / "concat.txt"
    concat_list.write_text(
        "".join(f"file '{p.resolve().as_posix()}'\n" for p in chunk_wavs),
        encoding="utf-8",
    )
    voice_wav = PROJECT_DIR / "voiceover.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(voice_wav)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(voice_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(AUDIO_PATH)],
        check=True,
        capture_output=True,
    )

    total_ms = get_audio_duration_ms(voice_wav)
    ass_content, phrases = build_captions(all_words, total_ms)
    ASS_PATH.write_text(ass_content, encoding="utf-8")

    TIMINGS_PATH.write_text(
        json.dumps(
            {
                "voice": VOICE,
                "rate": RATE,
                "total_ms": round(total_ms, 2),
                "total_seconds": round(total_ms / 1000.0, 2),
                "word_count": len(all_words),
                "paragraphs": paragraph_meta,
                "words": all_words,
                "phrases": phrases,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Done! Final voiceover: {total_ms/1000:.2f}s ({total_ms/60000:.2f} min), {len(phrases)} captions.")


if __name__ == "__main__":
    asyncio.run(main())
