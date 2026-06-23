#!/usr/bin/env python3
"""
Background removal — rembg (default) with SAM2 fallback for complex backgrounds.

Usage:
    .venv/bin/python3 storyboard/greenscreen/analyze.py input.jpg \
        --model auto \
        --subject-hint centre \
        --background transparent \
        --output-dir assets/outputs \
        --stem my-shot \
        --metrics assets/outputs/my-shot-gs-metrics.json
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


# ── Helpers ───────────────────────────────────────────────────────────────────

def hint_to_point(hint: str, w: int, h: int) -> tuple[int, int]:
    """Convert subject hint to pixel coordinates."""
    hint = hint.strip().lower()
    if "," in hint:
        parts = hint.split(",")
        return int(parts[0]), int(parts[1])
    mapping = {
        "centre": (w // 2, h // 2),
        "center": (w // 2, h // 2),
        "left":   (w // 4, h // 2),
        "right":  (3 * w // 4, h // 2),
        "top":    (w // 2, h // 4),
        "bottom": (w // 2, 3 * h // 4),
    }
    return mapping.get(hint, (w // 2, h // 2))


def edge_quality(alpha: np.ndarray) -> dict:
    """Analyse the alpha mask edge quality."""
    # Edge pixels: where alpha transitions between 0 and 255
    edges = cv2.Canny(alpha, 50, 150)
    edge_count = int(np.sum(edges > 0))

    # Laplacian on edge region — higher = sharper edges
    edge_region = cv2.bitwise_and(alpha, alpha, mask=edges)
    lap = cv2.Laplacian(edge_region.astype(np.float32), cv2.CV_32F)
    mean_lap = float(np.mean(np.abs(lap[edges > 0]))) if edge_count > 0 else 0.0

    # Halo detection: bright pixels just outside the subject
    kernel = np.ones((5, 5), np.uint8)
    dilated = cv2.dilate(alpha, kernel, iterations=2)
    fringe_mask = (dilated > 128) & (alpha < 128)
    halo_pct = round(float(np.sum(fringe_mask)) / (alpha.shape[0] * alpha.shape[1]) * 100, 2)

    return {
        "mean_laplacian": round(mean_lap, 2),
        "halo_detected": halo_pct > 0.5,
        "halo_regions_pct": halo_pct,
        "edge_pixel_count": edge_count,
    }


def subject_coverage(alpha: np.ndarray) -> dict:
    """What fraction of the frame contains the subject."""
    total = alpha.shape[0] * alpha.shape[1]
    subject_px = int(np.sum(alpha > 128))
    return {
        "subject_pct": round(subject_px / total * 100, 2),
        "subject_px": subject_px,
    }


def remove_rembg(image_path: str, model_name: str = "u2net_human_seg") -> np.ndarray:
    """Remove background using rembg. Returns RGBA numpy array."""
    from rembg import remove, new_session
    session = new_session(model_name)
    with open(image_path, "rb") as f:
        data = f.read()
    result = remove(data, session=session)
    import io
    img = Image.open(io.BytesIO(result)).convert("RGBA")
    return np.array(img)


def remove_sam2(image_path: str, subject_hint: str) -> np.ndarray:
    """Remove background using SAM2. Returns RGBA numpy array."""
    try:
        import torch
        from sam2.build_sam import build_sam2
        from sam2.sam2_image_predictor import SAM2ImagePredictor
    except ImportError:
        raise ImportError(
            "SAM2 not installed. Run: "
            "pip install git+https://github.com/facebookresearch/sam2.git"
        )

    # Look for checkpoint in common locations
    checkpoints = [
        Path("sam2_hiera_small.pt"),
        Path("sam2_hiera_large.pt"),
        Path.home() / "sam2_hiera_small.pt",
        Path.home() / "sam2_hiera_large.pt",
    ]
    checkpoint = next((str(p) for p in checkpoints if p.exists()), None)
    if checkpoint is None:
        raise FileNotFoundError(
            "SAM2 checkpoint not found. Download with:\n"
            "wget https://dl.fbaipublicfiles.com/segment_anything_2/sam2_hiera_small.pt"
        )

    config = "sam2_hiera_s.yaml" if "small" in checkpoint else "sam2_hiera_l.yaml"
    device = "cuda" if torch.cuda.is_available() else "cpu"
    sam2 = build_sam2(config, checkpoint, device=device)
    predictor = SAM2ImagePredictor(sam2)

    image = np.array(Image.open(image_path).convert("RGB"))
    h, w = image.shape[:2]
    predictor.set_image(image)

    px, py = hint_to_point(subject_hint, w, h)
    masks, scores, _ = predictor.predict(
        point_coords=np.array([[px, py]]),
        point_labels=np.array([1]),
        multimask_output=True,
    )
    best_mask = masks[np.argmax(scores)]

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, :3] = image
    rgba[:, :, 3] = (best_mask * 255).astype(np.uint8)
    return rgba


def composite_on_background(rgba: np.ndarray, background: str, w: int, h: int) -> np.ndarray | None:
    """Composite RGBA subject onto a colour or image background. Returns RGB numpy array."""
    if background == "transparent":
        return None
    if background.startswith("#"):
        # Hex colour
        hex_col = background.lstrip("#")
        r, g, b = int(hex_col[0:2], 16), int(hex_col[2:4], 16), int(hex_col[4:6], 16)
        bg_img = Image.new("RGBA", (w, h), (r, g, b, 255))
    else:
        bg_path = Path(background)
        if not bg_path.exists():
            print(f"Warning: background image not found: {background}")
            return None
        bg_img = Image.open(str(bg_path)).convert("RGBA").resize((w, h))

    fg = Image.fromarray(rgba, "RGBA")
    bg_img.paste(fg, (0, 0), fg)
    return np.array(bg_img.convert("RGB"))


def main():
    parser = argparse.ArgumentParser(description="Background removal tool")
    parser.add_argument("image", help="Input image path")
    parser.add_argument("--model", default="auto", choices=["auto", "rembg", "sam2"])
    parser.add_argument("--subject-hint", default="centre")
    parser.add_argument("--background", default="transparent")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--metrics", required=True)
    args = parser.parse_args()

    img_path = Path(args.image)
    if not img_path.exists():
        print(f"Error: image not found: {args.image}", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cutout_path = str(out_dir / f"{args.stem}-cutout.png")
    composite_path = str(out_dir / f"{args.stem}-composite.jpg")

    orig = cv2.imread(str(img_path))
    h, w = orig.shape[:2]

    # ── Model selection ───────────────────────────────────────────────────────
    model_used = args.model
    if model_used == "auto":
        # Default: use rembg u2net_human_seg
        model_used = "rembg"

    rgba = None
    error_msg = None

    if model_used == "sam2":
        try:
            rgba = remove_sam2(str(img_path), args.subject_hint)
            model_label = "sam2"
        except (ImportError, FileNotFoundError) as e:
            print(f"SAM2 unavailable ({e}), falling back to rembg …")
            model_used = "rembg"
            error_msg = str(e)

    if model_used == "rembg" or rgba is None:
        rembg_model = "u2net_human_seg"
        try:
            rgba = remove_rembg(str(img_path), rembg_model)
            model_label = f"rembg-{rembg_model}"
        except Exception as e:
            print(f"rembg failed: {e}", file=sys.stderr)
            sys.exit(1)

    # Save cutout
    cutout_img = Image.fromarray(rgba, "RGBA")
    cutout_img.save(cutout_path)
    print(f"Cutout saved: {cutout_path}")

    # Composite
    comp_rgb = composite_on_background(rgba, args.background, w, h)
    has_composite = comp_rgb is not None
    if has_composite:
        cv2.imwrite(composite_path, cv2.cvtColor(comp_rgb, cv2.COLOR_RGB2BGR))
        print(f"Composite saved: {composite_path}")

    # ── Metrics ───────────────────────────────────────────────────────────────
    alpha = rgba[:, :, 3]
    eq = edge_quality(alpha)
    cov = subject_coverage(alpha)

    metrics = {
        "analyzed_at": datetime.now().isoformat(),
        "input": str(img_path),
        "model_used": model_label,
        "fallback_error": error_msg,
        "image_size": {"width": w, "height": h},
        "cutout_path": cutout_path,
        "composite_path": composite_path if has_composite else None,
        "has_composite": has_composite,
        "edge": eq,
        "coverage": cov,
    }

    Path(args.metrics).parent.mkdir(parents=True, exist_ok=True)
    with open(args.metrics, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"\nMetrics saved: {args.metrics}")
    print(f"  Model: {model_label}")
    print(f"  Edge Laplacian: {eq['mean_laplacian']}  Halo: {eq['halo_detected']}  ({eq['halo_regions_pct']}%)")
    print(f"  Subject coverage: {cov['subject_pct']}%")


if __name__ == "__main__":
    main()
