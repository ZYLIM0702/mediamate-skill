---
name: image-crop
description: Use when the user wants to crop an image by describing the region in natural language ("crop the title block", "just the QR code", "keep only the speaker on the left"). REQUIRES a vision-capable model — the assistant looks at the image, computes the pixel bounding box, then invokes `crop.py --box X,Y,W,H`. Also exposes deterministic `--aspect` center-crop for pure geometric jobs.
---

# Image Crop (vision-driven)

## Hard requirement
**This skill only runs on a vision-capable model.** If the current model cannot read images, refuse and tell the user to switch to a vision model (Claude 3.5/4.x Sonnet/Opus, GPT-4o, Gemini, etc.). Do NOT guess a bounding box without seeing the pixels.

## Flow

```
user describes region  →  assistant views image  →  computes (x,y,w,h)  →  crop.py --box  →  output PNG/JPG
```

1. User: "crop just the headline at the top" + image path
2. Assistant reads the image with its vision tool
3. Assistant gets image size `iw × ih` (Pillow or vision metadata)
4. Assistant identifies pixel bbox `(x, y, w, h)` for the requested region
5. Assistant invokes:
   ```bash
   python crop.py <src> --box X,Y,W,H --output <dst>
   ```
6. Assistant verifies the output by viewing it and reports the crop region back to the user

## CLI (backend — deterministic)

```bash
# pixel box (vision model writes this call)
python crop.py poster.png --box 120,80,800,600 --output title.png

# pure geometric center crop (no vision needed)
python crop.py poster.png --aspect 16:9
python crop.py poster.png --aspect 1:1 --output sq.png
```

| Flag | Notes |
|------|-------|
| `--box X,Y,W,H` | Pixel crop box (top-left origin). Vision model fills this. |
| `--aspect W:H` | Center crop to aspect ratio. No vision needed. |
| `--output` | Default: `<stem>_crop<ext>` |

## When NOT to use vision crop
- User already gave pixel coordinates → call `--box` directly
- User asked for a clean aspect ratio without specifying *what* to keep → use `--aspect`
- Model has no vision capability → refuse, ask user to switch model

## Common mistakes
- Guessing a box without viewing the image (forbidden)
- Off-canvas coordinates — script clamps and warns, but pick correct ones first
- Forgetting to verify by re-viewing the cropped output
