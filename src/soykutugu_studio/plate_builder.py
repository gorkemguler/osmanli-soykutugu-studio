"""1:1 Ottoman archival evidence plate cropping, 2x-3x paleography zoom, and collage builder."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path
from typing import Iterable

from PIL import Image


DEFAULT_BG = (247, 243, 234)


def load_rgb(path: str | Path) -> Image.Image:
    return Image.open(path).convert("RGB")


def crop_fraction(
    im: Image.Image,
    x0: float = 0.0,
    y0: float = 0.0,
    x1: float = 1.0,
    y1: float = 1.0,
) -> Image.Image:
    """Crop an image using normalized fractional coordinates in [0.0, 1.0]."""
    w, h = im.size
    left = max(0, min(w - 1, int(round(w * x0))))
    top = max(0, min(h - 1, int(round(h * y0))))
    right = max(left + 1, min(w, int(round(w * x1))))
    bottom = max(top + 1, min(h, int(round(h * y1))))
    return im.crop((left, top, right, bottom))


def split_spread(im: Image.Image, overlap: float = 0.02) -> tuple[Image.Image, Image.Image]:
    """Split a double-folio Ottoman register spread into (right_folio, left_folio)."""
    right = crop_fraction(im, 0.5 - overlap, 0.0, 1.0, 1.0)
    left = crop_fraction(im, 0.0, 0.0, 0.5 + overlap, 1.0)
    return right, left


def hstack(
    images: Iterable[Image.Image],
    gap: int = 14,
    bg: tuple[int, int, int] = DEFAULT_BG,
    target_h: int | None = None,
) -> Image.Image:
    """Join images side-by-side at uniform height for archival comparison plates."""
    imgs = list(images)
    if not imgs:
        raise ValueError("hstack için en az 1 görüntü gerekir.")
    if target_h is None:
        target_h = min(max(i.height for i in imgs), 1100)
    resized = [
        i.resize((max(1, int(round(i.width * (target_h / i.height)))), target_h), Image.Resampling.LANCZOS)
        for i in imgs
    ]
    total_w = sum(i.width for i in resized) + gap * (len(resized) - 1)
    canvas = Image.new("RGB", (total_w, target_h), bg)
    x = 0
    for i in resized:
        canvas.paste(i, (x, 0))
        x += i.width + gap
    return canvas


def vstack(
    images: Iterable[Image.Image],
    gap: int = 14,
    bg: tuple[int, int, int] = DEFAULT_BG,
    target_w: int | None = None,
) -> Image.Image:
    """Stack images vertically at uniform width."""
    imgs = list(images)
    if not imgs:
        raise ValueError("vstack için en az 1 görüntü gerekir.")
    if target_w is None:
        target_w = min(max(i.width for i in imgs), 1350)
    resized = [
        i.resize((target_w, max(1, int(round(i.height * (target_w / i.width))))), Image.Resampling.LANCZOS)
        for i in imgs
    ]
    total_h = sum(i.height for i in resized) + gap * (len(resized) - 1)
    canvas = Image.new("RGB", (target_w, total_h), bg)
    y = 0
    for i in resized:
        canvas.paste(i, (0, y))
        y += i.height + gap
    return canvas


def save_pdf_plate(
    im: Image.Image,
    output_path: str | Path,
    max_width: int = 1350,
    quality: int = 86,
) -> Path:
    """Resize if wider than max_width and save an optimized JPEG for crisp shareable PDFs."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if im.width > max_width:
        new_h = max(1, int(round(im.height * (max_width / im.width))))
        im = im.resize((max_width, new_h), Image.Resampling.LANCZOS)
    im.convert("RGB").save(out, "JPEG", quality=quality, optimize=True)
    return out


def safe_extract_zip(zip_path: str | Path, dest_dir: str | Path) -> list[Path]:
    """Extract BOA e-Satış ZIP archive safely (zip-slip protected) and return extracted image paths."""
    dest = Path(dest_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            target = (dest / member.filename).resolve()
            if not str(target).startswith(str(dest) + os.sep) and target != dest:
                raise ValueError(f"Güvensiz ZIP yolu reddedildi: {member.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(target, "wb") as dst:
                dst.write(src.read())
            if target.suffix.lower() in {".jpg", ".jpeg", ".png", ".tif", ".tiff"}:
                extracted.append(target)
    return sorted(extracted)
