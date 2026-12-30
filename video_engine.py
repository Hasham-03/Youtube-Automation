"""30-Second Vertical Cinematic Historical Warfare Documentary Engine.

Draws six 9:16 battlefield scenes locally, animates them with smooth Ken Burns
camera motion and tactical map overlays,
adds gold-highlighted synchronized subtitles + Edge TTS narration, and
encodes 1080x1920 @ 30 FPS MP4 via FFmpeg.
"""

import asyncio
import json
import os
import random
import subprocess
import textwrap
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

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
        "zoom": (1.0, 1.12),
        "tactical": False,
    },
    {
        "duration": 5.0,
        "text": "At Mount Uhud, the Muslim army advanced while archers guarded a vulnerable rocky pass.",
        "overlay": "",
        "zoom": (1.08, 1.0),
        "tactical": False,
    },
    {
        "duration": 5.0,
        "text": "Believing the battle was already won, most archers abandoned their assigned positions.",
        "overlay": "",
        "zoom": (1.0, 1.10),
        "tactical": False,
    },
    {
        "duration": 6.0,
        "text": "Khalid ibn al-Walid spotted the exposed route and swept his cavalry around the hill.",
        "overlay": "",
        "zoom": (1.05, 1.15),
        "tactical": True,
    },
    {
        "duration": 7.0,
        "text": "Cavalry charged into the exposed rear as Quraysh forces renewed their attack from the front.",
        "overlay": "",
        "zoom": (1.0, 1.14),
        "tactical": False,
    },
    {
        "duration": 4.0,
        "text": "The rear attack turned victory into chaos.",
        "overlay": "THE REAR ATTACK.",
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


def generate_scene_image(idx: int, out_dir: Path) -> Image.Image:
    img_path = out_dir / f"uhud_scene_{idx}.png"
    rng = random.Random(idx)
    img = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)
    horizon = 1080
    sky_top = (24, 31, 43)
    sunset = (191, 111, 53)
    ground = (80, 46, 34)

    for y in range(HEIGHT):
        if y < horizon:
            start, end = sky_top, sunset
            progress = y / horizon
        else:
            start, end = sunset, ground
            progress = (y - horizon) / (HEIGHT - horizon)
        color = tuple(
            round(first + (last - first) * progress)
            for first, last in zip(start, end)
        )
        draw.line((0, y, WIDTH, y), fill=color)

    sun_x = 230 + (idx * 137) % 620
    sun_y = 500 + (idx % 3) * 80
    draw.ellipse(
        (sun_x - 150, sun_y - 150, sun_x + 150, sun_y + 150),
        fill=(239, 177, 101),
    )

    for base_y, rise, color in (
        (1210, 260, (82, 72, 67)),
        (1320, 190, (58, 55, 51)),
    ):
        ridge = [(0, base_y)]
        for x in range(0, WIDTH + 100, 100):
            ridge.append((x, base_y - rng.randint(rise // 3, rise)))
        ridge.extend(((WIDTH, HEIGHT), (0, HEIGHT)))
        draw.polygon(ridge, fill=color)

    draw.polygon(
        [(0, 1510), (200, 1390), (470, 1470), (760, 1360),
         (WIDTH, 1460), (WIDTH, HEIGHT), (0, HEIGHT)],
        fill=(104, 62, 39),
    )

    for _ in range(55):
        x = rng.randrange(WIDTH)
        y = rng.randrange(850, 1570)
        radius = rng.randrange(2, 7)
        shade = rng.randrange(135, 205)
        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            fill=(shade, int(shade * 0.68), int(shade * 0.4)),
        )

    silhouette = (25, 28, 30)
    for soldier in range(9):
        x = 70 + soldier * 118 + rng.randrange(-24, 25)
        y = 1320 + rng.randrange(-45, 70)
        draw.ellipse((x - 11, y - 48, x + 11, y - 26), fill=silhouette)
        draw.line((x, y - 25, x, y + 28), fill=silhouette, width=12)
        draw.line((x, y + 25, x - 14, y + 52), fill=silhouette, width=8)
        draw.line((x, y + 25, x + 14, y + 52), fill=silhouette, width=8)
        draw.line((x + 17, y - 42, x + 25, y + 35), fill=silhouette, width=4)
        draw.ellipse((x - 28, y - 8, x - 4, y + 24), outline=silhouette, width=6)

    if idx in (0, 3, 4):
        for x, scale in ((170, 1.0), (500, 1.25), (850, 0.9)):
            y = 1650 + rng.randrange(-50, 45)
            body_w, body_h = int(150 * scale), int(65 * scale)
            draw.ellipse(
                (x, y, x + body_w, y + body_h),
                fill=silhouette,
            )
            draw.polygon(
                [(x + body_w - 25, y + 12), (x + body_w + 12, y - 35),
                 (x + body_w + 42, y - 27), (x + body_w + 20, y + 22)],
                fill=silhouette,
            )
            draw.ellipse(
                (x + body_w + 22, y - 42, x + body_w + 53, y - 12),
                fill=silhouette,
            )
            for leg_x in (x + 28, x + body_w - 18):
                draw.line(
                    (leg_x, y + body_h - 5, leg_x - 8, y + body_h + 55),
                    fill=silhouette,
                    width=10,
                )
            rider_x = x + int(body_w * 0.48)
            draw.ellipse(
                (rider_x - 17, y - 72, rider_x + 17, y - 38),
                fill=silhouette,
            )
            draw.line(
                (rider_x, y - 38, rider_x, y + 3),
                fill=silhouette,
                width=17,
            )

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
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    raw_dir = Path("RAW video")
    export_dir = Path("Export")
    raw_dir.mkdir(exist_ok=True)
    export_dir.mkdir(exist_ok=True)

    (export_dir / "latest_meta.json").write_text(json.dumps(META), encoding="utf-8")

    # Generate images & audio
    scene_imgs = [generate_scene_image(i, raw_dir) for i in range(len(UHUD_SCENES))]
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
