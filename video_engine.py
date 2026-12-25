"""30-Second Viral Animated Stickman & Stock-Chart Video Engine for YouTube Shorts.

Uses Edge TTS for voiceover, Pillow for 1080x1920 animated stickman fighters,
live stock/trend charts, cyber-grid backgrounds, and imageio-ffmpeg for H.264/AAC MP4.
"""

import asyncio
import math
import os
import random
import subprocess
import textwrap
from datetime import datetime
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1080, 1920
FPS = 30
VOICE = "en-US-AndrewNeural"

TOPICS = [
    [
        {
            "text": "The biggest war on Earth right now isn't fought with tanks. It's fought with AI.",
            "title": "THE GLOBAL AI WAR",
            "subtitle": "USA vs CHINA",
            "accent": (255, 60, 80),
            "badge": "BREAKING",
            "pose": "clash",
            "chart": "up",
        },
        {
            "text": "In America's corner: OpenAI's GPT and Anthropic's Claude, racing for superintelligence.",
            "title": "TEAM USA",
            "subtitle": "OpenAI  vs  Claude",
            "accent": (56, 189, 248),
            "badge": "SILICON VALLEY",
            "pose": "punch_right",
            "chart": "up",
        },
        {
            "text": "In China's corner: Kimi and DeepSeek, dropping open-weight models at lightning speed.",
            "title": "TEAM CHINA",
            "subtitle": "Kimi  vs  DeepSeek",
            "accent": (250, 204, 21),
            "badge": "BEIJING",
            "pose": "punch_left",
            "chart": "volatile",
        },
        {
            "text": "Every week, a new benchmark falls. Trillions of dollars. Zero mercy.",
            "title": "TRILLION-DOLLAR RACE",
            "subtitle": "SPEED  •  COMPUTE  •  DATA",
            "accent": (168, 85, 247),
            "badge": "2026",
            "pose": "clash",
            "chart": "up",
        },
        {
            "text": "Who wins the AI war: USA or China? Drop your pick in the comments.",
            "title": "WHO WINS?",
            "subtitle": "USA 🇺🇸  or  CHINA 🇨🇳",
            "accent": (34, 197, 94),
            "badge": "COMMENT NOW",
            "pose": "victory",
            "chart": "up",
        },
    ],
    [
        {
            "text": "AI stocks just added trillions, and the battle between OpenAI, Claude, and Kimi is heating up.",
            "title": "AI STOCK BOOM",
            "subtitle": "TRILLIONS ON THE LINE",
            "accent": (34, 197, 94),
            "badge": "MARKET ALERT",
            "pose": "victory",
            "chart": "up",
        },
        {
            "text": "OpenAI is burning billions on compute while Claude quietly wins enterprise developers.",
            "title": "OPENAI vs CLAUDE",
            "subtitle": "COMPUTE  vs  CODING",
            "accent": (56, 189, 248),
            "badge": "US TECH",
            "pose": "punch_right",
            "chart": "volatile",
        },
        {
            "text": "Meanwhile, China's Kimi and DeepSeek are undercutting prices by ninety percent.",
            "title": "CHINA'S COUNTER",
            "subtitle": "KIMI  •  DEEPSEEK",
            "accent": (250, 204, 21),
            "badge": "PRICE WAR",
            "pose": "punch_left",
            "chart": "up",
        },
        {
            "text": "Whoever controls the smartest AI controls the global economy.",
            "title": "WINNER TAKES ALL",
            "subtitle": "AGI = POWER",
            "accent": (255, 60, 80),
            "badge": "CRITICAL",
            "pose": "clash",
            "chart": "up",
        },
        {
            "text": "Which AI do you use every day? Comment below and subscribe!",
            "title": "PICK YOUR AI",
            "subtitle": "GPT  •  CLAUDE  •  KIMI",
            "accent": (168, 85, 247),
            "badge": "SUBSCRIBE",
            "pose": "victory",
            "chart": "up",
        },
    ],
]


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


