#!/usr/bin/env python3
"""
Unsplash hero-photo fetcher for poster generation.

Usage:
    .venv/bin/python3 poster/generate/unsplash.py \\
        --query "graduation ceremony" \\
        --count 3 \\
        --out assets/outputs/posters/<run>/_candidates/

Reads UNSPLASH_ACCESS_KEY from .env or environment.
Writes:
    <out>/1.jpg, 2.jpg, 3.jpg   (downloaded photos)
    <out>/_candidates.json      (manifest with attribution)

The script never prompts. Orchestrating agent presents candidates
to the user and records their pick by passing the chosen file path
to palette.py.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv


API_BASE = "https://api.unsplash.com"


def search_photos(query: str, count: int, access_key: str) -> list[dict]:
    """Search Unsplash, return up to `count` photo dicts."""
    resp = requests.get(
        f"{API_BASE}/search/photos",
        params={
            "query": query,
            "per_page": count,
            "orientation": "portrait",
            "content_filter": "high",
        },
        headers={"Authorization": f"Client-ID {access_key}"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json().get("results", [])


def download(url: str, dest: Path) -> None:
    """Stream-download a single image."""
    with requests.get(url, stream=True, timeout=30) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)


def main():
    parser = argparse.ArgumentParser(
        description="Fetch hero photo candidates from Unsplash"
    )
    parser.add_argument("--query", required=True,
                        help="Search query (e.g. 'graduation ceremony')")
    parser.add_argument("--count", type=int, default=3,
                        help="Number of candidates (default 3)")
    parser.add_argument("--out", required=True,
                        help="Output directory for candidate jpgs + manifest")
    parser.add_argument("--orientation", default="portrait",
                        choices=["portrait", "landscape", "squarish"])
    args = parser.parse_args()

    load_dotenv()
    key = os.environ.get("UNSPLASH_ACCESS_KEY")
    if not key:
        print("Error: UNSPLASH_ACCESS_KEY not set. Add it to .env or export it.",
              file=sys.stderr)
        print("Get a free key at https://unsplash.com/developers", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[unsplash] Searching '{args.query}' ...")
    results = search_photos(args.query, args.count, key)
    if not results:
        print(f"Error: no results for '{args.query}'", file=sys.stderr)
        sys.exit(2)

    manifest = []
    for i, photo in enumerate(results[: args.count], start=1):
        url = photo["urls"]["regular"]
        dest = out_dir / f"{i}.jpg"
        print(f"[unsplash] Downloading candidate {i} ...")
        download(url, dest)
        manifest.append({
            "id": i,
            "path": str(dest),
            "unsplash_id": photo["id"],
            "unsplash_url": photo["links"]["html"],
            "download_url": url,
            "photographer": photo["user"]["name"],
            "photographer_url": photo["user"]["links"]["html"],
            "alt": photo.get("alt_description") or photo.get("description") or "",
            "width": photo["width"],
            "height": photo["height"],
            "color": photo.get("color"),
        })

    manifest_path = out_dir / "_candidates.json"
    manifest_path.write_text(
        json.dumps({"query": args.query, "candidates": manifest},
                   indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[unsplash] Manifest -> {manifest_path}")
    print(f"[unsplash] {len(manifest)} candidates ready in {out_dir}")


if __name__ == "__main__":
    main()
