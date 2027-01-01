"""Render a short original kids cartoon from a story JSON file."""

import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont


WIDTH, HEIGHT = 1080, 1920
FPS = 30
VOICE = "en_US-joe-medium"
ROOT = Path(__file__).parent
PIPER_DATA_DIR = ROOT / "RAW video" / "piper_models"


def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_caption(draw: ImageDraw.ImageDraw, text: str):
    font = load_font(58)
    lines = textwrap.wrap(text, width=25)
    y = 1590 - max(0, len(lines) - 1) * 70
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        x = (WIDTH - (bbox[2] - bbox[0])) // 2
        draw.text((x + 3, y + 3), line, font=font, fill=(16, 20, 32))
        draw.text((x, y), line, font=font, fill=(255, 255, 255))
        y += 70


def generate_audio(text: str, audio_path: Path):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "piper_tts",
            "--data-dir",
            str(PIPER_DATA_DIR),
            "-m",
            VOICE,
            "-f",
            str(audio_path),
            "--",
            text,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Piper failed to synthesize {audio_path.name}.\n"
            f"stdout:\n{result.stdout[-2000:]}\n"
            f"stderr:\n{result.stderr[-2000:]}"
        )


def probe_audio_duration(ffmpeg: str, audio_path: Path) -> float:
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(audio_path), "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    match = re.search(
        r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
        result.stderr,
    )
    if not match:
        raise RuntimeError(f"Could not read audio duration for {audio_path.name}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def validate_content(content: dict):
    scenes = content.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != 3:
        raise ValueError("A Short must contain exactly three scenes.")
    for scene in scenes:
        if not scene.get("narration") or not scene.get("caption"):
            raise ValueError("Every scene needs narration and a caption.")


def render_blender_scenes(content_path: Path, raw_dir: Path):
    blender = os.getenv("BLENDER_EXECUTABLE", "blender")
    renderer = ROOT / "blender_renderer.py"
    result = subprocess.run(
        [
            blender,
            "--background",
            "--factory-startup",
            "--python-exit-code", "1",
            "--python",
            str(renderer),
            "--",
            "--content",
            str(content_path),
            "--output-dir",
            str(raw_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            "Blender CPU render failed.\n"
            f"stdout:\n{result.stdout[-4000:]}\n"
            f"stderr:\n{result.stderr[-4000:]}"
        )


def build_video(content_path: Path):
    content = json.loads(content_path.read_text(encoding="utf-8"))
    validate_content(content)

    raw_dir = ROOT / "RAW video"
    export_dir = ROOT / "Export"
    raw_dir.mkdir(exist_ok=True)
    export_dir.mkdir(exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    story_id = content["id"]

    audio_files = []
    scene_durations = []
    for index, scene in enumerate(content["scenes"]):
        audio_path = raw_dir / f"{story_id}_voice_{index}.wav"
        generate_audio(scene["narration"], audio_path)
        audio_files.append(audio_path)
        scene_durations.append(probe_audio_duration(ffmpeg, audio_path) + 0.35)

    full_audio = raw_dir / f"{story_id}_voiceover.wav"
    concat_list = raw_dir / f"{story_id}_audio_list.txt"
    concat_list.write_text(
        "\n".join(f"file '{path.resolve().as_posix()}'" for path in audio_files),
        encoding="utf-8",
    )
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(full_audio),
        ],
        check=True,
        capture_output=True,
    )

    render_blender_scenes(content_path.resolve(), raw_dir.resolve())
    total_duration = sum(scene_durations)
    if total_duration > 30:
        scale = 30 / total_duration
        scene_durations = [duration * scale for duration in scene_durations]

    video_path = export_dir / "AI_War_30s_Short.mp4"
    command = [
        ffmpeg,
        "-loglevel", "error",
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(full_audio),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-t",
        str(sum(scene_durations)),
        str(video_path),
    ]
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if process.stdin is None:
        raise RuntimeError("FFmpeg did not open its raw-video input.")

    for index, (scene, duration) in enumerate(zip(content["scenes"], scene_durations)):
        # Two seconds of 3D poses at 12 fps, played on a 30 fps timeline.
        poses = []
        for sample in range(24):
            with Image.open(raw_dir / f"cartoon_scene_{index}_{sample}.png") as pose:
                poses.append(pose.convert("RGB"))
        frame_count = max(1, round(duration * FPS))
        start_zoom, end_zoom = (1.0, 1.08) if index % 2 == 0 else (1.08, 1.0)
        for frame_index in range(frame_count):
            progress = frame_index / max(1, frame_count - 1)
            zoom = start_zoom + (end_zoom - start_zoom) * progress
            base_image = poses[(frame_index * 12 // FPS) % len(poses)]
            scaled = base_image.resize(
                (round(WIDTH * zoom), round(HEIGHT * zoom)),
                Image.Resampling.BILINEAR,
            )
            left = (scaled.width - WIDTH) // 2
            top = (scaled.height - HEIGHT) // 2
            frame = scaled.crop((left, top, left + WIDTH, top + HEIGHT))
            draw_caption(ImageDraw.Draw(frame), scene["caption"])
            process.stdin.write(frame.tobytes())

    process.stdin.close()
    stderr = process.stderr.read() if process.stderr else b""
    return_code = process.wait()
    if return_code:
        raise RuntimeError(f"FFmpeg failed: {stderr.decode(errors='replace')[-4000:]}")

    meta = {
        "title": content["title"],
        "description": content["description"],
        "tags": content["tags"],
    }
    (export_dir / "latest_meta.json").write_text(
        json.dumps(meta, ensure_ascii=True),
        encoding="utf-8",
    )
    print(f"SUCCESS: Rendered original kids Short {video_path}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python video_engine.py CONTENT_JSON")
    build_video(Path(sys.argv[1]))
