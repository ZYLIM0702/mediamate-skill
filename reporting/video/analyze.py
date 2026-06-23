#!/usr/bin/env python3
"""
Video audit domain-metrics analyzer.

Wraps ffprobe + ffmpeg + cv2 for journalism/media production checks.
Run AFTER video-toolkit's analyze_video.sh (which handles frame extraction,
Whisper transcription, Gemini audio analysis, Shazam music ID).

Usage:
    python3 reporting/video/analyze.py <video_path> \
        --frames-dir <frames_dir> \
        --transcript <transcript.md> \
        --output assets/outputs/<stem>-metrics.json \
        [--platform youtube]

Platforms: youtube (default), ig-reels, tiktok, fb

Requires: ffprobe, ffmpeg, opencv-python
    pip3 install opencv-python
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from datetime import datetime


# ── Platform specs ─────────────────────────────────────────────────────────────

PLATFORMS = {
    "youtube": {
        "label": "YouTube",
        "min_w": 1920, "min_h": 1080,
        "target_ar": 16 / 9,
        "min_bitrate_kbps": 8000,
        "max_duration_s": None,
        "lufs_target": -14,
        "cuts_per_min_low": 8, "cuts_per_min_high": 30,
    },
    "ig-reels": {
        "label": "Instagram Reels",
        "min_w": 1080, "min_h": 1920,
        "target_ar": 9 / 16,
        "min_bitrate_kbps": 3500,
        "max_duration_s": 90,
        "lufs_target": -14,
        "cuts_per_min_low": 20, "cuts_per_min_high": 60,
    },
    "tiktok": {
        "label": "TikTok",
        "min_w": 1080, "min_h": 1920,
        "target_ar": 9 / 16,
        "min_bitrate_kbps": 3000,
        "max_duration_s": 600,
        "lufs_target": -14,
        "cuts_per_min_low": 20, "cuts_per_min_high": 60,
    },
    "fb": {
        "label": "Facebook",
        "min_w": 1920, "min_h": 1080,
        "target_ar": 16 / 9,
        "min_bitrate_kbps": 4000,
        "max_duration_s": 14400,
        "lufs_target": -16,
        "cuts_per_min_low": 8, "cuts_per_min_high": 30,
    },
}

FILLER_PATTERN = re.compile(
    r"\b(um+|uh+|er+|like|you know|kind of|sort of|basically|literally|actually|right\?)\b",
    re.IGNORECASE,
)


# ── ffprobe ────────────────────────────────────────────────────────────────────

def probe_video(path):
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_streams", "-show_format",
        str(path),
    ]
    try:
        raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
        data = json.loads(raw)
    except Exception as e:
        return {"error": str(e)}

    fmt = data.get("format", {})
    streams = data.get("streams", [])

    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})

    duration = float(fmt.get("duration", 0))
    size_mb = round(int(fmt.get("size", 0)) / 1_048_576, 2)
    bitrate_kbps = round(int(fmt.get("bit_rate", 0)) / 1000)

    w = int(video.get("width", 0))
    h = int(video.get("height", 0))

    fps_raw = video.get("r_frame_rate", "0/1")
    try:
        num, den = fps_raw.split("/")
        fps = round(float(num) / float(den), 2)
    except Exception:
        fps = 0.0

    return {
        "width": w,
        "height": h,
        "fps": fps,
        "duration_s": round(duration, 2),
        "duration_hms": _sec_to_hms(duration),
        "size_mb": size_mb,
        "bitrate_kbps": bitrate_kbps,
        "video_codec": video.get("codec_name", "unknown"),
        "audio_codec": audio.get("codec_name", "unknown"),
        "audio_sample_rate": audio.get("sample_rate", "unknown"),
        "format": fmt.get("format_name", "unknown"),
    }


def _sec_to_hms(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


# ── Audio loudness via ffmpeg loudnorm ─────────────────────────────────────────

def audio_loudness(path):
    cmd = [
        "ffmpeg", "-i", str(path),
        "-af", "loudnorm=print_format=json",
        "-f", "null", "-",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        output = result.stderr

        # Extract JSON block from ffmpeg stderr
        start = output.rfind("{")
        end = output.rfind("}") + 1
        if start == -1 or end == 0:
            return {"error": "loudnorm JSON not found in ffmpeg output"}

        loud = json.loads(output[start:end])
        return {
            "integrated_lufs": round(float(loud.get("input_i", -99)), 1),
            "true_peak_dbtp": round(float(loud.get("input_tp", -99)), 1),
            "loudness_range_lu": round(float(loud.get("input_lra", 0)), 1),
            "threshold_lufs": round(float(loud.get("input_thresh", -99)), 1),
        }
    except Exception as e:
        return {"error": str(e)}


# ── Cut detection via ffmpeg scene filter ──────────────────────────────────────

def detect_cuts(path, threshold=0.3):
    """Return list of cut timestamps and cuts-per-minute."""
    cmd = [
        "ffmpeg", "-i", str(path),
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-vsync", "vfr", "-f", "null", "-",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        output = result.stderr

        timestamps = []
        for line in output.splitlines():
            if "pts_time:" in line:
                m = re.search(r"pts_time:([\d.]+)", line)
                if m:
                    timestamps.append(round(float(m.group(1)), 2))

        probe = probe_video(path)
        duration = probe.get("duration_s", 1)
        cpm = round(len(timestamps) / (duration / 60), 1) if duration > 0 else 0

        return {
            "cut_count": len(timestamps),
            "cuts_per_min": cpm,
            "cut_timestamps": timestamps[:50],  # cap at 50 for JSON size
        }
    except Exception as e:
        return {"cut_count": 0, "cuts_per_min": 0, "cut_timestamps": [], "error": str(e)}


# ── Frame-level analysis via cv2 ───────────────────────────────────────────────

def blur_and_exposure_per_frame(frame_paths):
    """Laplacian variance (sharpness) + mean brightness per frame."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return {"error": "opencv-python not installed — pip3 install opencv-python"}

    results = []
    for p in frame_paths:
        img = cv2.imread(str(p))
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        lap = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)
        mean_brightness = round(float(gray.mean()), 1)

        results.append({
            "frame": Path(p).name,
            "laplacian": lap,
            "blur_flag": lap < 100,
            "mean_brightness": mean_brightness,
            "overexposed": mean_brightness > 230,
            "underexposed": mean_brightness < 30,
        })
    return results


