#!/usr/bin/env python3
"""
Video frame quality analyzer — blur detection, exposure scoring, thumbnail picker.

Usage:
    .venv/bin/python3 storyboard/video-analysis/analyze.py <video_or_folder> \
        --top-n 3 \
        --interval 1 \
        --output assets/outputs/stem-frame-scores.json
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


# ── Thresholds ────────────────────────────────────────────────────────────────
BLUR_THRESHOLD = 100.0      # Laplacian variance — below = blurry
BRIGHT_LOW = 40.0           # below = underexposed
BRIGHT_HIGH = 220.0         # above = overexposed
BRIGHT_IDEAL_LOW = 80.0
BRIGHT_IDEAL_HIGH = 180.0


def blur_score(img_gray: np.ndarray) -> float:
    """Laplacian variance — higher = sharper."""
    return float(cv2.Laplacian(img_gray, cv2.CV_64F).var())


def brightness_score(img_gray: np.ndarray) -> float:
    """Mean pixel luminance 0–255."""
    return float(np.mean(img_gray))


def composite_score(blur: float, brightness: float) -> float:
    """0–1 composite: 60% sharpness + 40% exposure quality."""
    blur_norm = min(blur / 300.0, 1.0)
    bright_penalty = abs(brightness - 128.0) / 128.0
    return round(blur_norm * 0.6 + (1.0 - bright_penalty) * 0.4, 4)


def score_image(path: str, timestamp_s: float = 0.0) -> dict:
    img = cv2.imread(path)
    if img is None:
        return {"path": path, "error": "unreadable", "timestamp_s": timestamp_s}
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    b = blur_score(gray)
    br = brightness_score(gray)
    comp = composite_score(b, br)
    return {
        "path": path,
        "timestamp_s": round(timestamp_s, 2),
        "blur_score": round(b, 2),
        "brightness": round(br, 2),
        "composite_score": comp,
        "blur_flag":  "BLURRY" if b < BLUR_THRESHOLD else "ok",
        "brightness_flag": (
            "UNDER" if br < BRIGHT_LOW
            else "OVER" if br > BRIGHT_HIGH
            else "ok"
        ),
    }


def extract_frames(video_path: str, out_dir: str, interval_s: int = 1) -> list[dict]:
    """Extract one frame every interval_s seconds. Returns list of frame dicts."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    interval_frames = max(1, int(fps * interval_s))
    Path(out_dir).mkdir(parents=True, exist_ok=True)

    results = []
    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % interval_frames == 0:
            timestamp = frame_idx / fps
            out_path = str(Path(out_dir) / f"frame_{frame_idx:07d}.jpg")
            cv2.imwrite(out_path, frame)
            results.append({"path": out_path, "timestamp_s": round(timestamp, 2)})
        frame_idx += 1
    cap.release()
    print(f"Extracted {len(results)} frames → {out_dir}")
    return results


def score_folder(folder: str) -> list[dict]:
    """Score all images in a folder."""
    folder_path = Path(folder)
    images = sorted(
        list(folder_path.glob("*.jpg")) +
        list(folder_path.glob("*.jpeg")) +
        list(folder_path.glob("*.png")) +
        list(folder_path.glob("*.JPG"))
    )
    return [score_image(str(p)) for p in images]


def main():
    parser = argparse.ArgumentParser(description="Frame quality analyzer")
    parser.add_argument("input", help="Video file or folder of images")
    parser.add_argument("--top-n", type=int, default=3, help="Number of best frames to highlight")
    parser.add_argument("--interval", type=int, default=1, help="Frame extraction interval in seconds")
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    stem = input_path.stem
    frames_dir = str(input_path.parent / f"{stem}_frames")
    input_type = "folder"
    duration_s = 0.0

    if input_path.is_file() and input_path.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv", ".webm"}:
        input_type = "video"
        # Get duration
        cap = cv2.VideoCapture(str(input_path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        duration_s = round(frame_count / fps, 1)
        cap.release()
        raw_frames = extract_frames(str(input_path), frames_dir, args.interval)
        # Score extracted frames
        all_frames = [score_image(f["path"], f["timestamp_s"]) for f in raw_frames]
    else:
        all_frames = score_folder(str(input_path))

    # Filter out errors
    valid = [f for f in all_frames if "error" not in f]
    blur_fails   = [f for f in valid if f["blur_flag"] != "ok"]
    bright_fails = [f for f in valid if f["brightness_flag"] != "ok"]

    avg_blur   = round(float(np.mean([f["blur_score"]  for f in valid])), 2) if valid else 0
    avg_bright = round(float(np.mean([f["brightness"]  for f in valid])), 2) if valid else 0

    # Top-N by composite score
    sorted_frames = sorted(valid, key=lambda x: x["composite_score"], reverse=True)
    top_frames = []
    for i, f in enumerate(sorted_frames[:args.top_n], 1):
        top_frames.append({**f, "rank": i})

    result = {
        "analyzed_at": datetime.now().isoformat(),
        "input": str(input_path),
        "input_type": input_type,
        "stem": stem,
        "total_frames": len(valid),
        "duration_s": duration_s,
        "frames_dir": frames_dir if input_type == "video" else str(input_path),
        "summary": {
            "blur_fail_count": len(blur_fails),
            "blur_fail_pct": round(len(blur_fails) / len(valid) * 100, 1) if valid else 0,
            "exposure_fail_count": len(bright_fails),
            "exposure_fail_pct": round(len(bright_fails) / len(valid) * 100, 1) if valid else 0,
            "avg_blur_score": avg_blur,
            "avg_brightness": avg_bright,
        },
        "top_frames": top_frames,
        "all_frames": all_frames,
    }

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(f"\nResults saved: {args.output}")
    print(f"  Total frames: {len(valid)}  |  Blur fails: {len(blur_fails)}  |  Exposure fails: {len(bright_fails)}")
    print(f"\nTop {args.top_n} thumbnail candidates:")
    for t in top_frames:
        print(f"  #{t['rank']}  {Path(t['path']).name}  "
              f"blur={t['blur_score']}  brightness={t['brightness']}  "
              f"composite={t['composite_score']}")


if __name__ == "__main__":
    main()
