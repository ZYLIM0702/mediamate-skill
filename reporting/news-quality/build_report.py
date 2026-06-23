#!/usr/bin/env python3
"""
HTML report generator for news quality audit.

Usage:
    python3 reporting/news-quality/build_report.py findings.json output.html
    python3 reporting/news-quality/build_report.py findings.json output.html article.txt

findings.json  — compiled by Claude following the SKILL.md workflow
article.txt    — original article file; appended at bottom of report if provided
"""

import json
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATE_DIR = Path(__file__).parent
TEMPLATE_FILE = "template.html"


def build(findings_path: str, output_path: str, article_path: str | None = None) -> str:
    data = json.loads(Path(findings_path).read_text(encoding="utf-8"))

    article_text = ""
    if article_path and Path(article_path).exists():
        article_text = Path(article_path).read_text(encoding="utf-8")

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template(TEMPLATE_FILE)
    html = template.render(data=data, article_text=article_text)

    Path(output_path).write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 build_report.py findings.json output.html [article.txt]")
        sys.exit(1)
    article = sys.argv[3] if len(sys.argv) > 3 else None
    out = build(sys.argv[1], sys.argv[2], article)
    print(f"Report → {out}")
