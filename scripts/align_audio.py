"""Align script paragraphs and Devanagari captions to an external voiceover MP3/WAV via acoustic pauses."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = ROOT_DIR / "project"
SCRIPT_PATH = PROJECT_DIR / "script.txt"
VOICE_WAV = PROJECT_DIR / "voiceover.wav"
TIMINGS_PATH = PROJECT_DIR / "timings.json"
ASS_PATH = PROJECT_DIR / "captions.ass"

HIGHLIGHT_KEYWORDS = {
    "बादशाह", "ताकत", "ईमान", "तख्त", "अल्लाह", "असहाब-उल-उख़दूद",
    "कुरआन", "सहीह", "मुस्लिम", "जादूगर", "नौजवान", "लड़का", "लड़के",
    "बुज़ुर्ग", "जानवर", "पत्थर", "शिफा", "आँखों", "रोशनी", "रब",
    "ज़ुल्म", "दीन", "पहाड़", "समंदर", "तीर", "शहादत", "खाइयाँ",
    "आग", "अम्मी", "सब्र", "हक", "सूरह", "अल-बुरूज", "अज़ाब", "कुर्बानी",
    "सल्तनत", "आज़माइश", "तौबा", "इम्तिहान", "मोमिन", "रोशन"
}


def get_duration_ms(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out) * 1000.0


def detect_silences(wav_path: Path, min_dur: float = 0.18) -> list[dict]:
    out = subprocess.check_output(
        ["ffmpeg", "-i", str(wav_path), "-af", f"silencedetect=noise=-32dB:d={min_dur}", "-f", "null", "-"],
        stderr=subprocess.STDOUT,
        text=True,
    )
    events = []
    cur_start = None
    for line in out.splitlines():
        m_s = re.search(r"silence_start:\s*([\d.]+)", line)
        if m_s:
            cur_start = float(m_s.group(1))
        m_e = re.search(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", line)
        if m_e:
            end_s = float(m_e.group(1))
            dur_s = float(m_e.group(2))
            start_s = cur_start if cur_start is not None else max(0.0, end_s - dur_s)
            events.append({
                "start_ms": start_s * 1000.0,
                "end_ms": end_s * 1000.0,
                "mid_ms": (start_s + dur_s * 0.5) * 1000.0,
                "dur_ms": dur_s * 1000.0,
            })
            cur_start = None
    return events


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
    if len(tokens) > 7:
        mid = len(tokens) // 2
        return " ".join(styled[:mid]) + r"\N" + " ".join(styled[mid:])
    return " ".join(styled)


def dp_align_sentences(sentences: list[dict], candidates: list[dict], total_ms: float) -> list[tuple[float, float]]:
    """Match N-1 internal sentence boundaries to M pause candidates monotonically."""
    n = len(sentences)
    # Build cumulative character weights for each sentence boundary i (0..n-2)
    weights = [max(4, len(re.sub(r"\s+", "", s["text"]))) for s in sentences]
    total_w = sum(weights)
    first_speech_ms = candidates[0]["end_ms"] if (candidates and candidates[0]["start_ms"] < 600) else 0.0
    last_speech_ms = candidates[-1]["start_ms"] if (candidates and candidates[-1]["end_ms"] > total_ms - 800) else total_ms
    speech_span = max(1000.0, last_speech_ms - first_speech_ms)

    # Filter internal pause candidates (exclude leading/trailing silence)
    internal = [c for c in candidates if first_speech_ms + 1200 < c["mid_ms"] < last_speech_ms - 800]
    m = len(internal)
    k = n - 1  # number of internal boundaries needed

    # Target cumulative times for each boundary b in 0..k-1
    cum_w = 0
    targets = []
    for i in range(k):
        cum_w += weights[i]
        targets.append(first_speech_ms + speech_span * (cum_w / total_w))

    if m < k:
        # Fallback if fewer pauses detected than boundaries: proportional snap to closest
        bounds = [first_speech_ms]
        for t in targets:
            best = min(internal, key=lambda c: abs(c["mid_ms"] - t))["mid_ms"] if internal else t
            bounds.append(max(bounds[-1] + 400.0, best))
        bounds.append(last_speech_ms)
        return [(bounds[i], bounds[i + 1]) for i in range(n)]

    # Standard monotonic DP matching k targets to k out of m candidates
    INF = 1e18
    dp = [[INF] * (m + 1) for _ in range(k + 1)]
    parent = [[-1] * (m + 1) for _ in range(k + 1)]
    for j in range(m + 1):
        dp[0][j] = 0.0

    for i in range(1, k + 1):
        tgt = targets[i - 1]
        best_prev = INF
        best_j = -1
        for j in range(i, m - (k - i) + 1):
            if dp[i - 1][j - 1] < best_prev:
                best_prev = dp[i - 1][j - 1]
                best_j = j - 1
            cand = internal[j - 1]
            # Prefer exact duration fit and genuine sentence-length pauses (>= 500ms)
            err = ((cand["mid_ms"] - tgt) / 1000.0) ** 2
            dur_bonus = 0.0 if cand["dur_ms"] >= 500 else 1.5
            cost = best_prev + err + dur_bonus
            if cost < dp[i][j]:
                dp[i][j] = cost
                parent[i][j] = best_j

    # Backtrack best j for row k
    best_end_j = min(range(k, m + 1), key=lambda j: dp[k][j])
    chosen_idx = []
    cur_j = best_end_j
    for i in range(k, 0, -1):
        chosen_idx.append(cur_j - 1)
        cur_j = parent[i][cur_j]
    chosen_idx.reverse()

    # Exact spoken boundaries: end of sentence i is start_ms of chosen pause; start of i+1 is end_ms
    starts = [first_speech_ms]
    ends = []
    for idx in chosen_idx:
        p = internal[idx]
        ends.append(p["start_ms"])
        starts.append(p["end_ms"])
    ends.append(last_speech_ms)
    return list(zip(starts, ends))


def split_sentence_to_captions(sent_text: str, s_ms: float, e_ms: float, all_silences: list[dict]) -> list[dict]:
    """Split a long sentence into crisp 5-9 word phrases snapped to comma pauses if present."""
    words = sent_text.split()
    if len(words) <= 10:
        return [{"start_ms": s_ms, "end_ms": e_ms, "text": sent_text}]

    # Split at commas first or balanced halves/thirds
    clauses = [c.strip() for c in re.split(r"(?<=,)\s+", sent_text) if c.strip()]
    # Merge tiny clauses (< 4 words) or split giant clauses (> 10 words)
    merged = []
    for c in clauses:
        if merged and len(merged[-1].split()) < 4:
            merged[-1] = merged[-1] + " " + c
        else:
            merged.append(c)
    final_chunks = []
    for c in merged:
        cw = c.split()
        if len(cw) <= 11:
            final_chunks.append(c)
        else:
            n_parts = max(2, round(len(cw) / 8))
            step = (len(cw) + n_parts - 1) // n_parts
            for k in range(0, len(cw), step):
                final_chunks.append(" ".join(cw[k:k + step]))

    if len(final_chunks) <= 1:
        return [{"start_ms": s_ms, "end_ms": e_ms, "text": sent_text}]

    # Find internal acoustic pauses inside [s_ms + 300, e_ms - 300]
    inner_pauses = [p for p in all_silences if s_ms + 350 < p["mid_ms"] < e_ms - 350]
    total_chars = sum(max(1, len(c)) for c in final_chunks)
    out = []
    cur_t = s_ms
    acc = 0
    for idx, ch in enumerate(final_chunks):
        acc += len(ch)
        if idx == len(final_chunks) - 1:
            nxt_t = e_ms
        else:
            est = s_ms + (e_ms - s_ms) * (acc / total_chars)
            # Snap to nearest inner pause within +-900ms if clause ends with comma
            snap = None
            if ch.endswith(",") and inner_pauses:
                cand = min(inner_pauses, key=lambda p: abs(p["mid_ms"] - est))
                if abs(cand["mid_ms"] - est) < 1100 and cand["mid_ms"] > cur_t + 300:
                    snap = cand["mid_ms"]
            nxt_t = snap if snap is not None else est
        out.append({"start_ms": cur_t, "end_ms": nxt_t, "text": ch})
        cur_t = nxt_t
    return out


def main():
    raw = SCRIPT_PATH.read_text(encoding="utf-8").strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]

    sentences = []
    for p_idx, p_txt in enumerate(paragraphs):
        parts = [s.strip() for s in re.split(r"(?<=[।?!])\s+", p_txt) if s.strip()]
        for s_txt in parts:
            sentences.append({"paragraph": p_idx, "text": s_txt})

    total_ms = get_duration_ms(VOICE_WAV)
    all_silences = detect_silences(VOICE_WAV, min_dur=0.18)
    long_silences = [s for s in all_silences if s["dur_ms"] >= 450.0]
    print(f"Audio: {total_ms/1000:.2f}s | Sentences: {len(sentences)} | Long pauses (>=450ms): {len(long_silences)} | All pauses (>=180ms): {len(all_silences)}")

    sent_bounds = dp_align_sentences(sentences, long_silences, total_ms)

    # Aggregate paragraph bounds from aligned sentences
    para_meta = []
    for p_idx, p_txt in enumerate(paragraphs):
        idxs = [i for i, s in enumerate(sentences) if s["paragraph"] == p_idx]
        s_ms = 0.0 if p_idx == 0 else sent_bounds[idxs[0]][0]
        e_ms = total_ms if p_idx == len(paragraphs) - 1 else sent_bounds[idxs[-1]][1]
        para_meta.append({
            "index": p_idx,
            "start_ms": round(s_ms, 2),
            "end_ms": round(e_ms, 2),
            "duration_ms": round(e_ms - s_ms, 2),
            "text": p_txt,
        })
        print(f"  Para {p_idx+1:02d}: {s_ms/1000:6.2f}s -> {e_ms/1000:6.2f}s ({(e_ms-s_ms)/1000:5.2f}s) | {p_txt[:34]}...")

    # Build crisp Devanagari captions
    phrases = []
    for i, s in enumerate(sentences):
        s_ms, e_ms = sent_bounds[i]
        phrases.extend(split_sentence_to_captions(s["text"], s_ms, e_ms, all_silences))

    for i in range(len(phrases)):
        if i + 1 < len(phrases):
            gap = phrases[i + 1]["start_ms"] - phrases[i]["end_ms"]
            phrases[i]["end_ms"] += min(max(gap, 0.0), 220.0)
        else:
            phrases[i]["end_ms"] = min(phrases[i]["end_ms"] + 450.0, total_ms - 40.0)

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
    ASS_PATH.write_text("".join(lines), encoding="utf-8")

    sentence_meta = []
    for i, s in enumerate(sentences):
        s_ms, e_ms = sent_bounds[i]
        sentence_meta.append({
            "index": i,
            "paragraph": s["paragraph"],
            "start_ms": round(s_ms, 2),
            "end_ms": round(e_ms, 2),
            "duration_ms": round(e_ms - s_ms, 2),
            "text": s["text"],
        })

    TIMINGS_PATH.write_text(
        json.dumps(
            {
                "voice": "Audio Master Timeline",
                "total_ms": round(total_ms, 2),
                "total_seconds": round(total_ms / 1000.0, 2),
                "word_count": len(raw.split()),
                "paragraphs": para_meta,
                "sentences": sentence_meta,
                "phrases": phrases,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Updated timings.json & captions.ass ({len(phrases)} captions, {total_ms/1000:.2f}s)")


if __name__ == "__main__":
    main()
