#!/usr/bin/env python3
"""
HTML report generator for trend report.

Usage:
    python3 reporting/trend/build_report.py findings.json output.html
"""

import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATE_DIR = Path(__file__).parent
TEMPLATE_FILE = "template.html"


def build(findings_path: str, output_path: str) -> str:
    data = json.loads(Path(findings_path).read_text(encoding="utf-8"))
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template(TEMPLATE_FILE)
    html = template.render(data=data)
    Path(output_path).write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 build_report.py findings.json output.html")
        sys.exit(1)
    out = build(sys.argv[1], sys.argv[2])
    print(f"Report → {out}")
