"""Transcribe audio/video to SRT or Markdown using faster-whisper.

Usage:
    python transcribe.py input.mp4 --format srt
    python transcribe.py input.wav --format md --timestamps --model small
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _fmt_ts_srt(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_ts_md(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def write_srt(segments, dst: Path) -> None:
    with dst.open("w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, start=1):
            f.write(f"{i}\n")
            f.write(f"{_fmt_ts_srt(seg.start)} --> {_fmt_ts_srt(seg.end)}\n")
            f.write(seg.text.strip() + "\n\n")


def write_md(segments, dst: Path, timestamps: bool) -> None:
    with dst.open("w", encoding="utf-8") as f:
        if timestamps:
            for seg in segments:
                f.write(f"[{_fmt_ts_md(seg.start)}] {seg.text.strip()}\n")
        else:
            f.write(" ".join(seg.text.strip() for seg in segments) + "\n")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("src", type=Path)
    p.add_argument("--format", choices=["srt", "md"], default="srt")
    p.add_argument("--model", default="base", help="tiny|base|small|medium|large-v3")
    p.add_argument("--language", default=None, help="ISO code (auto-detect if omitted)")
    p.add_argument("--output", type=Path, default=None)
    p.add_argument("--timestamps", action="store_true", help="MD only: prefix each line with [hh:mm:ss]")
    args = p.parse_args()

    if not args.src.exists():
        sys.exit(f"error: {args.src} not found")

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("error: faster-whisper not installed. `pip install faster-whisper`")

    dst = args.output or args.src.with_suffix(f".{args.format}")
    dst.parent.mkdir(parents=True, exist_ok=True)

    print(f"loading model: {args.model}", file=sys.stderr)
    model = WhisperModel(args.model, device="auto", compute_type="auto")

    print(f"transcribing: {args.src}", file=sys.stderr)
    segments_iter, info = model.transcribe(str(args.src), language=args.language, vad_filter=True)
    print(f"detected language: {info.language} (p={info.language_probability:.2f})", file=sys.stderr)
    segments = list(segments_iter)

    if args.format == "srt":
        write_srt(segments, dst)
    else:
        write_md(segments, dst, timestamps=args.timestamps)
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
