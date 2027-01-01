"""YouTube Shorts Auto-Uploader using YouTube Data API v3.

Requires:
  pip install google-api-python-client google-auth-oauthlib
  and a `client_secrets.json` file from Google Cloud Console (OAuth 2.0 Desktop App).
"""

import json
import os
import sys
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def authorize(renew=False):
    creds = None
    token_path = Path("token.json")
    secrets_path = Path("client_secrets.json")

    if not secrets_path.exists():
        raise FileNotFoundError(
            "Missing client_secrets.json. Download OAuth 2.0 Desktop credentials "
            "from Google Cloud Console (YouTube Data API v3) and place it in this folder."
        )

    if token_path.exists() and not renew:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except RefreshError as exc:
                if "invalid_grant" not in str(exc):
                    raise
                raise SystemExit("YouTube access expired or revoked. Run python youtube_uploader.py --renew locally and replace the TOKEN_JSON Actions secret.") from None
        else:
            if os.getenv("GITHUB_ACTIONS"):
                raise SystemExit("Missing usable TOKEN_JSON. Run python youtube_uploader.py --renew locally.")
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds


def get_authenticated_service():
    creds = authorize()
    return build("youtube", "v3", credentials=creds)


def upload_video(
    file_path: str,
    title: str,
    description: str,
    tags: list[str],
    privacy_status: str = "public",
    made_for_kids: bool = False,
    category_id: str = "28",
):
    youtube = get_authenticated_service()
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": made_for_kids,
        },
    }
    media = MediaFileUpload(file_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")

    print(f"Uploaded! Video ID: https://youtube.com/shorts/{response['id']}")
    return response


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1:] not in (["--renew"], ["--check"]):
            raise SystemExit("Use --renew or --check")
        authorize(renew=sys.argv[1] == "--renew")
        print("Authorized. No video uploaded.")
        sys.exit(0)
    video_file = "Export/AI_War_30s_Short.mp4"
    if not os.path.exists(video_file):
        raise FileNotFoundError(f"Video not found: {video_file}")

    meta_path = Path("Export/latest_meta.json")
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        title = meta["title"]
        description = meta["description"]
        tags = meta["tags"]
    else:
        title = "The First King in History Who Built an Empire #Shorts"
        description = "#History #AncientHistory #Shorts"
        tags = ["History", "Ancient History", "Shorts"]

    upload_video(
        file_path=video_file,
        title=title,
        description=description,
        tags=tags,
        privacy_status="public",
        made_for_kids=True,
        category_id="1",
    )
