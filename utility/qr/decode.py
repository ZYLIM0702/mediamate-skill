"""Decode QR codes from an image. Prints each payload on its own line.

Usage:
    python decode.py poster.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def decode(src: Path) -> list[str]:
    from PIL import Image

    try:
        from pyzbar.pyzbar import decode as zdecode
    except ImportError as e:
        sys.exit(
            "error: pyzbar import failed. Install the system lib first:\n"
            "  macOS:  brew install zbar\n"
            "  Linux:  apt-get install libzbar0\n"
            f"  ({e})"
        )

    with Image.open(src) as im:
        results = zdecode(im)
    return [r.data.decode("utf-8", errors="replace") for r in results]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src", type=Path)
    args = p.parse_args()

    if not args.src.exists():
        sys.exit(f"error: {args.src} not found")
    payloads = decode(args.src)
    if not payloads:
        sys.exit("no QR codes found")
    for p_ in payloads:
        print(p_)


if __name__ == "__main__":
    main()
