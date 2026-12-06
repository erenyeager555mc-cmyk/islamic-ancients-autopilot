"""Publish finished MP4 + thumbnail to a GitHub Release and prepend an item to feed.xml."""

import datetime
import email.utils
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT_DIR = ROOT / "project"
OUTPUT_DIR = ROOT / "output"
FEED_PATH = ROOT / "feed.xml"


def make_release_mp4(src_mp4: Path, dst_mp4: Path):
    """Ensure MP4 is compact (< 48 MB) at 1080p 30fps for fast reliable Zapier download."""
    if src_mp4.stat().st_size <= 48 * 1024 * 1024:
        dst_mp4.write_bytes(src_mp4.read_bytes())
        return
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src_mp4),
            "-c:v", "libx264", "-preset", "fast", "-crf", "24", "-maxrate", "850k", "-bufsize", "1700k",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
            "-movflags", "+faststart", str(dst_mp4),
        ],
        check=True,
    )


def update_feed_xml(repo: str, tag: str, title: str, description: str, tags: list[str], video_url: str, thumb_url: str):
    ET.register_namespace("media", "http://search.yahoo.com/mrss/")
    tree = ET.parse(FEED_PATH)
    channel = tree.getroot().find("channel")

    item = ET.Element("item")
    ET.SubElement(item, "title").text = title
    ET.SubElement(item, "description").text = description
    ET.SubElement(item, "link").text = thumb_url
    ET.SubElement(item, "guid", isPermaLink="false").text = tag
    ET.SubElement(item, "pubDate").text = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    ET.SubElement(item, "enclosure", url=video_url, type="video/mp4", length=str((OUTPUT_DIR / "final_video.mp4").stat().st_size))
    ET.SubElement(item, "{http://search.yahoo.com/mrss/}thumbnail", url=thumb_url)
    ET.SubElement(item, "thumbnail", url=thumb_url)
    ET.SubElement(item, "tags").text = ", ".join(tags)

    # Insert new item right after channel header elements
    existing_items = channel.findall("item")
    insert_idx = list(channel).index(existing_items[0]) if existing_items else len(list(channel))
    channel.insert(insert_idx, item)

    # Keep latest 20 items
    for old in channel.findall("item")[20:]:
        channel.remove(old)

    ET.indent(tree, space="  ")
    tree.write(FEED_PATH, encoding="utf-8", xml_declaration=True)


def main():
    repo = os.environ.get("GITHUB_REPOSITORY", "erenyeager555mc-cmyk/islamic-ancients-autopilot")
    src_mp4 = OUTPUT_DIR / "latest_16x9.mp4"
    rel_mp4 = OUTPUT_DIR / "final_video.mp4"
    rel_jpg = OUTPUT_DIR / "thumbnail.jpg"
    src_jpg = OUTPUT_DIR / "latest_thumbnail_youtube.jpg"

    make_release_mp4(src_mp4, rel_mp4)
    rel_jpg.write_bytes(src_jpg.read_bytes())

    sb = json.loads((PROJECT_DIR / "storyboard.json").read_text(encoding="utf-8"))
    title = sb["youtube_title_hinglish"][:100]
    description = sb["youtube_description_hinglish"]
    tags = sb.get("youtube_tags", [])[:12]

    tag = datetime.datetime.now(datetime.timezone.utc).strftime("video-%Y-%m-%d-%H%M")
    subprocess.run(
        [
            "gh", "release", "create", tag,
            str(rel_mp4), str(rel_jpg),
            "-R", repo,
            "--title", title,
            "--notes", f"Automated release for {tag}",
        ],
        check=True,
    )

    video_url = f"https://github.com/{repo}/releases/download/{tag}/final_video.mp4"
    thumb_url = f"https://github.com/{repo}/releases/download/{tag}/thumbnail.jpg"
    update_feed_xml(repo, tag, title, description, tags, video_url, thumb_url)
    print(f"Published GitHub release {tag} and updated feed.xml -> {video_url}")


if __name__ == "__main__":
    main()
