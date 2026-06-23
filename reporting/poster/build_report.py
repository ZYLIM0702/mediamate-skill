#!/usr/bin/env python3
"""
HTML report generator for poster audit.

Usage:
    python3 reporting/poster/build_report.py findings.json output.html [poster.png]

findings.json  — compiled by Claude following the SKILL.md workflow
poster.png     — original poster; embedded as base64 thumbnail in the report
"""

import base64
import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATE_DIR = Path(__file__).parent
TEMPLATE_FILE = "template.html"
THUMB_MAX_PX = 800


def _encode_image(path, max_px=THUMB_MAX_PX):
    """Return (base64_str, mime_type). Resizes to max_px on longest side."""
    try:
        from PIL import Image
        import io
        img = Image.open(path)
        img.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        fmt = "JPEG" if path.suffix.lower() in (".jpg", ".jpeg") else "PNG"
        img.save(buf, format=fmt, quality=85)
        b64 = base64.b64encode(buf.getvalue()).decode()
        mime = "image/jpeg" if fmt == "JPEG" else "image/png"
        return b64, mime
    except Exception:
        return "", "image/png"


def build(findings_path: str, output_path: str, poster_path: str | None = None) -> str:
    data = json.loads(Path(findings_path).read_text(encoding="utf-8"))

    poster_b64, poster_mime = "", "image/png"
    if poster_path and Path(poster_path).exists():
        poster_b64, poster_mime = _encode_image(Path(poster_path))

    # Embed saliency heatmap if present
    saliency_b64 = ""
    heatmap_path = data.get("layout", {}).get("saliency", {}).get("heatmap_saved", "")
    if heatmap_path and Path(heatmap_path).exists():
        saliency_b64, _ = _encode_image(Path(heatmap_path), max_px=600)

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template(TEMPLATE_FILE)
    html = template.render(
        data=data,
        poster_b64=poster_b64,
        poster_mime=poster_mime,
        saliency_b64=saliency_b64,
    )

    Path(output_path).write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 build_report.py findings.json output.html [poster.png]")
        sys.exit(1)
    poster = sys.argv[3] if len(sys.argv) > 3 else None
    out = build(sys.argv[1], sys.argv[2], poster)
    print(f"Report → {out}")
