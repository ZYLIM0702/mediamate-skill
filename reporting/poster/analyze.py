#!/usr/bin/env python3
"""
Poster audit quantitative analyzer.

Usage:
    python3 reporting/poster/analyze.py <poster.png> \
        --output assets/outputs/<stem>-metrics.json \
        [--platform ig-post]

Platforms: ig-post (default), ig-story, fb-cover, x-header, print-a3

Outputs a JSON file with:
  basic, color (k-means palette, 60-30-10, harmony, WCAG),
  platform_check, whitespace_pct, saliency, faces, ocr, text_density_pct

Install:
    pip3 install Pillow scikit-learn opencv-python mediapipe paddleocr paddlepaddle
"""

import argparse
import json
from math import gcd
from pathlib import Path
from datetime import datetime


# ── Color helpers ─────────────────────────────────────────────────────────────

def rgb_to_hsl(r, g, b):
    r_, g_, b_ = r / 255, g / 255, b / 255
    mx, mn = max(r_, g_, b_), min(r_, g_, b_)
    l = (mx + mn) / 2
    if mx == mn:
        h = s = 0.0
    else:
        d = mx - mn
        s = d / (2 - mx - mn) if l > 0.5 else d / (mx + mn)
        if mx == r_:
            h = (g_ - b_) / d + (6 if g_ < b_ else 0)
        elif mx == g_:
            h = (b_ - r_) / d + 2
        else:
            h = (r_ - g_) / d + 4
        h /= 6
    return [round(h * 360), round(s * 100), round(l * 100)]


