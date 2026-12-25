"""Daily YouTube Shorts Automation Pipeline.

Runs video_engine.py to generate a fresh 30s Short, then uploads it
via youtube_uploader.py.
"""

import subprocess
import sys
from pathlib import Path

PYTHON = sys.executable
ROOT = Path(__file__).parent


def main():
    print("[1/2] Generating 30s Short...")
    subprocess.run([PYTHON, str(ROOT / "video_engine.py")], check=True)

    secrets = ROOT / "client_secrets.json"
    if not secrets.exists():
        print(
            "[2/2] Skipped YouTube upload: client_secrets.json not found. "
            "Place your Google Cloud OAuth 2.0 client_secrets.json in "
            f"{ROOT} and run youtube_uploader.py once to authorize."
        )
        return

    print("[2/2] Uploading to YouTube...")
    subprocess.run([PYTHON, str(ROOT / "youtube_uploader.py")], check=True)
    print("Daily pipeline complete!")


if __name__ == "__main__":
    main()
