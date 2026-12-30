"""Select, render, and upload one trend-informed kids Short per scheduled run."""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from kids_content import discover_trend_scores, select_daily_story


ROOT = Path(__file__).parent
EASTERN = ZoneInfo("America/New_York")
SCHEDULED_HOURS = (9, 12, 16, 20)


def scheduled_slot(now: datetime) -> int:
    local_now = now.astimezone(EASTERN)
    return min(
        range(len(SCHEDULED_HOURS)),
        key=lambda index: abs(
            local_now.hour * 60 + local_now.minute - SCHEDULED_HOURS[index] * 60
        ),
    )


def main():
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "YOUTUBE_API_KEY is not set. Add it as a GitHub Actions repository secret."
        )

    now = datetime.now().astimezone(EASTERN)
    trend_scores = discover_trend_scores(api_key, region_code="US")
    story = select_daily_story(trend_scores, now.date(), scheduled_slot(now))

    raw_dir = ROOT / "RAW video"
    raw_dir.mkdir(exist_ok=True)
    content_path = raw_dir / "current_kids_short.json"
    content_path.write_text(json.dumps(story, ensure_ascii=True), encoding="utf-8")
    print(f"Selected original kids story: {story['id']}")

    subprocess.run(
        [sys.executable, str(ROOT / "video_engine.py"), str(content_path)],
        check=True,
        cwd=ROOT,
    )

    secrets = ROOT / "client_secrets.json"
    if not secrets.exists():
        print(
            "[2/2] Skipped YouTube upload: client_secrets.json not found. "
            "Configure CLIENT_SECRETS_JSON and TOKEN_JSON in GitHub Actions."
        )
        return

    print("[2/2] Uploading original kids Short...")
    subprocess.run([sys.executable, str(ROOT / "youtube_uploader.py")], check=True, cwd=ROOT)
    print("Daily kids Shorts pipeline complete!")


if __name__ == "__main__":
    main()