def relative_luminance(r, g, b):
    def lin(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(rgb1, rgb2):
    l1 = relative_luminance(*rgb1)
    l2 = relative_luminance(*rgb2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def classify_harmony(hues):
    h = sorted(x for x in hues if x is not None)
    if len(h) < 2:
        return {"type": "monochromatic", "description": "Single hue family — consistent but may lack contrast"}

    diffs = [abs(h[i] - h[j]) for i in range(len(h)) for j in range(i + 1, len(h))]

    if any(165 <= d <= 195 for d in diffs):
        return {"type": "complementary", "description": "Opposite hues — high contrast, bold energy"}
    if max(diffs) <= 30:
        return {"type": "analogous", "description": "Adjacent hues — harmonious, natural feel"}
    if len(h) >= 3:
        gaps = [h[1] - h[0], h[2] - h[1], 360 - (h[2] - h[0])]
        if all(100 <= g <= 140 for g in gaps):
            return {"type": "triadic", "description": "Three equally-spaced hues — vibrant, balanced"}
    if any(135 <= d <= 165 for d in diffs):
        return {"type": "split-complementary", "description": "Base + two near-complements — softer contrast"}
    return {"type": "discordant", "description": "No clear harmony detected — review palette"}


def cultural_color_notes(clusters):
    notes = []
    for c in clusters:
        h, s, l = c["hsl"]
        if (h <= 15 or h >= 345) and s > 60 and l > 30:
            notes.append(f"{c['hex']} ({c['role']}, {c['pct']}%): Red — luck/prosperity in Chinese Malaysian context.")
        if 45 <= h <= 65 and s > 50 and l > 50:
            notes.append(f"{c['hex']} ({c['role']}, {c['pct']}%): Yellow — Malaysian royal colour; use with caution in non-official/commercial content.")
        if 100 <= h <= 150 and s > 40:
            notes.append(f"{c['hex']} ({c['role']}, {c['pct']}%): Green — Islamic/environmental connotation in MY context; use intentionally.")

    has_black = any(c["hsl"][2] < 20 for c in clusters)
    has_yellow = any(45 <= c["hsl"][0] <= 65 and c["hsl"][1] > 40 for c in clusters)
    if has_black and has_yellow:
        notes.append("Black + Yellow combination detected — carries Bersih movement association in Malaysia. Flag if unintentional.")
    return notes


# ── Balance helpers ───────────────────────────────────────────────────────────

def compute_weight_map(arr):
    try:
        import cv2
        import numpy as np
    except ImportError:
        import numpy as np
        return np.ones((arr.shape[0], arr.shape[1]), dtype="float32") * 0.5

    rgb = arr[:, :, :3]
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    edge_norm = cv2.normalize(
        (sobel_x ** 2 + sobel_y ** 2) ** 0.5, None, 0, 1, cv2.NORM_MINMAX
    )
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    sat = hsv[:, :, 1].astype("float32") / 255.0
    k = 15
    kernel = __import__("numpy").ones((k, k), "float32") / (k * k)
    lf = gray.astype("float32")
    lmean = cv2.filter2D(lf, -1, kernel)
    lvar = cv2.filter2D(lf ** 2, -1, kernel) - lmean ** 2
    lvar[lvar < 0] = 0
    lcontrast = cv2.normalize(lvar ** 0.5, None, 0, 1, cv2.NORM_MINMAX)
    weight = 0.4 * edge_norm + 0.3 * sat + 0.3 * lcontrast
    return cv2.normalize(weight, None, 0, 1, cv2.NORM_MINMAX).astype("float32")


def run_balance(arr):
    try:
        import numpy as np
        wm = compute_weight_map(arr)
        h, w = wm.shape
        total = float(wm.sum()) or 1.0
        left  = round(float(wm[:, :w//2].sum()) / total, 3)
        right = round(float(wm[:, w//2:].sum()) / total, 3)
        top   = round(float(wm[:h//2, :].sum()) / total, 3)
        bottom = round(float(wm[h//2:, :].sum()) / total, 3)
        h_diff = abs(left - right)
        v_diff = abs(top - bottom)
        max_diff = max(h_diff, v_diff)
        if max_diff <= 0.05:
            balance_type = "symmetric"
        elif max_diff <= 0.35:
            balance_type = "asymmetric-intentional"
        else:
            balance_type = "unbalanced"
        symmetry_score = max(0, min(100, round(100 - max_diff * 100)))
        return {
            "left_weight": left,
            "right_weight": right,
            "top_weight": top,
            "bottom_weight": bottom,
            "symmetry_score": symmetry_score,
            "balance_type": balance_type,
        }
    except Exception as e:
        return {"error": str(e)}


# ── Spell-check helper ────────────────────────────────────────────────────────

_MY_SKIP_WORDS = {
    "datuk", "datin", "menteri", "besar", "seri",
    "malaysia", "malaysian", "kuala", "lumpur", "selangor",
    "penang", "johor", "kedah", "perak", "kelantan",
    "terengganu", "pahang", "negeri", "sembilan", "melaka",
    "sabah", "sarawak", "perlis", "putrajaya", "labuan",
    "bumiputera", "bumiputra", "merdeka", "rakyat",
    "agong", "agung", "sultan", "istana", "negara",
    "bahru", "baharu", "teknologi", "universiti",
    "kebangsaan", "kebudayaan", "pembangunan",
    "baju", "kurung", "sarung", "songket", "batik",
}


def check_spelling(ocr_items):
    try:
        import language_tool_python
        tool = language_tool_python.LanguageTool("en-US")
    except ImportError:
        return []
    issues = []
    for i, item in enumerate(ocr_items):
        text = item.get("text", "").strip()
        if not text or len(text) < 3:
            continue
        try:
            for match in tool.check(text):
                word = text[match.offset: match.offset + match.errorLength]
                if word.lower() in _MY_SKIP_WORDS:
                    continue
                suggestion = match.replacements[0] if match.replacements else ""
                issues.append({
                    "word": word,
                    "suggestion": suggestion,
                    "context": text[max(0, match.offset - 5): match.offset + match.errorLength + 5],
                    "block_index": i,
                })
        except Exception:
            continue
    return issues


# ── Analysis functions ────────────────────────────────────────────────────────

def basic_info(image_path):
    from PIL import Image
    img = Image.open(image_path)
    w, h = img.size
    raw_dpi = img.info.get("dpi", (72, 72))
    if isinstance(raw_dpi, (int, float)):
        raw_dpi = (raw_dpi, raw_dpi)
    g = gcd(w, h)
    return {
        "width": w,
        "height": h,
        "dpi_x": round(float(raw_dpi[0])),
        "dpi_y": round(float(raw_dpi[1])),
        "aspect_ratio": f"{w // g}:{h // g}",
        "file_size_kb": Path(image_path).stat().st_size // 1024,
        "mode": img.mode,
    }


def color_analysis(arr):
    import numpy as np
    from sklearn.cluster import KMeans

    pixels = arr.reshape(-1, 3).astype(float)
    if len(pixels) > 50_000:
        rng = np.random.default_rng(42)
        idx = rng.choice(len(pixels), 50_000, replace=False)
        pixels = pixels[idx]

    km = KMeans(n_clusters=5, n_init=10, random_state=42)
    km.fit(pixels)

    counts = np.bincount(km.labels_, minlength=5)
    total = counts.sum()
    order = counts.argsort()[::-1]
    role_names = ["primary", "secondary", "accent", "neutral", "highlight"]

    clusters = []
    for rank, idx in enumerate(order):
        rgb = km.cluster_centers_[idx].round().astype(int).tolist()
        pct = round(float(counts[idx]) / total * 100, 1)
        clusters.append({
            "role": role_names[rank],
            "rgb": rgb,
            "hex": "#{:02x}{:02x}{:02x}".format(*rgb),
            "hsl": rgb_to_hsl(*rgb),
            "pct": pct,
        })

    targets = [60.0, 30.0, 10.0]
    deviations = [round(abs(clusters[i]["pct"] - targets[i]), 1) for i in range(3)]

    return {
        "clusters": clusters,
        "rule_6030_10": {
            "ok": all(d <= 15 for d in deviations),
            "deviations": deviations,
            "distribution": [c["pct"] for c in clusters[:3]],
        },
        "harmony": classify_harmony([c["hsl"][0] for c in clusters]),
        "temperature": {
            "warm_pct": round(sum(c["pct"] for c in clusters if c["hsl"][0] <= 60 or c["hsl"][0] >= 300), 1),
            "cool_pct": round(sum(c["pct"] for c in clusters if 150 <= c["hsl"][0] <= 270), 1),
        },
        "cultural_notes": cultural_color_notes(clusters),
    }


def compute_wcag(arr, ocr_items):
    import numpy as np
    results = []
    for item in ocr_items:
        bbox = item.get("bbox")
        text = item.get("text", "").strip()
        if not bbox or not text:
            continue
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        x1 = max(0, int(min(xs)))
        x2 = min(arr.shape[1], int(max(xs)))
        y1 = max(0, int(min(ys)))
        y2 = min(arr.shape[0], int(max(ys)))
        if x2 <= x1 or y2 <= y1:
            continue
        region = arr[y1:y2, x1:x2].reshape(-1, 3).astype(float)
        lum = 0.2126 * region[:, 0] + 0.7152 * region[:, 1] + 0.0722 * region[:, 2]
        text_rgb = region[lum.argmin()].round().astype(int).tolist()
        bg_rgb = region[lum.argmax()].round().astype(int).tolist()
        ratio = contrast_ratio(text_rgb, bg_rgb)
        font_pt = (y2 - y1) * 0.75
        large = font_pt >= 18
        results.append({
            "text": text[:50],
            "text_hex": "#{:02x}{:02x}{:02x}".format(*text_rgb),
            "bg_hex": "#{:02x}{:02x}{:02x}".format(*bg_rgb),
            "ratio": round(ratio, 2),
            "aa_pass": ratio >= (3.0 if large else 4.5),
            "aaa_pass": ratio >= (4.5 if large else 7.0),
            "large_text": large,
        })
    return results


def platform_compliance(width, height, platform):
    specs = {
        "ig-post":  {"label": "Instagram Post",      "w": 1080, "h": 1080, "safe": 50},
        "ig-story": {"label": "Instagram Story/Reels","w": 1080, "h": 1920, "safe": 250},
        "fb-cover": {"label": "Facebook Cover",       "w": 820,  "h": 312,  "safe": 100},
        "x-header": {"label": "X (Twitter) Header",  "w": 1500, "h": 500,  "safe": 60},
        "print-a3": {"label": "Print A3 (300 DPI)",  "w": 3508, "h": 4961, "safe": 150},
    }
    spec = specs.get(platform, specs["ig-post"])
    ar_actual = width / height
    ar_target = spec["w"] / spec["h"]
    ar_diff = abs(ar_actual - ar_target)
    return {
        "platform": spec["label"],
        "platform_key": platform,
        "target_w": spec["w"],
        "target_h": spec["h"],
        "actual_w": width,
        "actual_h": height,
        "safe_zone_px": spec["safe"],
        "ar_match": ar_diff < 0.05,
        "size_match": width == spec["w"] and height == spec["h"],
        "flag": ar_diff >= 0.05,
    }


def whitespace_pct(arr):
    import numpy as np
    near_white = (arr > 220).all(axis=2)
    near_black = (arr < 30).all(axis=2)
    total = arr.shape[0] * arr.shape[1]
    return round(float((near_white | near_black).sum()) / total * 100, 1)


def text_density_pct(arr, ocr_items):
    total = arr.shape[0] * arr.shape[1]
    if not total:
        return 0.0
    area = 0
    for item in ocr_items:
        bbox = item.get("bbox")
        if not bbox:
            continue
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        area += (max(xs) - min(xs)) * (max(ys) - min(ys))
    return round(area / total * 100, 1)


def run_saliency(image_path, output_dir):
    try:
        import cv2
        import numpy as np

        img = cv2.imread(str(image_path))
        if img is None:
            return {"error": "cv2 could not read image"}

        h, w = img.shape[:2]
        sal = cv2.saliency.StaticSaliencySpectralResidual_create()
        ok, sal_map = sal.computeSaliency(img)
        if not ok:
            return {"error": "saliency computation failed"}

        sal_map = (sal_map * 255).astype(np.uint8)
        stem = Path(image_path).stem
        heatmap_path = str(Path(output_dir) / f"{stem}-saliency.png")
        heatmap = cv2.applyColorMap(sal_map, cv2.COLORMAP_JET)
        overlay = cv2.addWeighted(img, 0.6, heatmap, 0.4, 0)
        cv2.imwrite(heatmap_path, overlay)

        flat_idx = int(sal_map.argmax())
        peak_y, peak_x = divmod(flat_idx, w)
        x_norm, y_norm = peak_x / w, peak_y / h
        thirds = [1 / 3, 2 / 3]
        tol = 0.1

        return {
            "peak_x_pct": round(x_norm * 100, 1),
            "peak_y_pct": round(y_norm * 100, 1),
            "rule_of_thirds_hit": (
                any(abs(x_norm - t) < tol for t in thirds)
                and any(abs(y_norm - t) < tol for t in thirds)
            ),
            "heatmap_saved": heatmap_path,
        }
    except ImportError:
        return {"error": "opencv-python not installed — pip3 install opencv-python"}
    except Exception as e:
        return {"error": str(e)}


def run_face_detection(image_path):
    try:
        import cv2
        import mediapipe as mp

        img = cv2.imread(str(image_path))
        if img is None:
            return {"face_count": 0, "faces": [], "error": "cv2 could not read image"}

        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_fd = mp.solutions.face_detection
        with mp_fd.FaceDetection(model_selection=1, min_detection_confidence=0.5) as fd:
            results = fd.process(rgb)

        faces = []
        if results.detections:
            for det in results.detections:
                bb = det.location_data.relative_bounding_box
                faces.append({
                    "x_pct": round(bb.xmin * 100, 1),
                    "y_pct": round(bb.ymin * 100, 1),
                    "w_pct": round(bb.width * 100, 1),
                    "h_pct": round(bb.height * 100, 1),
                    "confidence": round(det.score[0], 2),
                })
        return {"face_count": len(faces), "faces": faces}
    except ImportError:
        return {"face_count": 0, "faces": [], "error": "mediapipe or opencv not installed"}
    except Exception as e:
        return {"face_count": 0, "faces": [], "error": str(e)}


def run_ocr(image_path):
    try:
        from paddleocr import PaddleOCR
        ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        result = ocr.ocr(str(image_path), cls=True)
        items = []
        if result and result[0]:
            for line in result[0]:
                bbox, (text, conf) = line
                items.append({"bbox": bbox, "text": text, "confidence": round(conf, 3)})
        return {"items": items, "total_blocks": len(items)}
    except ImportError:
        return {
            "items": [], "total_blocks": 0,
            "error": "paddleocr not installed — pip3 install paddleocr paddlepaddle",
        }
    except Exception as e:
        return {"items": [], "total_blocks": 0, "error": str(e)}


# ── Entry point ───────────────────────────────────────────────────────────────

def analyze(image_path, platform="ig-post", output_path=None):
    import numpy as np
    from PIL import Image

    image_path = Path(image_path)
    output_dir = Path(output_path).parent if output_path else Path("assets/outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[poster-analyze] Loading {image_path.name} …")
    img_pil = Image.open(image_path).convert("RGB")
    arr = np.array(img_pil)

    results = {
        "analyzed_at": datetime.now().isoformat(timespec="seconds"),
        "source": str(image_path),
        "platform": platform,
    }

    print("[poster-analyze] Basic info …")
    results["basic"] = basic_info(image_path)

    print("[poster-analyze] Color analysis (k-means) …")
    results["color"] = color_analysis(arr)

    print("[poster-analyze] Platform compliance …")
    w, h = results["basic"]["width"], results["basic"]["height"]
    results["platform_check"] = platform_compliance(w, h, platform)

    print("[poster-analyze] Whitespace ratio …")
    results["whitespace_pct"] = whitespace_pct(arr)

    print("[poster-analyze] Saliency map …")
    results["saliency"] = run_saliency(image_path, output_dir)

    print("[poster-analyze] Face detection …")
    results["faces"] = run_face_detection(image_path)

    print("[poster-analyze] Visual balance …")
    results["balance"] = run_balance(arr)

    print("[poster-analyze] OCR (PaddleOCR) …")
    ocr = run_ocr(image_path)
    results["ocr"] = ocr

    if ocr["items"]:
        print("[poster-analyze] WCAG contrast …")
        results["wcag"] = compute_wcag(arr, ocr["items"])
        results["text_density_pct"] = text_density_pct(arr, ocr["items"])
        print("[poster-analyze] Spell check …")
        results["ocr"]["spell_issues"] = check_spelling(ocr["items"])
    else:
        results["wcag"] = []
        results["text_density_pct"] = 0.0
        results["ocr"]["spell_issues"] = []

    if output_path:
        Path(output_path).write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"[poster-analyze] Metrics → {output_path}")

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Poster audit quantitative analyzer")
    parser.add_argument("poster", help="Path to poster image (PNG/JPG)")
    parser.add_argument("--output", "-o", default=None, help="Output JSON path")
    parser.add_argument(
        "--platform", default="ig-post",
        choices=["ig-post", "ig-story", "fb-cover", "x-header", "print-a3"],
    )
    args = parser.parse_args()
    stem = Path(args.poster).stem
    out = args.output or f"assets/outputs/{stem}-metrics.json"
    analyze(args.poster, platform=args.platform, output_path=out)