async def generate_scene_audio(scene_idx: int, text: str, out_dir: Path) -> Path:
    audio_path = out_dir / f"scene_{scene_idx}.mp3"
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate="+8%")
            await communicate.save(str(audio_path))
            return audio_path
        except Exception:
            if attempt == 2:
                raise
            await asyncio.sleep(1.5)
    return audio_path


def get_audio_duration(ffmpeg_exe: str, audio_path: Path) -> float:
    cmd = [ffmpeg_exe, "-i", str(audio_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 5.0


def draw_centered_text(draw: ImageDraw.ImageDraw, text: str, y: int, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text(((WIDTH - w) // 2, y), text, font=font, fill=fill)


def draw_stickman(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    color: tuple,
    facing: int,
    t: float,
    action: str,
):
    """Draw an articulated animated stickman fighter."""
    bob = int(8 * math.sin(t * 8))
    cy += bob
    # Head
    r = 34
    draw.ellipse([cx - r, cy - 130 - r, cx + r, cy - 130 + r], outline=color, width=8, fill=(15, 18, 32))
    # Angry/focused eyes
    ex = cx + facing * 12
    draw.ellipse([ex - 5, cy - 138, ex + 5, cy - 128], fill=color)

    # Torso
    neck = (cx, cy - 96)
    hip = (cx, cy)
    draw.line([neck, hip], fill=color, width=10)

    # Arms
    punch_ext = int(55 * abs(math.sin(t * 10))) if "punch" in action or action == "clash" else 0
    if action == "victory":
        draw.line([neck, (cx - 55, cy - 150 + bob)], fill=color, width=8)
        draw.line([neck, (cx + 55, cy - 150 - bob)], fill=color, width=8)
    else:
        front_hand = (cx + facing * (65 + punch_ext), cy - 75)
        back_hand = (cx - facing * 45, cy - 55)
        draw.line([neck, front_hand], fill=color, width=9)
        draw.line([neck, back_hand], fill=color, width=8)
        if punch_ext > 35:
            draw.ellipse([front_hand[0] - 14, front_hand[1] - 14, front_hand[0] + 14, front_hand[1] + 14], fill=color)

    # Legs
    stride = int(20 * math.sin(t * 8))
    draw.line([hip, (cx - 40 + stride, cy + 95)], fill=color, width=9)
    draw.line([hip, (cx + 40 - stride, cy + 95)], fill=color, width=9)


def draw_stock_chart(draw: ImageDraw.ImageDraw, x0: int, y0: int, w: int, h: int, progress: float, accent: tuple, mode: str):
    """Draw an animated stock/trend chart."""
    draw.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=18, fill=(16, 20, 36), outline=(40, 48, 75), width=2)
    pts = []
    steps = 28
    visible = max(2, int(steps * min(1.0, progress + 0.15)))
    for i in range(visible):
        px = x0 + 25 + int((w - 50) * (i / (steps - 1)))
        if mode == "up":
            val = (i / steps) * 0.75 + 0.12 * math.sin(i * 1.3)
        else:
            val = 0.45 + 0.28 * math.sin(i * 1.5)
        py = y0 + h - 25 - int((h - 50) * max(0.05, min(0.95, val)))
        pts.append((px, py))
    if len(pts) >= 2:
        draw.line(pts, fill=accent, width=6)
        lx, ly = pts[-1]
        draw.ellipse([lx - 9, ly - 9, lx + 9, ly + 9], fill=(255, 255, 255), outline=accent, width=4)


def render_frame(scene: dict, progress: float, global_t: float) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (10, 12, 22))
    draw = ImageDraw.Draw(img)
    accent = scene["accent"]

    # Animated cyber grid
    offset = int(global_t * 60) % 80
    for x in range(0, WIDTH, 80):
        draw.line([(x, 0), (x, HEIGHT)], fill=(20, 26, 44), width=2)
    for y in range(-80 + offset, HEIGHT, 80):
        draw.line([(0, y), (WIDTH, y)], fill=(20, 26, 44), width=2)

    # Pulsing top/bottom bars
    pulse = int(12 + 8 * math.sin(global_t * 6))
    draw.rectangle([0, 0, WIDTH, pulse], fill=accent)
    draw.rectangle([0, HEIGHT - pulse, WIDTH, HEIGHT], fill=accent)

    # Badge
    font_badge = load_font(36, bold=True)
    badge_text = f"  {scene['badge']}  "
    bbox = draw.textbbox((0, 0), badge_text, font=font_badge)
    bw, bh = bbox[2] - bbox[0] + 40, bbox[3] - bbox[1] + 22
    bx, by = (WIDTH - bw) // 2, 160
    draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=16, fill=accent)
    draw_centered_text(draw, badge_text, by + 9, font_badge, (10, 12, 22))

    # Title & Subtitle
    draw_centered_text(draw, scene["title"], 275, load_font(82, bold=True), (255, 255, 255))
    draw_centered_text(draw, scene["subtitle"], 390, load_font(50, bold=True), accent)

    # Animated Stock / Trend Chart
    draw_stock_chart(draw, 140, 490, 800, 220, progress, accent, scene["chart"])

    # Stickman Action Arena
    pose = scene["pose"]
    draw_stickman(draw, 330, 920, (56, 189, 248), 1, global_t, pose)
    draw_stickman(draw, 750, 920, (250, 204, 21), -1, global_t + 0.4, pose)
    if pose == "clash":
        draw_centered_text(draw, "⚡", 810, load_font(64, bold=True), (255, 255, 255))

    # Captions
    font_cap = load_font(56, bold=True)
    wrapped = textwrap.wrap(scene["text"], width=24)
    cap_y = 1180
    for line in wrapped:
        draw_centered_text(draw, line, cap_y + 4, font_cap, (0, 0, 0))
        draw_centered_text(draw, line, cap_y, font_cap, (255, 255, 255))
        cap_y += 74

    return img


async def build_video():
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    raw_dir = Path("RAW video")
    export_dir = Path("Export")
    raw_dir.mkdir(exist_ok=True)
    export_dir.mkdir(exist_ok=True)

    # Pick topic based on current hour/day so each run is fresh
    topic_idx = (datetime.now().hour + datetime.now().day) % len(TOPICS)
    scenes = TOPICS[topic_idx]

    audio_files = []
    durations = []
    for i, scene in enumerate(scenes):
        ap = await generate_scene_audio(i, scene["text"], raw_dir)
        dur = get_audio_duration(ffmpeg_exe, ap)
        audio_files.append(ap)
        durations.append(dur)
        print(f"Scene {i+1}: {dur:.2f}s")

    concat_list = raw_dir / "audio_list.txt"
    concat_list.write_text(
        "\n".join(f"file '{ap.resolve().as_posix()}'" for ap in audio_files),
        encoding="utf-8",
    )
    full_audio = raw_dir / "full_voiceover.mp3"
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(full_audio)],
        check=True,
        capture_output=True,
    )

    out_video = export_dir / "AI_War_30s_Short.mp4"
    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(full_audio),
        "-c:v", "libx264",
        "-preset", "fast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(out_video),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    global_t = 0.0
    for scene, dur in zip(scenes, durations):
        n_frames = max(1, int(round(dur * FPS)))
        for f in range(n_frames):
            progress = f / n_frames
            frame = render_frame(scene, progress, global_t)
            proc.stdin.write(frame.tobytes())
            global_t += 1.0 / FPS

    proc.stdin.close()
    _, err = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {err.decode(errors='ignore')}")
    print(f"SUCCESS: Rendered {out_video} ({sum(durations):.2f}s)")


if __name__ == "__main__":
    asyncio.run(build_video())
