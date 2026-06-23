#!/usr/bin/env python3
"""
Greenscreen report builder.

Usage:
    .venv/bin/python3 storyboard/greenscreen/build_report.py \
        findings.json output.html original.jpg cutout.png
"""

import base64, json, sys
from pathlib import Path
from jinja2 import Environment, FileSystemLoader


def img_b64(path: str, max_w: int = 400) -> str:
    if not path or not Path(path).exists():
        return ""
    import cv2
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        return ""
    h, w = img.shape[:2]
    if w > max_w:
        img = cv2.resize(img, (max_w, int(h * max_w / w)))
    if img.shape[2] == 4:
        _, buf = cv2.imencode(".png", img)
        mime = "image/png"
    else:
        _, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        mime = "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(buf).decode()


def main():
    if len(sys.argv) < 3:
        print("Usage: build_report.py <findings.json> <output.html> [original] [cutout]")
        sys.exit(1)
    findings_path = Path(sys.argv[1])
    output_path   = Path(sys.argv[2])
    original_path = sys.argv[3] if len(sys.argv) > 3 else ""
    cutout_path   = sys.argv[4] if len(sys.argv) > 4 else ""

    with open(findings_path, encoding="utf-8") as f:
        data = json.load(f)

    original_b64 = img_b64(original_path)
    cutout_b64   = img_b64(cutout_path or data.get("output_paths", {}).get("cutout", ""))
    composite_b64 = img_b64(data.get("output_paths", {}).get("composite", ""))

    env = Environment(loader=FileSystemLoader(str(Path(__file__).parent)), autoescape=True)
    html = env.get_template("template.html").render(
        data=data,
        original_b64=original_b64,
        cutout_b64=cutout_b64,
        composite_b64=composite_b64,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"Report saved: {output_path}")

if __name__ == "__main__":
    main()
