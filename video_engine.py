"""30-Second Vertical Cinematic Historical Warfare Documentary Engine.

Generates 6 UE5-style 9:16 scenes via Gemini API (GEMINI_API_KEY environment variable),
animates them with smooth Ken Burns camera motion + 3D tactical map overlays,
adds gold-highlighted synchronized subtitles + Edge TTS narration, and
encodes 1080x1920 @ 30 FPS MP4 via FFmpeg.
"""

import asyncio
import io
import json
import math
import os
import subprocess
import textwrap
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont

load_dotenv()

WIDTH, HEIGHT = 1080, 1920
FPS = 30
VOICE = "en-US-AndrewNeural"

HIGHLIGHT_WORDS = {
    "MISTAKE", "EVERYTHING", "UHUD", "ARCHERS", "KHALID", "EXPOSED",
    "REAR", "CRIMSON", "GOLD", "QURAYSH", "ATTACK", "VICTORY", "HILL",
}

UHUD_SCENES = [
    {
        "duration": 3.0,
        "text": "One mistake changed everything.",
        "overlay": "ONE MISTAKE CHANGED EVERYTHING.",
        "prompt": (
            "Unreal Engine 5 cinematic 9:16 vertical shot, extreme close-up of galloping seventh-century "
            "Arabian horses kicking up volumetric desert sand, revealing a nearly abandoned rocky hill in the background, "
            "physically realistic lighting, ray-traced shadows, no text, no modern objects"
        ),
        "zoom": (1.0, 1.12),
        "tactical": False,
    },
    {
        "duration": 5.0,
        "text": "At Mount Uhud, the Muslim army advanced while archers guarded a vulnerable rocky pass.",
        "overlay": "",
        "prompt": (
            "Unreal Engine 5 3D aerial cinematic reconstruction of Mount Uhud in seventh-century Arabia, "
            "Muslim army in authentic chainmail, leather armour, turbans, round shields and spears advancing, "
            "archers stationed on a small rocky hill guarding the flank, volumetric dust, no text"
        ),
        "zoom": (1.08, 1.0),
        "tactical": False,
    },
    {
        "duration": 5.0,
        "text": "Believing the battle was already won, most archers abandoned their assigned positions.",
        "overlay": "",
        "prompt": (
            "Unreal Engine 5 cinematic shot of seventh-century Arabian archers descending from a rocky desert hill, "
            "leaving the pass nearly empty, authentic leather armour, bows, spears, golden afternoon dust, "
            "physically realistic lighting, no text"
        ),
        "zoom": (1.0, 1.10),
        "tactical": False,
    },
    {
        "duration": 6.0,
        "text": "Khalid ibn al-Walid spotted the exposed route and swept his cavalry around the hill.",
        "overlay": "",
        "prompt": (
            "Unreal Engine 5 cinematic shot from behind a seventh-century Arabian commander in steel helmet "
            "and earth-toned cloak on a dark brown horse, observing an exposed rocky mountain pass below, "
            "cavalry waiting in desert dust, no face visible, no text"
        ),
        "zoom": (1.05, 1.15),
        "tactical": True,
    },
    {
        "duration": 7.0,
        "text": "Cavalry charged into the exposed rear as Quraysh forces renewed their attack from the front.",
        "overlay": "",
        "prompt": (
            "Unreal Engine 5 cinematic low-angle shot of seventh-century Arabian cavalry charging through "
            "volumetric desert dust clouds, authentic chainmail, steel helmets, round shields and spears, "
            "dramatic ray-traced sunlight, no graphic gore, no text"
        ),
        "zoom": (1.0, 1.14),
        "tactical": False,
    },
    {
        "duration": 4.0,
        "text": "The rear attack turned victory into chaos.",
        "overlay": "THE REAR ATTACK.",
        "prompt": (
            "Unreal Engine 5 cinematic overhead aerial view of Mount Uhud desert battlefield at dusk, "
            "highlighting a rocky hill and sweeping cavalry dust trails across the valley, "
            "dramatic shadows, no text"
        ),
        "zoom": (1.12, 1.0),
        "tactical": True,
    },
]

META = {
    "title": "Battle of Uhud: One Mistake Changed Everything #Shorts",
    "description": (
        "625 AD — At Mount Uhud, one tactical mistake exposed the rear flank, "
        "and Khalid ibn al-Walid's cavalry changed the course of the battle.\n\n"
        "Subscribe for more 3D historical warfare documentaries!\n\n"
        "#BattleOfUhud #KhalidIbnAlWalid #History #MilitaryHistory #IslamicHistory #Shorts"
    ),
    "tags": [
        "Battle of Uhud",
        "Khalid ibn al-Walid",
        "Military History",
        "Islamic History",
        "Ancient Warfare",
        "3D History",
        "Historical Documentary",
        "History Shorts",
        "Shorts",
    ],
}


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"]
        if bold
        else ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def generate_scene_image(client: genai.Client, idx: int, prompt: str, out_dir: Path) -> Image.Image:
    img_path = out_dir / f"uhud_scene_{idx}.png"
    try:
        res = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"],
            ),
        )
        for part in res.candidates[0].content.parts:
            if part.inline_data is not None:
                img = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
                img = img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
                img.save(img_path)
                return img
        raise RuntimeError("No image returned in response")
    except Exception as e:
        print(f"Image gen fallback for scene {idx} ({e})")
        if img_path.exists():
            return Image.open(img_path).convert("RGB")
        img = Image.new("RGB", (WIDTH, HEIGHT), (28, 20, 14))
        img.save(img_path)
        return img


