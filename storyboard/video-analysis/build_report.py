#!/usr/bin/env python3
"""
Video analysis report builder.

Usage:
    .venv/bin/python3 storyboard/video-analysis/build_report.py \
        findings.json output.html
"""

import base64
import json
import sys
from pathlib import Path
from jinja2 import Environment, FileSystemLoader


def embed_image(path: str, max_w: int = 320) -> str:
    p = Path(path)
    if not p.exists():
        return ""
    import cv2, base64 as b64
    img = cv2.imread(str(p))
    if img is None:
        return ""
    h, w = img.shape[:2]
    if w > max_w:
        img = cv2.resize(img, (max_w, int(h * max_w / w)))
    _, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 75])
    return "data:image/jpeg;base64," + b64.b64encode(buf).decode()


def main():
    if len(sys.argv) < 3:
        print("Usage: build_report.py <findings.json> <output.html>")
        sys.exit(1)

    findings_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    with open(findings_path, encoding="utf-8") as f:
        data = json.load(f)

    # Embed top frame images
    for frame in data.get("top_frames", []):
        frame["img_b64"] = embed_image(frame.get("path", ""))

    template_dir = Path(__file__).parent
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=True)
    template = env.get_template("template.html")

    html = template.render(data=data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"Report saved: {output_path}")


if __name__ == "__main__":
    main()
