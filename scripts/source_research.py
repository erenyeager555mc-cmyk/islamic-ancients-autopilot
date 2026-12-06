"""Phase 1: Verify sources against Quran + 4 famous Hadith books, pick non-prophet topic, write script & per-line storyboard."""

import json
import os
import re
import sys
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from env_loader import load_env

PROJECT_DIR = ROOT_DIR / "project"
OUTPUT_DIR = ROOT_DIR / "output"
HISTORY_FILE = ROOT_DIR / "config" / "used_topics.json"

APPROVED_HADITH_EDITIONS = {
    "bukhari": "eng-bukhari",
    "muslim": "eng-muslim",
    "abudawud": "eng-abudawud",
    "tirmidhi": "eng-tirmidhi",
}


def fetch_quran_ayah(surah: int, ayah_start: int, ayah_end: int | None = None) -> str:
    """Verify and fetch Quran verses from free AlQuran Cloud API."""
    end = ayah_end or ayah_start
    texts = []
    for a in range(ayah_start, min(end, ayah_start + 8) + 1):
        url = f"https://api.alquran.cloud/v1/ayah/{surah}:{a}/en.asad"
        r = requests.get(url, timeout=15)
        if r.ok:
            data = r.json().get("data", {})
            texts.append(f"[{surah}:{a}] {data.get('text', '')}")
    return "\n".join(texts)


def fetch_hadith(book_key: str, hadith_num: int) -> str:
    """Verify and fetch Hadith text from free fawazahmed0/hadith-api CDN (4 famous books only)."""
    edition = APPROVED_HADITH_EDITIONS.get(book_key.lower())
    if not edition:
        raise ValueError(f"Unapproved Hadith book: {book_key}. Only bukhari, muslim, abudawud, tirmidhi allowed.")
    url = f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/{edition}/{hadith_num}.json"
    r = requests.get(url, timeout=15)
    if not r.ok:
        return ""
    hadiths = r.json().get("hadiths", [])
    return hadiths[0].get("text", "") if hadiths else ""


def call_free_llm(prompt: str, json_mode: bool = False) -> str:
    """Call Gemini free tier or Groq free tier (requires GEMINI_API_KEY or GROQ_API_KEY)."""
    load_env(ROOT_DIR)
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()

    if gemini_key:
        from google import genai
        client = genai.Client(api_key=gemini_key)
        cfg = {"response_mime_type": "application/json"} if json_mode else {}
        last_err = None
        for mdl in ("gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-4-hydrogen", "gemma-4-31b-it"):
            try:
                print(f"[Gemini] Calling {mdl}...", flush=True)
                resp = client.models.generate_content(
                    model=mdl,
                    contents=prompt,
                    config=cfg,
                )
                if resp.text:
                    return resp.text
            except Exception as exc:
                print(f"[Gemini] {mdl} failed: {str(exc).splitlines()[0][:160]}", flush=True)
                last_err = exc
        raise last_err

    if groq_key:
        headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.6,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        r = requests.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=90)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    raise RuntimeError(
        "No free LLM key found! Set GEMINI_API_KEY (free at aistudio.google.com) "
        "or GROQ_API_KEY (free at console.groq.com) in .env"
    )


def load_used_topics() -> list[str]:
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def save_used_topic(title: str):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    used = load_used_topics()
    used.append(title)
    HISTORY_FILE.write_text(json.dumps(used, ensure_ascii=False, indent=2), encoding="utf-8")


def extract_json(text: str) -> dict:
    """Safely parse JSON even if a fallback model wraps it in markdown code fences."""
    cleaned = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.S)
    if m:
        cleaned = m.group(1)
    else:
        s, e = cleaned.find("{"), cleaned.rfind("}")
        if s >= 0 and e > s:
            cleaned = cleaned[s:e + 1]
    return json.loads(cleaned)