def shake_score(frame_paths):
    """Estimate camera shake via optical flow between consecutive frames."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return {"error": "opencv-python not installed"}

    if len(frame_paths) < 2:
        return {"avg_flow": 0.0, "shake_flag": False}

    flows = []
    prev_gray = None
    for p in frame_paths[:20]:  # sample up to 20 frames
        img = cv2.imread(str(p))
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if prev_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(
                prev_gray, gray, None,
                pyr_scale=0.5, levels=3, winsize=15,
                iterations=3, poly_n=5, poly_sigma=1.2, flags=0,
            )
            mag = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
            flows.append(float(mag.mean()))
        prev_gray = gray

    avg = round(sum(flows) / len(flows), 2) if flows else 0.0
    return {"avg_flow": avg, "shake_flag": avg > 5.0}


# ── Transcript analysis ────────────────────────────────────────────────────────

def analyze_transcript(transcript_path, duration_s):
    """Parse Whisper transcript; compute WPM and filler words/min."""
    try:
        text = Path(transcript_path).read_text(encoding="utf-8")
    except Exception as e:
        return {"error": str(e)}

    # Strip markdown/timestamps like [00:00.000 --> 00:05.000]
    clean = re.sub(r"\[[\d:.\s>–-]+\]", "", text)
    clean = re.sub(r"\s+", " ", clean).strip()

    words = clean.split()
    word_count = len(words)
    minutes = duration_s / 60 if duration_s > 0 else 1

    fillers = FILLER_PATTERN.findall(clean)
    filler_per_min = round(len(fillers) / minutes, 1)
    wpm = round(word_count / minutes, 0)

    # First 300 chars as excerpt
    excerpt = clean[:400] + ("…" if len(clean) > 400 else "")

    return {
        "word_count": word_count,
        "wpm": int(wpm),
        "filler_count": len(fillers),
        "filler_per_min": filler_per_min,
        "filler_examples": list(set(f.lower() for f in fillers))[:10],
        "excerpt": excerpt,
    }


# ── Platform compliance ────────────────────────────────────────────────────────

def platform_compliance(probe, platform):
    spec = PLATFORMS.get(platform, PLATFORMS["youtube"])
    w, h = probe.get("width", 0), probe.get("height", 0)
    fps = probe.get("fps", 0)
    bitrate = probe.get("bitrate_kbps", 0)
    duration = probe.get("duration_s", 0)

    ar_actual = w / h if h else 0
    ar_diff = abs(ar_actual - spec["target_ar"])

    std_fps = [23.976, 24, 25, 29.97, 30, 50, 59.94, 60]
    fps_ok = any(abs(fps - f) < 0.1 for f in std_fps)

    resolution_ok = w >= spec["min_w"] and h >= spec["min_h"]
    bitrate_ok = bitrate >= spec["min_bitrate_kbps"]
    duration_ok = spec["max_duration_s"] is None or duration <= spec["max_duration_s"]

    return {
        "platform": spec["label"],
        "platform_key": platform,
        "resolution_ok": resolution_ok,
        "resolution_flag": f"{w}×{h} — min {spec['min_w']}×{spec['min_h']}",
        "fps_ok": fps_ok,
        "fps_flag": f"{fps} fps — standard is 24/25/30/60",
        "ar_match": ar_diff < 0.05,
        "bitrate_ok": bitrate_ok,
        "bitrate_flag": f"{bitrate} kbps — min {spec['min_bitrate_kbps']} kbps",
        "duration_ok": duration_ok,
        "duration_flag": (
            f"{_sec_to_hms(duration)} — max {_sec_to_hms(spec['max_duration_s'])}"
            if spec["max_duration_s"] else f"{_sec_to_hms(duration)} — no limit"
        ),
        "lufs_target": spec["lufs_target"],
        "cuts_per_min_benchmark": f"{spec['cuts_per_min_low']}–{spec['cuts_per_min_high']} cpm",
        "cuts_per_min_low": spec["cuts_per_min_low"],
        "cuts_per_min_high": spec["cuts_per_min_high"],
    }


# ── Entry point ────────────────────────────────────────────────────────────────

def analyze(video_path, frames_dir=None, transcript_path=None,
            platform="youtube", output_path=None):

    video_path = Path(video_path)
    output_dir = Path(output_path).parent if output_path else Path("assets/outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    results = {
        "analyzed_at": datetime.now().isoformat(timespec="seconds"),
        "source": str(video_path),
        "platform": platform,
    }

    print(f"[video-analyze] Probing {video_path.name} …")
    probe = probe_video(video_path)
    results["probe"] = probe

    print("[video-analyze] Measuring audio loudness (ffmpeg loudnorm) …")
    results["loudness"] = audio_loudness(video_path)

    print("[video-analyze] Detecting cuts (ffmpeg scene filter) …")
    results["cuts"] = detect_cuts(video_path)

    if frames_dir and Path(frames_dir).exists():
        frame_paths = sorted(Path(frames_dir).glob("*.png"))
        print(f"[video-analyze] Blur + exposure on {len(frame_paths)} frames …")
        results["frames"] = blur_and_exposure_per_frame(frame_paths)
        print("[video-analyze] Shake detection …")
        results["shake"] = shake_score(frame_paths)
    else:
        results["frames"] = []
        results["shake"] = {"avg_flow": 0.0, "shake_flag": False, "note": "no frames dir provided"}

    if transcript_path and Path(transcript_path).exists():
        print("[video-analyze] Analyzing transcript …")
        results["transcript"] = analyze_transcript(transcript_path, probe.get("duration_s", 0))
    else:
        results["transcript"] = {"note": "no transcript provided"}

    print("[video-analyze] Platform compliance …")
    results["platform_check"] = platform_compliance(probe, platform)

    if output_path:
        Path(output_path).write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"[video-analyze] Metrics → {output_path}")

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Video audit domain metrics")
    parser.add_argument("video", help="Path to video file")
    parser.add_argument("--frames-dir", default=None, help="Directory of extracted frame PNGs")
    parser.add_argument("--transcript", default=None, help="Path to Whisper transcript.md")
    parser.add_argument("--output", "-o", default=None, help="Output JSON path")
    parser.add_argument(
        "--platform", default="youtube",
        choices=["youtube", "ig-reels", "tiktok", "fb"],
    )
    args = parser.parse_args()

    stem = Path(args.video).stem
    out = args.output or f"assets/outputs/{stem}-metrics.json"
    analyze(
        args.video,
        frames_dir=args.frames_dir,
        transcript_path=args.transcript,
        platform=args.platform,
        output_path=out,
    )
