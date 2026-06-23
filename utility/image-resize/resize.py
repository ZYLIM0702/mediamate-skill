"""Resize image to platform preset(s) or arbitrary size.

Usage:
    python resize.py poster.png --preset ig-square
    python resize.py poster.png --preset ig-square,ig-story,linkedin-post
    python resize.py poster.png --size 1200x630 --fit contain --bg "#ffffff"
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from presets import PRESETS, get


def _parse_size(s: str) -> tuple[int, int]:
    w, h = s.lower().split("x")
    return int(w), int(h)


def resize_one(src: Path, target: tuple[int, int], fit: str, bg: str):
    from PIL import Image, ImageOps

    tw, th = target
    with Image.open(src) as im:
        im = im.convert("RGBA") if fit == "contain" else im.convert("RGB")
        if fit == "stretch":
            return im.resize((tw, th), Image.LANCZOS)
        if fit == "cover":
            return ImageOps.fit(im, (tw, th), method=Image.LANCZOS, centering=(0.5, 0.5))
        # contain → pad
        scaled = ImageOps.contain(im, (tw, th), method=Image.LANCZOS)
        canvas = Image.new("RGB", (tw, th), bg)
        ox = (tw - scaled.size[0]) // 2
        oy = (th - scaled.size[1]) // 2
        if scaled.mode == "RGBA":
            canvas.paste(scaled, (ox, oy), mask=scaled.split()[-1])
        else:
            canvas.paste(scaled, (ox, oy))
        return canvas


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src", type=Path, nargs="?", help="Input image (required unless --list)")
    p.add_argument("--preset", help="Comma-separated preset keys")
    p.add_argument("--size", help="WxH e.g. 1200x630")
    p.add_argument("--fit", choices=["cover", "contain", "stretch"], default="cover")
    p.add_argument("--bg", default="#ffffff", help="Pad color for --fit contain")
    p.add_argument("--outdir", type=Path, default=None, help="Default: alongside input")
    p.add_argument("--list", action="store_true", help="List presets and exit")
    args = p.parse_args()

    if args.list:
        for k, (w, h) in sorted(PRESETS.items()):
            print(f"{k:24s} {w}x{h}")
        return

    if args.src is None:
        sys.exit("error: src is required (or pass --list)")
    if not args.src.exists():
        sys.exit(f"error: {args.src} not found")
    if not (args.preset or args.size):
        sys.exit("error: pass --preset or --size")

    outdir = args.outdir or args.src.parent
    outdir.mkdir(parents=True, exist_ok=True)

    jobs: list[tuple[str, tuple[int, int]]] = []
    if args.preset:
        for k in args.preset.split(","):
            k = k.strip()
            jobs.append((k, get(k)))
    if args.size:
        jobs.append((f"{args.size}", _parse_size(args.size)))

    for tag, target in jobs:
        out = resize_one(args.src, target, args.fit, args.bg)
        ext = args.src.suffix.lower() or ".png"
        if ext in {".jpg", ".jpeg"} and out.mode == "RGBA":
            out = out.convert("RGB")
        dst = outdir / f"{args.src.stem}_{tag}{ext}"
        out.save(dst)
        print(f"wrote {dst}")


if __name__ == "__main__":
    main()
