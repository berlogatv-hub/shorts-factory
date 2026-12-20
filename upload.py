from __future__ import annotations

import base64
import json
import os
import sys
from pathlib import Path

from src.config import ROOT

SCOPES = ["https://www.googleapis.com/auth/youtube"]
WEB_REDIRECT = "http://localhost:8765/"
WEB_PORT = 8765


def _ensure_token() -> Path:
    token_path = ROOT / "token.json"
    if not token_path.exists():
        raw = (os.environ.get("YT_TOKEN") or "").strip()
        if raw:
            token_path.write_bytes(base64.b64decode(raw))
    return token_path


def _load_creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    token_path = _ensure_token()
    if not token_path.exists():
        raise RuntimeError(
            "token.json not found. Run once on your computer: python -m src.upload --auth"
        )
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError("Token is invalid — re-run auth (python -m src.upload --auth)")
    return creds


def service():
    from googleapiclient.discovery import build

    return build("youtube", "v3", credentials=_load_creds())


def upload_video(
    path,
    title: str,
    description: str,
    tags: list[str],
    publish_at: str | None = None,
    category_id: str = "20",
) -> str:
    """Uploads a video. With publish_at it goes up private and opens on schedule."""
    from googleapiclient.http import MediaFileUpload

    svc = service()
    status: dict = {
        "privacyStatus": "private" if publish_at else "public",
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status["publishAt"] = publish_at
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags,
            "categoryId": str(category_id),
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": status,
    }
    media = MediaFileUpload(str(path), mimetype="video/mp4", resumable=True, chunksize=4 * 1024 * 1024)
    request = svc.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


def client_kind(secret: Path) -> str:
    data = json.loads(secret.read_text(encoding="utf-8"))
    if "web" in data:
        return "web"
    if "installed" in data:
        return "desktop"
    raise SystemExit("client_secret.json is neither a Web nor a Desktop OAuth client.")


def auth_flow() -> None:
    """One-time local auth: opens a browser and saves token.json."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    secret = ROOT / "client_secret.json"
    if not secret.exists():
        raise SystemExit(
            "Put client_secret.json (OAuth client ID JSON) into the project root."
        )

    kind = client_kind(secret)
    print(f"Client type: {kind}")

    if kind == "web":
        print(
            "\nThis is a Web client, so Google needs a fixed redirect URI.\n"
            f"Add it in Google Cloud Console -> APIs & Services -> Credentials ->\n"
            f"your OAuth 2.0 Client ID -> Authorized redirect URIs:\n\n"
            f"    {WEB_REDIRECT}\n"
        )
        flow = InstalledAppFlow.from_client_secrets_file(
            str(secret), SCOPES, redirect_uri=WEB_REDIRECT
        )
        creds = flow.run_local_server(port=WEB_PORT, access_type="offline", prompt="consent")
    else:
        flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
        creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    token_path = ROOT / "token.json"
    token_path.write_text(creds.to_json(), encoding="utf-8")

    token_b64 = base64.b64encode(token_path.read_bytes()).decode()
    secret_b64 = base64.b64encode(secret.read_bytes()).decode()

    (ROOT / "SECRETS.txt").write_text(
        "YT_TOKEN:\n" + token_b64 + "\n\nYT_CLIENT_SECRET:\n" + secret_b64 + "\n",
        encoding="utf-8",
    )

    print("\n✅ token.json saved.")
    print("\n=== GitHub secret YT_TOKEN (base64) — copy the whole line: ===\n")
    print(token_b64)
    print("\n=== GitHub secret YT_CLIENT_SECRET (base64) — copy the whole line: ===\n")
    print(secret_b64)
    print("\nAlso saved to SECRETS.txt in the project folder.")


if __name__ == "__main__":
    if "--auth" in sys.argv:
        auth_flow()
    else:
        print("Usage: python -m src.upload --auth")
