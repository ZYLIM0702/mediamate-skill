#!/usr/bin/env python3
"""
Trend report quantitative analyzer.

Usage:
    python3 reporting/trend/analyze.py "mental health Malaysia"
    python3 reporting/trend/analyze.py "AI regulation" --days 30 --region MY --output assets/outputs/ai-regulation-trend-metrics.json
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetchers import wikipedia, rss


def run(topic: str, days: int = 7, region: str = "MY") -> dict:
    print(f"[trend-analyze] Topic: {topic!r} | Days: {days} | Region: {region}")
    print("[trend-analyze] Wikipedia ...")
    wiki = wikipedia.fetch(topic, days)
    print("[trend-analyze] RSS ...")
    r = rss.fetch(topic, days)
    return {
        "analyzed_at": datetime.utcnow().isoformat(),
        "topic": topic,
        "days": days,
        "region": region,
        "sources": {"wikipedia": wiki, "rss": r},
    }


def main():
    parser = argparse.ArgumentParser(description="Trend analyzer")
    parser.add_argument("topic", help="Topic keyword to analyze")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--region", default="MY")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    slug = args.topic.lower().replace(" ", "-").replace("/", "-")[:50]
    out_path = args.output or f"assets/outputs/{slug}-trend-metrics.json"

    metrics = run(args.topic, args.days, args.region)
    Path(out_path).write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[trend-analyze] Metrics → {out_path}")


if __name__ == "__main__":
    main()
