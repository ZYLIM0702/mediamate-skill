#!/usr/bin/env python3
"""
HTML report generator for video audit.

Usage:
    python3 reporting/video/build_report.py findings.json output.html [keyframes_dir]

findings.json  — compiled by Claude following the SKILL.md workflow
keyframes_dir  — directory of extracted frame PNGs; first 6 embedded as thumbnails
"""

import base64
import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATE_DIR = Path(__file__).parent
TEMPLATE_FILE = "template.html"
THUMB_MAX_PX = 600


def _encode_image(path, max_px=THUMB_MAX_PX):
    try:
        from PIL import Image
        import io
        img = Image.open(path)
        img.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        fmt = "JPEG" if path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
        img.save(buf, format=fmt, quality=82)
        b64 = base64.b64encode(buf.getvalue()).decode()
        mime = "image/jpeg" if fmt == "JPEG" else "image/png"
        return b64, mime
    except Exception:
        return "", "image/png"


def _encode_raw(path):
    try:
        raw = Path(path).read_bytes()
        b64 = base64.b64encode(raw).decode()
        suffix = Path(path).suffix.lower()
        mime = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"
        return b64, mime
    except Exception:
        return "", "image/png"


def build(findings_path: str, output_path: str, keyframes_dir: str | None = None) -> str:
    data = json.loads(Path(findings_path).read_text(encoding="utf-8"))

    # Embed up to 6 keyframe thumbnails
    keyframes_b64 = []
    if keyframes_dir and Path(keyframes_dir).exists():
        frame_paths = sorted(Path(keyframes_dir).glob("*.png"))[:6]
        for fp in frame_paths:
            b64, mime = _encode_image(fp)
            if b64:
                keyframes_b64.append({
                    "b64": b64,
                    "mime": mime,
                    "name": fp.name,
                })

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template(TEMPLATE_FILE)
    html = template.render(
        data=data,
        keyframes=keyframes_b64,
    )

    Path(output_path).write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 build_report.py findings.json output.html [keyframes_dir]")
        sys.exit(1)
    kf_dir = sys.argv[3] if len(sys.argv) > 3 else None
    out = build(sys.argv[1], sys.argv[2], kf_dir)
    print(f"Report → {out}")
