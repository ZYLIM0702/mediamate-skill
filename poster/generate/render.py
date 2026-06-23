#!/usr/bin/env python3
"""
Render an HTML poster to a PNG using headless Chromium (Playwright).

Usage:
    .venv/bin/python3 poster/generate/render.py <poster.html> \\
        --platform ig-post --out poster.png

Called by the orchestrating agent after every HTML edit in Stage 4,
and once more at the end of Stage 5 (no behavioral difference; full
resolution is rendered every time).

Platform dimensions follow industry-standard sizes. print-a3 renders
at 300dpi (A3 portrait = 297×420mm = 3508×4961px).
"""

import argparse
import sys
from pathlib import Path

PLATFORM_DIMS = {
    "ig-post":  {"width": 1080, "height": 1080,  "dpr": 2, "label": "Instagram Post 1:1"},
    "ig-story": {"width": 1080, "height": 1920,  "dpr": 2, "label": "Instagram Story 9:16"},
    "fb-cover": {"width": 1640, "height": 624,   "dpr": 2, "label": "Facebook Cover"},
    "x-header": {"width": 1500, "height": 500,   "dpr": 2, "label": "X (Twitter) Header"},
    "print-a3": {"width": 3508, "height": 4961,  "dpr": 1, "label": "Print A3 portrait @ 300dpi"},
}


def render(html_path: Path, out_path: Path, platform: str,
           wait_ms: int = 500) -> None:
    """Headless render html → png at platform pixel dimensions."""
    from playwright.sync_api import sync_playwright

    dim = PLATFORM_DIMS[platform]
    w, h = dim["width"], dim["height"]
    url = html_path.resolve().as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": w, "height": h},
            device_scale_factor=dim["dpr"],
        )
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle")
        # Give web fonts a moment to settle even after networkidle.
        page.wait_for_timeout(wait_ms)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=str(out_path),
            full_page=False,
            omit_background=False,
            type="png",
        )
        browser.close()


def main():
    parser = argparse.ArgumentParser(description="Render poster HTML to PNG")
    parser.add_argument("html", help="Path to poster HTML file")
    parser.add_argument("--platform", default="ig-post",
                        choices=list(PLATFORM_DIMS.keys()))
    parser.add_argument("--out", "-o", required=True,
                        help="Output PNG path")
    parser.add_argument("--wait-ms", type=int, default=500,
                        help="Extra wait after networkidle, for font load")
    args = parser.parse_args()

    html_path = Path(args.html)
    if not html_path.exists():
        print(f"Error: HTML not found: {args.html}", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.out)
    dim = PLATFORM_DIMS[args.platform]
    print(f"[render] {dim['label']} ({dim['width']}x{dim['height']}) ...")
    render(html_path, out_path, args.platform, args.wait_ms)
    print(f"[render] -> {out_path}")


if __name__ == "__main__":
    main()
