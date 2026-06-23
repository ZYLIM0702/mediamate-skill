#!/usr/bin/env python3
"""
Script presentation builder.

Renders a clean HTML view of an AV shooting script — header, storyboard
cards (one per shot), and the two-column AV table. No scoring: this skill
generates the script, so there is nothing to grade.

Usage:
    .venv/bin/python3 storyboard/script-writing/build_report.py \
        script.md output.html
"""

import re
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


def parse_script(md: str) -> dict:
    """Pull title, meta pairs, and shot rows out of the script markdown."""
    title = "Untitled Script"
    meta_pairs: list[tuple[str, str]] = []
    shots: list[dict] = []

    for line in md.splitlines():
        s = line.strip()
        if not title_found(title) and s.startswith("# "):
            title = s[2:].strip()
        # meta line: **Duration:** 2min | **Platform:** youtube | ...
        if s.startswith("**") and "**" in s[2:]:
            for seg in s.split("|"):
                m = re.match(r"\*\*(.+?):\*\*\s*(.+)", seg.strip())
                if m:
                    meta_pairs.append((m.group(1).strip(), m.group(2).strip()))
        # table rows
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) < 5:
                continue
            joined = " ".join(cells).lower()
            if "shot" in joined and "video" in joined and "audio" in joined:
                continue  # header row
            if set("".join(cells)) <= set("-: "):
                continue  # separator row
            shots.append({
                "num": cells[0],
                "shot": cells[1],
                "video": cells[2],
                "audio": cells[3],
                "dur": cells[4],
            })

    return {"title": title, "meta_pairs": meta_pairs, "shots": shots}


def title_found(t: str) -> bool:
    return t != "Untitled Script"


def main():
    if len(sys.argv) < 3:
        print("Usage: build_report.py <script.md> <output.html>")
        sys.exit(1)

    script_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])
    md = script_path.read_text(encoding="utf-8")
    data = parse_script(md)

    template_dir = Path(__file__).parent
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=True)
    template = env.get_template("template.html")
    html = template.render(data=data, script_text=md)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"Script view saved: {output_path}")


if __name__ == "__main__":
    main()
