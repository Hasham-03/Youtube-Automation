"""YouTube Shorts Auto-Uploader using YouTube Data API v3.

Requires:
  pip install google-api-python-client google-auth-oauthlib
  and a `client_secrets.json` file from Google Cloud Console (OAuth 2.0 Desktop App).
"""

import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_authenticated_service():
    creds = None
    token_path = Path("token.json")
    secrets_path = Path("client_secrets.json")

    if not secrets_path.exists():
        raise FileNotFoundError(
            "Missing client_secrets.json. Download OAuth 2.0 Desktop credentials "
            "from Google Cloud Console (YouTube Data API v3) and place it in this folder."
        )

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_video(
    file_path: str,
    title: str,
    description: str,
    tags: list[str],
    privacy_status: str = "public",
):
    youtube = get_authenticated_service()
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "28",  # Science & Technology
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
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
    video_file = "Export/AI_War_30s_Short.mp4"
    if not os.path.exists(video_file):
        raise FileNotFoundError(f"Video not found: {video_file}")

    upload_video(
        file_path=video_file,
        title="The Global AI War: USA vs China (OpenAI, Claude, Kimi) #Shorts",
        description=(
            "The biggest war on Earth right now isn't fought with tanks—it's fought with AI.\n\n"
            "🇺🇸 Team USA: OpenAI & Claude\n"
            "🇨🇳 Team China: Kimi & DeepSeek\n\n"
            "Who wins the trillion-dollar AI race? Drop your pick in the comments!\n\n"
            "#AI #AIWar #OpenAI #Claude #Kimi #DeepSeek #TechNews #ArtificialIntelligence #FutureTech #Shorts"
        ),
        tags=[
            "AI",
            "Artificial Intelligence",
            "AI War",
            "OpenAI",
            "ChatGPT",
            "Claude AI",
            "Kimi AI",
            "DeepSeek",
            "USA vs China",
            "AI Race 2026",
            "Tech News",
            "Future Tech",
            "Machine Learning",
            "Tech Shorts",
            "Shorts",
        ],
        privacy_status="public",
    )