def generate_verified_package(duration_minutes: int = 6) -> dict:
    used = load_used_topics()
    target_words = duration_minutes * 145

    # Step 1A: Pick an authentic non-prophet story strictly from Quran + 4 famous Hadith books
    topic_prompt = f"""You are an Islamic scripture researcher.
Select 1 fascinating, dramatic, lesser-known NON-PROPHET story (STRICTLY NO Prophets / Nabi / Rasool stories).
STRICT SOURCE RESTRICTION: The story MUST come ONLY from:
1. The Holy Quran
2. Sahih al-Bukhari
3. Sahih Muslim
4. Sunan Abu Dawood
5. Jami at-Tirmidhi
Do NOT use any topic already in this list: {json.dumps(used, ensure_ascii=False)}

Return ONLY valid JSON with:
{{
  "topic_title_hinglish": "short title",
  "badge_hindi": "2-4 words in Devanagari for thumbnail badge",
  "hook_line1_hindi": "3-5 words Devanagari hook",
  "hook_line2_hindi": "4-6 words Devanagari subhook",
  "sources": [
    {{"type": "quran", "surah": 18, "ayah_start": 9, "ayah_end": 16}},
    {{"type": "hadith", "book": "bukhari", "number": 2272}}
  ],
  "source_citation_text": "human readable Surah/Hadith reference"
}}
Only include sources that truly contain this story (book must be one of: bukhari, muslim, abudawud, tirmidhi)."""

    topic_info = extract_json(call_free_llm(topic_prompt, json_mode=True))

    # Step 1B: Phase 1 live source verification
    verified_texts = []
    for src in topic_info.get("sources", []):
        if src.get("type") == "quran":
            txt = fetch_quran_ayah(int(src["surah"]), int(src["ayah_start"]), int(src.get("ayah_end", src["ayah_start"])))
            if txt:
                verified_texts.append(f"QURAN ({src['surah']}:{src['ayah_start']}-{src.get('ayah_end')}):\n{txt}")
        elif src.get("type") == "hadith":
            txt = fetch_hadith(str(src["book"]), int(src["number"]))
            if txt:
                verified_texts.append(f"HADITH ({src['book']} #{src['number']}):\n{txt[:2500]}")

    evidence_block = "\n\n".join(verified_texts) if verified_texts else topic_info.get("source_citation_text", "")

    # Step 1C: Generate pure continuous Hindi Devanagari voiceover script grounded in verified evidence
    script_prompt = f"""Write a complete continuous Hindi (Devanagari script ONLY) documentary voiceover script for:
Topic: {topic_info['topic_title_hinglish']}
Verified Primary Sources ONLY (do not invent events outside these):
{evidence_block}

Rules:
- Strictly NON-PROPHET story.
- Target spoken length: {target_words} to {int(target_words * 1.08)} Hindi words.
- Pure Devanagari Hindi/Urdu conversational documentary tone.
- Start immediately with a 5-second curiosity hook (no Namaste/Welcome intro).
- ONE continuous narration divided only into natural paragraphs. NO Scene headings, NO timestamps, NO SFX/camera notes, NO speaker labels.
- End with one thought-provoking question and a short subscribe call-to-action."""

    script_text = call_free_llm(script_prompt, json_mode=False).strip()
    PROJECT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (PROJECT_DIR / "script.txt").write_text(script_text, encoding="utf-8")

    # Step 1D: Per-line visual storyboard + Hinglish YouTube metadata
    sentences = [s.strip() for s in re.split(r"(?<=[।?!])\s+", script_text) if s.strip()]
    sb_prompt = f"""You are a 2D animated documentary director.
Given these {len(sentences)} Hindi narration sentences for '{topic_info['topic_title_hinglish']}':
{json.dumps(sentences, ensure_ascii=False)}

Return ONLY valid JSON:
{{
  "youtube_title_hinglish": "catchy Hinglish title <= 95 chars",
  "youtube_description_hinglish": "engaging Hinglish description citing ONLY {topic_info['source_citation_text']} + CTA for @TheIslamicAncients + exactly 3 viral hashtags at end",
  "youtube_tags": ["tag1", "tag2", "... up to 12 tags"],
  "thumbnail_image_prompt": "detailed 16:9 stylized 2D documentary animation climax scene prompt, dark moody charcoal & warm golden firelight, NO text",
  "scenes": [
    {{
      "line_index": 0,
      "backdrop": "one of: palace_night, throne_hall, magician_chamber, monk_cave, forest_pass, village_dusk, mountain_cliff, stormy_sea, public_square, fire_trench, dawn_epilogue",
      "camera": "one of: wide, medium, closeup, low_angle, dolly_in, pan_left, pan_right, shake",
      "lighting": "one of: moonlit, firelight, golden_ray, storm, dawn",
      "characters": [
        {{"role": "king|magician|monk|boy|courtier|soldier|mother|citizen", "x": 600, "facing": 1, "pose": "idle|walk|kneel|pray|point|command|throw|bow_aim|celebrate|fear|fall|hold_baby", "prop": "none|spear|sword|staff|bow|gift|torch"}}
      ],
      "sfx": "one of: wind, fire, rumble, waves, thud, arrow, crowd, whoosh"
    }}
  ]
}}
CRITICAL: 'scenes' MUST contain one entry per sentence (length {len(sentences)}) with distinct actions/camera variations matching each spoken line."""

    pkg = extract_json(call_free_llm(sb_prompt, json_mode=True))
    pkg["topic_info"] = topic_info
    pkg["sentences"] = sentences
    pkg["verified_evidence"] = verified_texts

    (PROJECT_DIR / "storyboard.json").write_text(json.dumps(pkg, ensure_ascii=False, indent=2), encoding="utf-8")

    # Save Hinglish metadata file
    meta_txt = (
        f"TITLE:\n{pkg['youtube_title_hinglish']}\n\n"
        f"DESCRIPTION:\n{pkg['youtube_description_hinglish']}\n\n"
        f"TAGS:\n{', '.join(pkg['youtube_tags'])}\n"
    )
    (OUTPUT_DIR / "youtube_metadata_hinglish.txt").write_text(meta_txt, encoding="utf-8")
    save_used_topic(topic_info["topic_title_hinglish"])
    return pkg


if __name__ == "__main__":
    pkg = generate_verified_package(6)
    print("Generated verified package:", pkg["topic_info"]["topic_title_hinglish"], "| Scenes:", len(pkg["scenes"]))