async def generate_scene_audio(idx: int, text: str, out_dir: Path) -> Path:
    audio_path = out_dir / f"uhud_audio_{idx}.mp3"
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate="+6%")
            await communicate.save(str(audio_path))
            return audio_path
        except Exception:
            if attempt == 2:
                raise
            await asyncio.sleep(1.5)
    return audio_path


def draw_tactical_overlay(draw: ImageDraw.ImageDraw, progress: float):
    """Draw animated gold & crimson 3D tactical markers and sweeping cavalry arrow."""
    # Gold Muslim army marker
    draw.rounded_rectangle([180, 720, 420, 780], radius=12, fill=(212, 165, 32), outline=(255, 255, 255), width=3)
    draw.text((205, 735), "MUSLIM ARMY", font=load_font(26), fill=(10, 10, 10))

    # Crimson Quraysh cavalry sweeping arrow
    pts = [(780, 1100), (880, 900), (760, 680), (480, 640)]
    n = max(2, int(len(pts) * min(1.0, progress + 0.25)))
    draw.line(pts[:n], fill=(220, 38, 38), width=14)
    lx, ly = pts[n - 1]
    draw.ellipse([lx - 18, ly - 18, lx + 18, ly + 18], fill=(220, 38, 38), outline=(255, 255, 255), width=3)


def draw_subtitles(draw: ImageDraw.ImageDraw, text: str):
    """Draw bold centered subtitles with important words highlighted in gold."""
    font = load_font(54, bold=True)
    lines = textwrap.wrap(text, width=24)
    y = 1340
    for line in lines:
        words = line.split(" ")
        total_w = sum(draw.textbbox((0, 0), w + " ", font=font)[2] for w in words)
        x = (WIDTH - total_w) // 2
        for w in words:
            clean = w.strip(".,!?:;").upper()
            color = (250, 204, 21) if clean in HIGHLIGHT_WORDS else (255, 255, 255)
            draw.text((x + 3, y + 3), w + " ", font=font, fill=(0, 0, 0))
            draw.text((x, y), w + " ", font=font, fill=color)
            x += draw.textbbox((0, 0), w + " ", font=font)[2]
        y += 72


async def build_video():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to the environment or configure "
            "the GEMINI_API_KEY GitHub Actions repository secret."
        )

    client = genai.Client(api_key=api_key)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    raw_dir = Path("RAW video")
    export_dir = Path("Export")
    raw_dir.mkdir(exist_ok=True)
    export_dir.mkdir(exist_ok=True)

    (export_dir / "latest_meta.json").write_text(json.dumps(META), encoding="utf-8")

    # Generate images & audio
    scene_imgs = [generate_scene_image(client, i, s["prompt"], raw_dir) for i, s in enumerate(UHUD_SCENES)]
    audio_files = [await generate_scene_audio(i, s["text"], raw_dir) for i, s in enumerate(UHUD_SCENES)]

    concat_list = raw_dir / "uhud_audio_list.txt"
    concat_list.write_text(
        "\n".join(f"file '{ap.resolve().as_posix()}'" for ap in audio_files),
        encoding="utf-8",
    )
    full_audio = raw_dir / "uhud_full_voiceover.mp3"
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(full_audio)],
        check=True,
        capture_output=True,
    )

    out_video = export_dir / "AI_War_30s_Short.mp4"
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-", "-i", str(full_audio),
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-t", "30",
        str(out_video),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    for scene, base_img in zip(UHUD_SCENES, scene_imgs):
        n_frames = int(round(scene["duration"] * FPS))
        z0, z1 = scene["zoom"]
        for f in range(n_frames):
            p = f / max(1, n_frames - 1)
            scale = z0 + (z1 - z0) * p
            nw, nh = int(WIDTH * scale), int(HEIGHT * scale)
            resized = base_img.resize((nw, nh), Image.Resampling.BILINEAR)
            left = (nw - WIDTH) // 2
            top = (nh - HEIGHT) // 2
            frame = resized.crop((left, top, left + WIDTH, top + HEIGHT))

            draw = ImageDraw.Draw(frame)
            if scene["tactical"]:
                draw_tactical_overlay(draw, p)
            if scene["overlay"]:
                draw_subtitles(draw, scene["overlay"])
            else:
                draw_subtitles(draw, scene["text"])

            proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    err = proc.stderr.read()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {err.decode(errors='ignore')}")
    print(f"SUCCESS: Rendered {out_video} (30.00s)")


if __name__ == "__main__":
    asyncio.run(build_video())
