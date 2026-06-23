#!/usr/bin/env python3
"""Remove background from a logo/image using rembg."""
import argparse
import pathlib

from rembg import remove


def main():
    ap = argparse.ArgumentParser(description="Remove image background, output transparent PNG.")
    ap.add_argument("input", help="Input image path (PNG, JPG, etc.)")
    ap.add_argument("--out", required=True, help="Output PNG path with transparent background")
    args = ap.parse_args()

    inp = pathlib.Path(args.input)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    with open(inp, "rb") as f:
        result = remove(f.read())
    with open(out, "wb") as f:
        f.write(result)
    print(f"[bg_remove] {inp.name} -> {out}")


if __name__ == "__main__":
    main()
