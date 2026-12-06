"""Standalone 100% free YouTube Data API v3 direct uploader (no Zapier or Antigravity needed)."""

import argparse
import http.server
import json
import os
import sys
import urllib.parse
import webbrowser
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from env_loader import load_env

CONFIG_DIR = ROOT_DIR / "config"
PROJECT_DIR = ROOT_DIR / "project"
OUTPUT_DIR = ROOT_DIR / "output"
TOKEN_FILE = CONFIG_DIR / "youtube_token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]


def load_client_config(secrets_path: Path) -> dict:
    data = json.loads(secrets_path.read_text(encoding="utf-8"))
    return data.get("installed") or data.get("web")


def authorize_interactive(secrets_path: Path) -> dict:
    """One-time browser OAuth2 authorization on localhost (choose @TheIslamicAncients)."""
    cfg = load_client_config(secrets_path)
    code_holder = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            code_holder["code"] = qs.get("code", [""])[0]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"YouTube authorization complete! You can close this tab.")

        def log_message(self, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    redirect_uri = f"http://127.0.0.1:{srv.server_port}"
    auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        + urllib.parse.urlencode({
            "client_id": cfg["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "access_type": "offline",
            "prompt": "consent",
        })
    )
    print("Opening browser for one-time YouTube channel authorization (@TheIslamicAncients)...")
    webbrowser.open(auth_url)
    srv.handle_request()
    srv.server_close()

    code = code_holder.get("code")
    if not code:
        raise RuntimeError("Authorization code not received.")

    r = requests.post(
        cfg.get("token_uri", "https://oauth2.googleapis.com/token"),
        data={
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=30,
    )
    r.raise_for_status()
    tok = r.json()
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    print(f"Saved reusable OAuth token to {TOKEN_FILE}")
    return tok


def get_access_token(secrets_path: Path) -> str:
    if not TOKEN_FILE.exists():
        tok = authorize_interactive(secrets_path)
        return tok["access_token"]

    tok = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    refresh = tok.get("refresh_token")
    if not refresh:
        tok = authorize_interactive(secrets_path)
        return tok["access_token"]

    cfg = load_client_config(secrets_path)
    r = requests.post(
        cfg.get("token_uri", "https://oauth2.googleapis.com/token"),
        data={
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "refresh_token": refresh,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    if not r.ok:
        tok = authorize_interactive(secrets_path)
        return tok["access_token"]
    new_tok = r.json()
    tok["access_token"] = new_tok["access_token"]
    TOKEN_FILE.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    return tok["access_token"]


def upload_video_resumable(access_token: str, mp4_path: Path, thumb_path: Path, metadata: dict, privacy: str = "public") -> str:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(mp4_path.stat().st_size),
        "X-Upload-Content-Type": "video/mp4",
    }
    body = {
        "snippet": {
            "title": metadata["title"],
            "description": metadata["description"],
            "tags": metadata["tags"],
            "categoryId": "27",
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers=headers,
        json=body,
        timeout=30,
    )
    init.raise_for_status()
    upload_url = init.headers["Location"]

    with mp4_path.open("rb") as f:
        up = requests.put(
            upload_url,
            headers={"Content-Type": "video/mp4"},
            data=f,
            timeout=600,
        )
    up.raise_for_status()
    video_id = up.json()["id"]

    if thumb_path.exists():
        th = requests.post(
            f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}",
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "image/jpeg"},
            data=thumb_path.read_bytes(),
            timeout=60,
        )
        th.raise_for_status()

    url = f"https://www.youtube.com/watch?v={video_id}"
    print(f"Published ({privacy}): {url}")
    return url


def main():
    load_env(ROOT_DIR)
    parser = argparse.ArgumentParser()
    parser.add_argument("--auth", action="store_true", help="Run one-time OAuth setup only")
    parser.add_argument("--video", type=str, default=str(OUTPUT_DIR / "latest_16x9.mp4"))
    parser.add_argument("--thumb", type=str, default=str(OUTPUT_DIR / "latest_thumbnail_youtube.jpg"))
    args = parser.parse_args()

    secrets = ROOT_DIR / os.environ.get("YOUTUBE_CLIENT_SECRETS", "config/client_secrets.json")
    if not secrets.exists():
        raise FileNotFoundError(
            f"Missing {secrets}. Download free Desktop OAuth JSON from Google Cloud Console "
            "(enable YouTube Data API v3) and save it there."
        )

    if args.auth:
        authorize_interactive(secrets)
        return

    sb = json.loads((PROJECT_DIR / "storyboard.json").read_text(encoding="utf-8"))
    meta = {
        "title": sb["youtube_title_hinglish"][:100],
        "description": sb["youtube_description_hinglish"],
        "tags": sb["youtube_tags"][:15],
    }
    token = get_access_token(secrets)
    privacy = os.environ.get("YOUTUBE_PRIVACY", "public")
    upload_video_resumable(token, Path(args.video), Path(args.thumb), meta, privacy=privacy)


if __name__ == "__main__":
    main()
