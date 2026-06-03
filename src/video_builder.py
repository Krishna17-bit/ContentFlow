from __future__ import annotations

import csv
import math
import textwrap
import zipfile
from pathlib import Path
from typing import Any

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


def _font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _wrap(text: str, chars: int) -> list[str]:
    return textwrap.wrap(" ".join(str(text).split()), width=chars) or [""]


def _accent(idx: int) -> tuple[int, int, int]:
    return [(255, 138, 31), (47, 128, 237), (245, 245, 245), (255, 166, 77), (84, 161, 255)][idx % 5]


def _gradient(width: int, height: int, idx: int, template: str = "cinematic") -> Image.Image:
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        t = y / max(1, height - 1)
        base = int(6 + 22 * t)
        arr[y, :, :] = [base, base, base]
    img = Image.fromarray(arr, "RGB").convert("RGBA")
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    a = _accent(idx)
    b = _accent(idx + 1)
    draw.ellipse((-width // 3, height // 10, width // 2, height // 2), fill=(*a, 72))
    draw.ellipse((width // 2, -height // 8, width + width // 3, height // 3), fill=(*b, 62))
    if template == "grid":
        for x in range(0, width, 64):
            draw.line((x, 0, x, height), fill=(255, 255, 255, 12))
        for y in range(0, height, 64):
            draw.line((0, y, width, y), fill=(255, 255, 255, 12))
    elif template == "minimal":
        draw.rectangle((0, height * 0.78, width, height), fill=(0, 0, 0, 120))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=70 if template != "grid" else 18))
    return Image.alpha_composite(img, overlay).convert("RGB")


def _prepare_image(path: Path, width: int, height: int) -> Image.Image:
    img = Image.open(path).convert("RGB")
    img_ratio = img.width / max(1, img.height)
    target_ratio = width / height
    if img_ratio > target_ratio:
        new_h = height
        new_w = int(height * img_ratio)
    else:
        new_w = width
        new_h = int(width / img_ratio)
    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - width) // 2
    top = (new_h - height) // 2
    img = img.crop((left, top, left + width, top + height))
    img = ImageEnhance.Brightness(img).enhance(0.54)
    img = ImageEnhance.Contrast(img).enhance(1.13)
    return img


def render_scene_frame(scene: dict[str, Any], width: int, height: int, progress: float, scene_idx: int, bg_path: Path | None = None, template: str = "cinematic", brand_name: str = "", watermark: str = "", show_safe_zone: bool = False) -> Image.Image:
    if bg_path and bg_path.exists():
        base = _prepare_image(bg_path, width, height)
        zoom = 1.0 + (0.035 * progress if scene_idx % 2 == 0 else 0.025 * (1 - progress))
        zw, zh = int(width * zoom), int(height * zoom)
        z = base.resize((zw, zh), Image.Resampling.LANCZOS)
        base = z.crop(((zw - width) // 2, (zh - height) // 2, (zw - width) // 2 + width, (zh - height) // 2 + height))
    else:
        base = _gradient(width, height, scene_idx, template=template)

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    accent = _accent(scene_idx)

    # plates
    draw.rounded_rectangle((42, 46, width - 42, 128), radius=24, fill=(12, 12, 12, 190), outline=(*accent, 190), width=2)
    draw.text((70, 72), f"SCENE {scene.get('scene', scene_idx + 1)}", font=_font(28, True), fill=(*accent, 255))
    if brand_name:
        bbox = draw.textbbox((0, 0), brand_name, font=_font(24, True))
        draw.text((width - 70 - (bbox[2]-bbox[0]), 74), brand_name, font=_font(24, True), fill=(240,240,240,230))
    draw.rectangle((0, int(height * 0.60), width, height), fill=(0, 0, 0, 142))

    headline = str(scene.get("onscreen_text") or scene.get("voiceover") or "")
    title_font = _font(58 if height >= 1200 else 42, True)
    sub_font = _font(30 if height >= 1200 else 23, False)
    lines = _wrap(headline, 24 if width < 800 else 31)[:5]
    y = int(height * 0.65)
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        x = width // 2 - (bbox[2] - bbox[0]) // 2
        # drop shadow
        draw.text((x + 2, y + 2), line, font=title_font, fill=(0,0,0,180))
        draw.text((x, y), line, font=title_font, fill=(255, 255, 255, 255))
        y += (bbox[3] - bbox[1]) + 16
    motion = str(scene.get("motion") or scene.get("purpose") or "")
    for line in _wrap(motion, 42)[:2]:
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        draw.text((width // 2 - (bbox[2]-bbox[0]) // 2, int(height*0.88)), line, font=sub_font, fill=(205,205,205,245))
    if watermark:
        draw.text((48, height - 84), watermark[:40], font=_font(22, False), fill=(170,170,170,180))
    # Progress bar
    draw.rounded_rectangle((48, height - 46, width - 48, height - 34), radius=8, fill=(45,45,45,255))
    draw.rounded_rectangle((48, height - 46, 48 + int((width - 96) * max(0.02, min(1, progress))), height - 34), radius=8, fill=(*accent,255))
    if show_safe_zone:
        draw.rectangle((int(width*.12), int(height*.10), int(width*.88), int(height*.90)), outline=(47,128,237,110), width=2)
    return Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")


def build_mp4(scenes: list[dict[str, Any]], output_path: Path, uploaded_image_paths: list[Path] | None = None, width: int = 720, height: int = 1280, fps: int = 10, max_seconds: int = 90, template: str = "cinematic", transition_style: str = "quick push", brand_name: str = "", watermark: str = "", show_safe_zone: bool = False) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    uploaded_image_paths = uploaded_image_paths or []
    safe_scenes = scenes[:20]
    total = sum(max(0.7, float(s.get("end", 0)) - float(s.get("start", 0))) for s in safe_scenes)
    scale = min(1.0, max_seconds / total) if total > max_seconds else 1.0
    writer = imageio.get_writer(output_path, fps=fps, codec="libx264", quality=8, macro_block_size=8)
    try:
        prev_frame = None
        for idx, scene in enumerate(safe_scenes):
            duration = max(0.75, (float(scene.get("end", idx + 1)) - float(scene.get("start", idx))) * scale)
            n_frames = max(1, int(duration * fps))
            bg = uploaded_image_paths[idx % len(uploaded_image_paths)] if uploaded_image_paths else None
            for f in range(n_frames):
                progress = f / max(1, n_frames - 1)
                frame = render_scene_frame(scene, width, height, progress, idx, bg, template, brand_name, watermark, show_safe_zone)
                writer.append_data(np.asarray(frame))
    finally:
        writer.close()
    return output_path


def render_thumbnail(plan_dict: dict[str, Any], output_path: Path, width: int = 1280, height: int = 720) -> Path:
    scenes = plan_dict.get("scenes", [])
    title = plan_dict.get("titles", [plan_dict.get("brief", {}).get("topic", "ContentFlow")])[0]
    scene = scenes[0] if scenes else {"scene": 1, "onscreen_text": title, "motion": ""}
    img = render_scene_frame({**scene, "onscreen_text": title}, width, height, 0.35, 0, None, "cinematic", plan_dict.get("brief", {}).get("product_or_offer", ""), "", False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    return output_path


def make_first_frame_zip(scenes: list[dict[str, Any]], output_zip: Path, width: int = 720, height: int = 1280, template: str = "cinematic") -> Path:
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = output_zip.parent / "first_frames"
    temp_dir.mkdir(exist_ok=True)
    paths = []
    for idx, scene in enumerate(scenes[:20]):
        img = render_scene_frame(scene, width, height, 0.0, idx, None, template)
        p = temp_dir / f"scene_{idx+1:02d}_first_frame.png"
        img.save(p)
        paths.append(p)
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            z.write(p, p.name)
    return output_zip


def make_srt(subtitles: list[dict[str, Any]]) -> str:
    def fmt(seconds: float) -> str:
        seconds = max(0.0, float(seconds))
        ms = int((seconds - int(seconds)) * 1000)
        s = int(seconds) % 60
        m = (int(seconds) // 60) % 60
        h = int(seconds) // 3600
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    chunks = []
    for i, sub in enumerate(subtitles, 1):
        start = float(sub.get("start", 0))
        end = float(sub.get("end", start + 2))
        text = str(sub.get("text", "")).strip()
        chunks.append(f"{i}\n{fmt(start)} --> {fmt(end)}\n{text}\n")
    return "\n".join(chunks)


def make_vtt(subtitles: list[dict[str, Any]]) -> str:
    srt = make_srt(subtitles).replace(',', '.')
    return "WEBVTT\n\n" + "\n".join(line for line in srt.splitlines() if not line.strip().isdigit())


def make_edl(edit_decision_list: list[dict[str, Any]]) -> str:
    lines = ["TITLE: ContentFlow Edit Decision List", "FCM: NON-DROP FRAME", ""]
    for i, e in enumerate(edit_decision_list, 1):
        lines.append(f"{i:03d}  AX       V     C        {e.get('start',0)} {e.get('end',0)} {e.get('start',0)} {e.get('end',0)}")
        lines.append(f"* FROM CLIP NAME: Scene {e.get('scene', i)} - {e.get('caption','')}")
    return "\n".join(lines)


def make_shot_list_csv(shot_list: list[dict[str, Any]], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    keys = sorted({k for row in shot_list for k in row.keys()}) or ["scene", "shot_type", "camera", "props", "notes"]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(shot_list)
    return output_path
