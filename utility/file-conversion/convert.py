"""File format conversion dispatcher.

Routes <input> → <output> to the right backend based on extension:
  - documents → pandoc
  - images    → Pillow
  - media     → ffmpeg

Usage:
    python convert.py input.md output.pdf
    python convert.py photo.jpg photo.webp --quality 85
    python convert.py talk.mp4 talk.wav
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

DOC_EXTS = {".md", ".docx", ".html", ".htm", ".pdf", ".rtf", ".tex", ".epub", ".odt"}
IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".tiff", ".tif", ".bmp", ".gif"}
MEDIA_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".wav", ".mp3", ".m4a", ".flac", ".ogg"}


def _require(cmd: str) -> None:
    if shutil.which(cmd) is None:
        sys.exit(f"error: `{cmd}` not found on PATH. Install it first.")


def convert_doc(src: Path, dst: Path) -> None:
    _require("pandoc")
    cmd = ["pandoc", str(src), "-o", str(dst)]
    subprocess.run(cmd, check=True)


def convert_image(src: Path, dst: Path, quality: int = 90) -> None:
    from PIL import Image

    with Image.open(src) as im:
        if dst.suffix.lower() in {".jpg", ".jpeg"} and im.mode in {"RGBA", "P"}:
            im = im.convert("RGB")
        save_kwargs: dict = {}
        if dst.suffix.lower() in {".jpg", ".jpeg", ".webp"}:
            save_kwargs["quality"] = quality
        im.save(dst, **save_kwargs)


def convert_media(src: Path, dst: Path) -> None:
    _require("ffmpeg")
    cmd = ["ffmpeg", "-y", "-i", str(src), str(dst)]
    subprocess.run(cmd, check=True)


def dispatch(src: Path, dst: Path, quality: int) -> None:
    s_ext, d_ext = src.suffix.lower(), dst.suffix.lower()
    if s_ext in DOC_EXTS and d_ext in DOC_EXTS:
        convert_doc(src, dst)
    elif s_ext in IMG_EXTS and d_ext in IMG_EXTS:
        convert_image(src, dst, quality=quality)
    elif s_ext in MEDIA_EXTS and d_ext in MEDIA_EXTS:
        convert_media(src, dst)
    else:
        sys.exit(f"error: no backend for {s_ext} → {d_ext}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src", type=Path)
    p.add_argument("dst", type=Path)
    p.add_argument("--quality", type=int, default=90, help="JPEG/WebP quality 1-100")
    args = p.parse_args()

    if not args.src.exists():
        sys.exit(f"error: {args.src} not found")
    args.dst.parent.mkdir(parents=True, exist_ok=True)
    dispatch(args.src, args.dst, args.quality)
    print(f"wrote {args.dst}")


if __name__ == "__main__":
    main()
