#!/usr/bin/env python3
"""
Green screen video processor:
1. Extract frames from video
2. Remove green screen background with rembg
3. Composite subject onto a new background
4. Reassemble into final video with audio
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image
from rembg import remove, new_session


def extract_frames(video_path: str, frames_dir: str, fps: float = None):
    """Extract frames from video into frames_dir."""
    os.makedirs(frames_dir, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-i", video_path]
    if fps:
        cmd += ["-r", str(fps)]
    cmd += [os.path.join(frames_dir, "frame_%05d.png")]
    print(f"[1/4] Extracting frames → {frames_dir}")
    subprocess.run(cmd, check=True)
    count = len([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    print(f"  Extracted {count} frames")
    return count


def remove_bg_and_composite(frames_dir: str, output_dir: str, bg_path: str, model: str = "u2net"):
    """Remove background from each frame and composite onto new background."""
    os.makedirs(output_dir, exist_ok=True)
    
    # Load and resize background to match frame dimensions
    bg_img = Image.open(bg_path).convert("RGB")
    
    # Create rembg session once
    print(f"  Loading rembg model: {model}")
    session = new_session(model)
    
    frames = sorted([f for f in os.listdir(frames_dir) if f.endswith(".png")])
    total = len(frames)
    print(f"[2/4] Processing {total} frames with rembg ({model})...")
    
    for i, fname in enumerate(frames):
        frame_path = os.path.join(frames_dir, fname)
        out_path = os.path.join(output_dir, fname)
        
        # Skip already processed
        if os.path.exists(out_path):
            if i % 50 == 0:
                print(f"  [{i+1}/{total}] (skipped, already done)")
            continue
        
        # Read frame
        frame = Image.open(frame_path).convert("RGBA")
        
        # Resize background to match frame
        if bg_img.size != frame.size:
            bg_resized = bg_img.resize(frame.size, Image.LANCZOS)
        else:
            bg_resized = bg_img.copy()
        
        # Remove background
        cutout = remove(frame, session=session)
        
        # Composite
        composite = Image.alpha_composite(bg_resized.convert("RGBA"), cutout)
        
        # Save as PNG for lossless quality
        composite.save(out_path, "PNG")
        
        if (i + 1) % 10 == 0 or i == total - 1:
            print(f"  [{i+1}/{total}] done")
    
    print(f"  All {total} frames processed")


def assemble_video(frames_dir: str, audio_path: str, output_path: str, fps: float = 30):
    """Reassemble frames + audio into final video."""
    print(f"[3/4] Assembling video → {output_path}")
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "frame_%05d.png"),
        "-i", audio_path,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-shortest",
        output_path
    ]
    subprocess.run(cmd, check=True)
    print(f"  Video saved: {output_path}")


def extract_audio(video_path: str, audio_path: str):
    """Extract audio track from video."""
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vn",
        "-acodec", "copy",
        audio_path
    ]
    subprocess.run(cmd, check=True)
    return audio_path


def main():
    parser = argparse.ArgumentParser(description="Green screen video processor")
    parser.add_argument("video", help="Input video path")
    parser.add_argument("--bg", required=True, help="Background image path")
    parser.add_argument("--output", default=None, help="Output video path")
    parser.add_argument("--model", default="u2net", choices=["u2net", "u2net_human_seg", "isnet-general-use", "isnet-anime"], help="rembg model")
    parser.add_argument("--fps", type=float, default=30, help="Frame rate")
    parser.add_argument("--workdir", default=None, help="Working directory for temp files")
    args = parser.parse_args()
    
    video_path = os.path.abspath(args.video)
    bg_path = os.path.abspath(args.bg)
    
    workdir = args.workdir or os.path.join(os.path.dirname(video_path), "gs_work")
    workdir = os.path.abspath(workdir)
    os.makedirs(workdir, exist_ok=True)
    
    frames_dir = os.path.join(workdir, "frames")
    comp_dir = os.path.join(workdir, "composite")
    audio_path = os.path.join(workdir, "audio.m4a")
    
    output_path = args.output or os.path.join(
        os.path.dirname(video_path),
        Path(video_path).stem + "_malaysia.mp4"
    )
    output_path = os.path.abspath(output_path)
    
    # Step 1: Extract audio
    print(f"[0/4] Extracting audio...")
    extract_audio(video_path, audio_path)
    
    # Step 2: Extract frames
    extract_frames(video_path, frames_dir, args.fps)
    
    # Step 3: Remove bg and composite
    remove_bg_and_composite(frames_dir, comp_dir, bg_path, args.model)
    
    # Step 4: Assemble video
    assemble_video(comp_dir, audio_path, output_path, args.fps)
    
    print(f"\n[4/4] Done! Output: {output_path}")


if __name__ == "__main__":
    main()
