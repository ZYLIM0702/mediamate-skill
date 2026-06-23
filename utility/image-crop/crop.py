"""Crop an image via CLI.

Usage:
    python crop.py poster.png --box 120,80,800,600
    python crop.py poster.png --aspect 16:9
    python crop.py poster.png --aspect 1:1 --output sq.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _parse_box(s: str) -> tuple[int, int, int, int]:
    parts = [int(x) for x in s.split(",")]
    if len(parts) != 4:
        raise ValueError("--box expects X,Y,W,H")
    return tuple(parts)  # type: ignore[return-value]


def _parse_aspect(s: str) -> tuple[int, int]:
    w, h = s.split(":")
    return int(w), int(h)


def crop_box(src: Path, box: tuple[int, int, int, int], dst: Path) -> None:
    from PIL import Image

    x, y, w, h = box
    with Image.open(src) as im:
        iw, ih = im.size
        x2 = min(x + w, iw)
        y2 = min(y + h, ih)
        x = max(0, x)
        y = max(0, y)
        if (x, y, x2, y2) != (x, y, x + w, y + h):
            print(f"warn: box clamped to image bounds ({iw}x{ih})", file=sys.stderr)
        out = im.crop((x, y, x2, y2))
        if dst.suffix.lower() in {".jpg", ".jpeg"} and out.mode in {"RGBA", "P"}:
            out = out.convert("RGB")
        out.save(dst)


def crop_aspect(src: Path, aspect: tuple[int, int], dst: Path) -> None:
    from PIL import Image

    aw, ah = aspect
    with Image.open(src) as im:
        iw, ih = im.size
        target_ratio = aw / ah
        cur_ratio = iw / ih
        if cur_ratio > target_ratio:
            # too wide → trim sides
            new_w = int(ih * target_ratio)
            ox = (iw - new_w) // 2
            box = (ox, 0, ox + new_w, ih)
        else:
            # too tall → trim top/bottom
            new_h = int(iw / target_ratio)
            oy = (ih - new_h) // 2
            box = (0, oy, iw, oy + new_h)
        out = im.crop(box)
        if dst.suffix.lower() in {".jpg", ".jpeg"} and out.mode in {"RGBA", "P"}:
            out = out.convert("RGB")
        out.save(dst)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src", type=Path)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--box", help="Pixel crop X,Y,W,H")
    g.add_argument("--aspect", help="Aspect W:H, center-crop")
    p.add_argument("--output", type=Path, default=None)
    args = p.parse_args()

    if not args.src.exists():
        sys.exit(f"error: {args.src} not found")
    dst = args.output or args.src.with_name(f"{args.src.stem}_crop{args.src.suffix}")
    dst.parent.mkdir(parents=True, exist_ok=True)

    if args.box:
        crop_box(args.src, _parse_box(args.box), dst)
    else:
        crop_aspect(args.src, _parse_aspect(args.aspect), dst)
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
