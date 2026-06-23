#!/usr/bin/env python3
"""
Extract a 5-color palette from a hero photo using ColorThief.

Usage:
    .venv/bin/python3 poster/generate/palette.py <hero.jpg> --out palette.json

Writes:
    {
      "source": "<absolute path>",
      "dominant": "#aabbcc",
      "swatches": ["#...", "#...", "#...", "#...", "#..."],
      "roles_suggested": {
        "background": "#...",
        "primary_text": "#...",
        "accent": "#...",
        "secondary": "#...",
        "neutral": "#..."
      }
    }

Role suggestions are heuristic only. The LLM agent should validate
against WCAG contrast and the 60-30-10 rule from top SKILL.md,
and may reassign roles or replace swatches with user confirmation.
"""

import argparse
import colorsys
import json
import sys
from pathlib import Path

from colorthief import ColorThief


def hex_of(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def luminance(rgb: tuple[int, int, int]) -> float:
    """Relative luminance per WCAG 2.x."""
    def chan(c: float) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def saturation(rgb: tuple[int, int, int]) -> float:
    r, g, b = (c / 255.0 for c in rgb)
    _, _, s = colorsys.rgb_to_hsv(r, g, b)
    return s


def suggest_roles(swatches: list[tuple[int, int, int]]) -> dict:
    """Heuristic: lightest -> background, darkest -> primary_text,
    most saturated -> accent, others -> secondary / neutral."""
    if not swatches:
        return {}
    by_lum = sorted(swatches, key=luminance)
    by_sat = sorted(swatches, key=saturation, reverse=True)

    background = by_lum[-1]
    primary_text = by_lum[0]
    accent = next((c for c in by_sat if c not in (background, primary_text)),
                  by_sat[0])
    remaining = [c for c in swatches if c not in (background, primary_text, accent)]
    secondary = remaining[0] if remaining else accent
    neutral = remaining[1] if len(remaining) > 1 else background

    return {
        "background": hex_of(background),
        "primary_text": hex_of(primary_text),
        "accent": hex_of(accent),
        "secondary": hex_of(secondary),
        "neutral": hex_of(neutral),
    }


def main():
    parser = argparse.ArgumentParser(description="Extract poster palette")
    parser.add_argument("image", help="Path to hero image")
    parser.add_argument("--out", "-o", required=True, help="Output JSON path")
    parser.add_argument("--count", type=int, default=5,
                        help="Number of swatches (default 5)")
    args = parser.parse_args()

    src = Path(args.image)
    if not src.exists():
        print(f"Error: file not found: {args.image}", file=sys.stderr)
        sys.exit(1)

    print(f"[palette] Analyzing {src.name} ...")
    ct = ColorThief(str(src))
    dominant = ct.get_color(quality=1)
    # color_count must be >= 2 for ColorThief
    palette = ct.get_palette(color_count=max(args.count, 2), quality=1)
    palette = palette[: args.count]

    result = {
        "source": str(src.resolve()),
        "dominant": hex_of(dominant),
        "swatches": [hex_of(c) for c in palette],
        "roles_suggested": suggest_roles(palette),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"[palette] -> {out}")
    print(f"  dominant: {result['dominant']}")
    print(f"  swatches: {', '.join(result['swatches'])}")


if __name__ == "__main__":
    main()
